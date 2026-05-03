import csv
import io
import os
import sys
import httpx
import boto3
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

MS2_URL               = os.getenv("MS2_URL", "http://ms2-books:8002")
JWT_TOKEN             = os.getenv("INGEST_JWT_TOKEN", "")
AWS_ACCESS_KEY_ID     = os.getenv("ANALYTICS_AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("ANALYTICS_AWS_SECRET_ACCESS_KEY")
AWS_SESSION_TOKEN     = os.getenv("ANALYTICS_AWS_SESSION_TOKEN")
AWS_REGION            = os.getenv("ANALYTICS_AWS_REGION", "us-east-1")
S3_BUCKET             = os.getenv("ANALYTICS_AWS_BUCKET_NAME")

HEADERS = {"Authorization": f"Bearer {JWT_TOKEN}"}


def fetch_json(url):
    resp = httpx.get(url, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    return resp.json()


def to_csv_bytes(rows, fieldnames):
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode("utf-8")


def upload_to_s3(s3_client, data, key):
    s3_client.put_object(
        Bucket=S3_BUCKET,
        Key=key,
        Body=data,
        ContentType="text/csv",
    )
    print("Uploaded s3://" + S3_BUCKET + "/" + key)


def main():
    if not JWT_TOKEN:
        print("ERROR: INGEST_JWT_TOKEN is not set")
        sys.exit(1)
    if not S3_BUCKET:
        print("ERROR: ANALYTICS_AWS_BUCKET_NAME is not set")
        sys.exit(1)

    s3 = boto3.client(
        "s3",
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        aws_session_token=AWS_SESSION_TOKEN,
        region_name=AWS_REGION,
    )

    date_prefix = datetime.now(timezone.utc).strftime("%Y/%m/%d")

    print("Fetching categories from MS2...")
    categories = fetch_json(MS2_URL + "/api/categories")
    cat_csv = to_csv_bytes(categories, ["id", "name"])
    upload_to_s3(s3, cat_csv, "ms2/categories/" + date_prefix + "/categories.csv")
    print(str(len(categories)) + " categories exported")

    print("Fetching books from MS2...")
    books = fetch_json(MS2_URL + "/api/books/export")
    book_fields = [
        "id", "user_id", "title", "author", "category_id",
        "description", "price", "available", "active", "created_at"
    ]
    books_csv = to_csv_bytes(books, book_fields)
    upload_to_s3(s3, books_csv, "ms2/books/" + date_prefix + "/books.csv")
    print(str(len(books)) + " books exported")

    print("Fetching transactions from MS2...")
    transactions = fetch_json(MS2_URL + "/api/transactions")
    tx_fields = ["id", "book_id", "buyer_id", "seller_id", "created_at"]
    tx_csv = to_csv_bytes(transactions, tx_fields)
    upload_to_s3(s3, tx_csv, "ms2/transactions/" + date_prefix + "/transactions.csv")
    print(str(len(transactions)) + " transactions exported")

    print("MS2 ingestion complete.")


if __name__ == "__main__":
    main()
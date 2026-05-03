import csv
import io
import json
import os
import sys
import httpx
import boto3
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

MS3_URL               = os.getenv("MS3_URL", "http://ms3-reviews:8003")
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


def to_json_bytes(data):
    return json.dumps(data, default=str, ensure_ascii=False, indent=2).encode("utf-8")


def upload_to_s3(s3_client, data, key, content_type="text/csv"):
    s3_client.put_object(
        Bucket=S3_BUCKET,
        Key=key,
        Body=data,
        ContentType=content_type,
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

    print("Fetching reviews from MS3...")
    reviews = fetch_json(MS3_URL + "/api/reviews/export")
    review_fields = [
        "_id", "user_id", "target_user_id", "transaction_id",
        "rating", "comment", "created_at"
    ]
    reviews_csv = to_csv_bytes(reviews, review_fields)
    upload_to_s3(s3, reviews_csv, "ms3/reviews/" + date_prefix + "/reviews.csv")
    print(str(len(reviews)) + " reviews exported")

    print("Fetching solicitudes from MS3...")
    solicitudes = fetch_json(MS3_URL + "/api/solicitudes/export")

    solicitudes_flat = [
        {
            "_id": s.get("_id"),
            "book_id": s.get("book_id"),
            "buyer_id": s.get("buyer_id"),
            "seller_id": s.get("seller_id"),
            "status": s.get("status"),
            "message_count": len(s.get("messages", [])),
            "created_at": s.get("created_at"),
        }
        for s in solicitudes
    ]

    sol_fields = [
        "_id", "book_id", "buyer_id", "seller_id",
        "status", "message_count", "created_at"
    ]
    sol_csv = to_csv_bytes(solicitudes_flat, sol_fields)
    upload_to_s3(s3, sol_csv, "ms3/solicitudes/" + date_prefix + "/solicitudes.csv")

    sol_json = to_json_bytes(solicitudes)
    upload_to_s3(
        s3, sol_json,
        "ms3/solicitudes_full/" + date_prefix + "/solicitudes_full.json",
        content_type="application/json"
    )
    print(str(len(solicitudes)) + " solicitudes exported")

    print("MS3 ingestion complete.")


if __name__ == "__main__":
    main()
import csv
import io
import os
import sys
import httpx
import boto3
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

MS1_URL               = os.getenv("MS1_URL", "http://ms1-users:8001")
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

    print("Fetching zones from MS1...")
    zones = fetch_json(MS1_URL + "/api/zones")
    zones_csv = to_csv_bytes(zones, ["id", "name"])
    upload_to_s3(s3, zones_csv, "ms1/zones/" + date_prefix + "/zones.csv")
    print(str(len(zones)) + " zones exported")

    print("Fetching users from MS1...")
    all_users = []
    limit, offset = 100, 0
    while True:
        batch = fetch_json(MS1_URL + "/api/users?limit=" + str(limit) + "&offset=" + str(offset))
        if not batch:
            break
        all_users.extend(batch)
        if len(batch) < limit:
            break
        offset += limit

    user_fields = ["id", "name", "email", "zone_id", "photo_url", "created_at"]
    users_csv = to_csv_bytes(all_users, user_fields)
    upload_to_s3(s3, users_csv, "ms1/users/" + date_prefix + "/users.csv")
    print(str(len(all_users)) + " users exported")

    print("MS1 ingestion complete.")


if __name__ == "__main__":
    main()
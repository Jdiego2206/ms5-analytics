import os
import time
import boto3

AWS_ACCESS_KEY_ID     = os.getenv("ANALYTICS_AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("ANALYTICS_AWS_SECRET_ACCESS_KEY")
AWS_SESSION_TOKEN     = os.getenv("ANALYTICS_AWS_SESSION_TOKEN")
AWS_REGION            = os.getenv("ANALYTICS_AWS_REGION", "us-east-1")
S3_OUTPUT             = os.getenv("ATHENA_S3_OUTPUT")
ATHENA_DATABASE       = os.getenv("ATHENA_DATABASE", "readme_analytics")


def get_client():
    return boto3.client(
        "athena",
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        aws_session_token=AWS_SESSION_TOKEN,
        region_name=AWS_REGION,
    )


def run_query(sql, timeout=60):
    client = get_client()

    response = client.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={"Database": ATHENA_DATABASE},
        ResultConfiguration={"OutputLocation": S3_OUTPUT},
    )
    execution_id = response["QueryExecutionId"]

    elapsed = 0
    while elapsed < timeout:
        status_resp = client.get_query_execution(QueryExecutionId=execution_id)
        state = status_resp["QueryExecution"]["Status"]["State"]

        if state == "SUCCEEDED":
            break
        if state in ("FAILED", "CANCELLED"):
            reason = status_resp["QueryExecution"]["Status"].get("StateChangeReason", "")
            raise RuntimeError("Athena query " + state + ": " + reason)

        time.sleep(1)
        elapsed += 1
    else:
        raise TimeoutError("Athena query timed out after " + str(timeout) + "s")

    results_resp = client.get_query_results(QueryExecutionId=execution_id)
    rows = results_resp["ResultSet"]["Rows"]

    if not rows:
        return []

    headers = [col["VarCharValue"] for col in rows[0]["Data"]]
    records = []
    for row in rows[1:]:
        values = [cell.get("VarCharValue", "") for cell in row["Data"]]
        records.append(dict(zip(headers, values)))

    return records
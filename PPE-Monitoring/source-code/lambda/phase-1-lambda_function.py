
import os
import json
import uuid
import logging
import urllib.parse
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

# ==========================================
# 1. LOGGER
# ==========================================

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# ==========================================
# 2. ENVIRONMENT VARIABLES
# ==========================================

TABLE_NAME = os.environ["TABLE_NAME"]
SNS_TOPIC_ARN = os.environ["SNS_TOPIC_ARN"]
MIN_CONFIDENCE = float(
    os.environ.get("MIN_CONFIDENCE", "80")
)

# ==========================================
# 3. AWS CLIENTS
# ==========================================

rekognition = boto3.client("rekognition")
dynamodb = boto3.resource("dynamodb")
sns = boto3.client("sns")

table = dynamodb.Table(TABLE_NAME)


# ==========================================
# 4. CLASSIFY PPE RESULT
# ==========================================

def classify_result(response):

    summary = response.get("Summary", {})

    with_equipment = summary.get(
        "PersonsWithRequiredEquipment", []
    )

    without_equipment = summary.get(
        "PersonsWithoutRequiredEquipment", []
    )

    indeterminate = summary.get(
        "PersonsIndeterminate", []
    )

    people = response.get("Persons", [])

    if len(people) == 0:
        status = "NO_PERSON_DETECTED"

    elif len(without_equipment) > 0:
        status = "VIOLATION"

    elif len(indeterminate) > 0:
        status = "REVIEW_REQUIRED"

    elif len(with_equipment) == len(people):
        status = "SAFE"

    else:
        status = "REVIEW_REQUIRED"

    return {
        "status": status,
        "persons_with_equipment": len(with_equipment),
        "persons_without_equipment": len(without_equipment),
        "persons_indeterminate": len(indeterminate),
        "person_count": len(people)
    }


# ==========================================
# 5. PROCESS ONE IMAGE
# ==========================================

def process_image(bucket, key):

    logger.info(
        "Processing image: s3://%s/%s",
        bucket,
        key
    )

    # Extract area from S3 key
    parts = key.split("/")

    if len(parts) < 3:
        area = "unknown"
    else:
        area = parts[1]

    # Call Rekognition
    response = rekognition.detect_protective_equipment(
        Image={
            "S3Object": {
                "Bucket": bucket,
                "Name": key
            }
        },
        SummarizationAttributes={
            "MinConfidence": MIN_CONFIDENCE,
            "RequiredEquipmentTypes": [
                "FACE_COVER",
                "HAND_COVER",
                "HEAD_COVER"
            ]
        }
    )

    # Classify result
    classification = classify_result(response)

    now = datetime.now(timezone.utc)

    timestamp = now.isoformat()

    violation_id = str(uuid.uuid4())

    event_key = (
        timestamp + "#" + violation_id
    )

    result = {
        "area": area,
        "event_key": event_key,
        "violation_id": violation_id,
        "timestamp": timestamp,
        "image_bucket": bucket,
        "image_key": key,
        "status": classification["status"],
        "person_count": classification["person_count"],
        "persons_with_equipment": (
            classification["persons_with_equipment"]
        ),
        "persons_without_equipment": (
            classification["persons_without_equipment"]
        ),
        "persons_indeterminate": (
            classification["persons_indeterminate"]
        ),
        "rekognition_model_version": (
            response.get("ProtectiveEquipmentModelVersion", "unknown")
        )
    }

    # Save to DynamoDB
    table.put_item(
        Item=result
    )

    logger.info(
        "DynamoDB saved: %s",
        json.dumps(result)
    )

    # Send SNS only for confirmed violations
    if classification["status"] == "VIOLATION":

        message = {
            "project": "PPE-Monitoring",
            "alert": "PPE SAFETY VIOLATION",
            "area": area,
            "image": key,
            "timestamp": timestamp,
            "result": classification
        }

        sns.publish(
            TopicArn=SNS_TOPIC_ARN,
            Subject="PPE Safety Violation Alert",
            Message=json.dumps(
                message,
                ensure_ascii=False,
                indent=2
            )
        )

        logger.warning(
            "SNS alert sent for area: %s",
            area
        )

    return result


# ==========================================
# 6. LAMBDA HANDLER
# ==========================================

def lambda_handler(event, context):

    logger.info(
        "Received event: %s",
        json.dumps(event)
    )

    results = []

    for record in event.get("Records", []):

        if record.get("eventSource") != "aws:s3":
            continue

        bucket = record["s3"]["bucket"]["name"]

        key = urllib.parse.unquote_plus(
            record["s3"]["object"]["key"]
        )

        # Only process images in images/
        if not key.startswith("images/"):
            logger.info(
                "Skipped non-image prefix: %s",
                key
            )
            continue

        # Only process JPG and PNG
        if not key.lower().endswith(
            (".jpg", ".jpeg", ".png")
        ):
            logger.info(
                "Skipped unsupported file: %s",
                key
            )
            continue

        try:

            result = process_image(bucket, key)

            results.append(result)

        except ClientError as error:

            logger.exception(
                "AWS service error for %s",
                key
            )

            raise error

        except Exception:

            logger.exception(
                "Unexpected processing error for %s",
                key
            )

            raise

    return {
        "statusCode": 200,
        "body": json.dumps(
            results,
            ensure_ascii=False
        )
    }

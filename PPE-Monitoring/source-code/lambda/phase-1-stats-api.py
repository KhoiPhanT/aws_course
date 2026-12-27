
import os
import json
import boto3
from boto3.dynamodb.conditions import Key

dynamodb = boto3.resource("dynamodb")
table = dynamodb.Table(os.environ["TABLE_NAME"])

VALID_AREAS = ["zone-a", "zone-b", "zone-c"]


def get_items(area):
    params = {
        "KeyConditionExpression": Key("area").eq(area)
    }

    items = []

    while True:
        response = table.query(**params)
        items.extend(response.get("Items", []))

        if "LastEvaluatedKey" not in response:
            break

        params["ExclusiveStartKey"] = response["LastEvaluatedKey"]

    return items


def make_response(status_code, data):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(data)
    }


def lambda_handler(event, context):

    params = event.get("queryStringParameters") or {}
    area = params.get("area", "zone-a")

    if area not in VALID_AREAS:
        return make_response(400, {
            "error": "Invalid area"
        })

    items = get_items(area)

    stats = {
        "area": area,
        "total_images": len(items),
        "safe": 0,
        "violation": 0,
        "review_required": 0,
        "no_person_detected": 0,
        "total_persons": 0,
        "persons_without_equipment": 0
    }

    status_map = {
        "SAFE": "safe",
        "VIOLATION": "violation",
        "REVIEW_REQUIRED": "review_required",
        "NO_PERSON_DETECTED": "no_person_detected"
    }

    for item in items:

        status = item.get("status")

        if status in status_map:
            stats[status_map[status]] += 1

        stats["total_persons"] += int(
            item.get("person_count", 0)
        )

        stats["persons_without_equipment"] += int(
            item.get("persons_without_equipment", 0)
        )

    if stats["total_images"] > 0:
        stats["violation_rate"] = round(
            stats["violation"] / stats["total_images"] * 100,
            2
        )
    else:
        stats["violation_rate"] = 0

    print(json.dumps(stats))

    return make_response(200, stats)

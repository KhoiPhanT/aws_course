# Workplace Safety Monitoring: Detecting Personal Protective Equipment (PPE)

> **Course:** Cloud Computing đợt 2 – HK1 2026–2027 (Trường Đại học Sư phạm Kỹ thuật TP.HCM – HCMUTE)  
> **Instructor (GVHD):** ThS. Huỳnh Xuân Phụng  
> **Group (AI/ML):** `24110324` (Trưởng nhóm) & `24110260`  
> **AWS Learner Lab Environment:** Account `6821-3367-2917` | Region `us-east-1` | IAM Role `LabRole`

## Overview
A Serverless Event-Driven AWS pipeline that automatically detects Personal Protective Equipment (**HEAD_COVER**, **FACE_COVER**, **HAND_COVER**) in construction/workplace site images, stores inspection records by area, sends real-time violation alerts, exposes an area statistics REST API + Dashboard, and monitors operations via CloudWatch.

![System Architecture](PPE-Monitoring/diagrams/architecture-diagram.png)

## Architecture & AWS Services
- **Amazon S3 (`ppe-monitoring-2026`)**: Stores incoming site images under `images/zone-a/`, `zone-b/`, `zone-c/` with `Block all public access: On`; triggers Lambda on `ObjectCreated` under `images/`.
- **AWS Lambda (`PPEImageProcessor`)**: Calls `rekognition:DetectProtectiveEquipment` (`MinConfidence=80%`), classifies into `SAFE`, `VIOLATION`, `REVIEW_REQUIRED`, `NO_PERSON_DETECTED`, writes results to DynamoDB, and publishes to SNS on `VIOLATION`.
- **Amazon DynamoDB (`PPEViolations`)**: On-Demand table with Partition Key `area (S)` and Sort Key `event_key (S)` (`<UTC_ISO8601>#<uuid4>`).
- **Amazon SNS (`PPE-Safety-Alerts`)**: Real-time email violation alerts + CloudWatch Lambda error notifications.
- **AWS Lambda (`PPEStatsAPI`) & Amazon API Gateway (`PPEMonitoringAPI`)**: REST API (`GET /stats?area=zone-a`, stage `prod`) querying DynamoDB by `area` with `LastEvaluatedKey` pagination and input validation (`HTTP 400` on invalid area).
- **Amazon CloudWatch**: 7-day log retention on both Lambda log groups, Alarm `PPEImageProcessor-Errors` (`Errors >= 1 / 5m`), and operational Dashboard `PPEMonitoring-Operations`.
- **Infrastructure as Code (IaC)**: AWS CloudFormation template (`PPE-Monitoring/infrastructure/template.yaml`) parameterized with `LabRoleArn` (zero custom IAM Role creation).

## Repository Structure
```text
aws_course/
├── README.md
├── .gitignore
└── PPE-Monitoring/
    ├── source-code/lambda/
    │   ├── phase-1-lambda_function.py       # PPEImageProcessor (Week 2)
    │   └── phase-1-stats-api.py             # PPEStatsAPI (Week 3)
    ├── infrastructure/
    │   └── template.yaml                    # CloudFormation IaC template (Week 3)
    ├── dashboard/
    │   └── index.html                       # Workplace Safety Dashboard (Week 3)
    ├── diagrams/
    │   ├── architecture-diagram.png         # High-res architecture diagram (Week 1)
    │   ├── architecture-diagram.svg
    │   └── architecture-diagram.mmd
    ├── tests/
    │   ├── test_event_ppe_upload.json       # Lambda S3 test event (Week 2)
    │   └── test_events_stats.json           # Stats API test events (Week 3)
    ├── test-images/zone-a/                  # Sample worker test images
    ├── reports/
    │   ├── Week1_Report.md
    │   ├── Week2_Report.md
    │   └── Week3_Report.md
    └── screenshots/
        ├── w1-2/                            # Week 1 & Week 2 AWS Console evidence
        └── w3/                              # Week 3 AWS Console evidence (24 screenshots)
```

## Weekly Progress
- **Week 1 (Approved):** Service study, architecture design & diagram, S3 + DynamoDB + SNS foundation setup on AWS Learner Lab.
- **Week 2 (Approved):** Core `PPEImageProcessor` Lambda implementation, S3 Event Trigger, manual & E2E automated testing (`cn1.jpeg`, `cn4.jpg`) with real-time SNS alerts.
- **Week 3:** `PPEStatsAPI` Lambda + 3 test cases (`zone-a`, `zone-x`, `zone-c`), API Gateway `PPEMonitoringAPI` (`prod` stage), HTML Dashboard, CloudWatch Retention/Alarm/Dashboard, S3 Security audit, CloudFormation IaC template, and Git repository sync.
- **Week 4 (Planned):** Expanded testing (`SAFE`, `NO_PERSON_DETECTED`, `REVIEW_REQUIRED`, `zone-b`), accuracy & latency measurement, cost report, final report, 10-minute demo video, and resource cleanup.

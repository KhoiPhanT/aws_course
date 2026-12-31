# Workplace Safety Monitoring — Phase 1

Pipeline theo ảnh trên AWS Learner Lab. S3 kích hoạt Lambda xử lý ảnh, Rekognition trả kết quả PPE, DynamoDB lưu từng lượt kiểm tra, SNS nhận cảnh báo vi phạm và API Gateway phục vụ dashboard qua Lambda thống kê.

![Sơ đồ kiến trúc](diagrams/architecture-diagram.png)

## Chạy dashboard

```sh
python3 dashboard/serve.py https://es50datc95.execute-api.us-east-1.amazonaws.com/prod/stats
```

Mở [dashboard trên máy](http://127.0.0.1:8000). Dùng URL của stack mới khi triển khai lại. Server chỉ lắng nghe trên localhost và chỉ chuyển tiếp yêu cầu thống kê tới URL API Gateway đã cấu hình.

## Dựng lại trên AWS Learner Lab

Dùng AWS CloudShell tại `us-east-1` hoặc `us-west-2`. Upload `infrastructure/template.yaml` vào CloudShell và thay tên bucket, bảng và stack theo phiên của bạn. Tên bucket phải duy nhất toàn cầu. Hai block `ZipFile` trong template chứa bản mã của hai Lambda tại `source-code/lambda`. Khi sửa mã, cập nhật đoạn tương ứng trong template và giữ handler `index.lambda_handler`.

```sh
region=us-east-1
account=$(aws sts get-caller-identity --query Account --output text)
stack=ppe-phase1-demo
bucket="ppe-phase1-demo-$account"
aws cloudformation deploy --region "$region" --template-file template.yaml \
  --stack-name "$stack" --parameter-overrides \
  "LabRoleArn=arn:aws:iam::$account:role/LabRole" \
  "BucketName=$bucket" "TableName=PPEViolations-Phase1Demo"
aws cloudformation describe-stacks --region "$region" --stack-name "$stack" \
  --query 'Stacks[0].Outputs' --output table
```

Để nhận email demo, triển khai với tham số `AlertEmail` là hộp thư của nhóm và xác nhận subscription. Nếu bỏ trống, SNS topic vẫn nhận publish từ Lambda. Tải JPG, JPEG hoặc PNG lên `images/zone-a/`, `images/zone-b/` hoặc `images/zone-c/`. Dùng URL trong output `StatsAPIEndpoint` để xác minh số ảnh tăng. Dùng trình duyệt hoặc curl với `area=zone-x` để xem HTTP 400.

Sau khi thu minh chứng, sao lưu ảnh và dữ liệu cần giữ. Với **stack demo do bạn tạo và đã kiểm tra tên**, làm rỗng bucket demo, xóa stack rồi kiểm tra stack đã biến mất. Xem [ảnh minh chứng Tuần 4](screenshots/week4) để đối chiếu kết quả kiểm thử.

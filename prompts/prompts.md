curl -X POST http://localhost:8080/invocations \
  -H "Content-Type: application/json" \
  -d '{
    "service": "SQS",
    "issue": "Messages accumulating in Dead Letter Queue and not being processed",
    "severity": "2",
    "output_dir": "sqs-dlq-troubleshooting",
    "s3_bucket": "bucket-name"
  }'
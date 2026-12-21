#!/usr/bin/env bash
set -euo pipefail

BUCKET_NAME="${BUCKET_NAME:-}"
STACK_NAME="${STACK_NAME:-udacity-static-website}"
AWS_REGION="${AWS_REGION:-us-east-1}"
CONFIRM_BUCKET=""
DRY_RUN="false"

usage() {
  cat <<'EOF'
Usage: ./scripts/teardown.sh --bucket <bucket-name> --confirm <bucket-name> [options]

Safely empties the S3 website bucket (when explicitly confirmed) and deletes
the CloudFormation stack to stop ongoing AWS Cloud Lab resource usage.

Options:
  --bucket <name>         S3 bucket name to empty
  --confirm <name>        Must exactly match --bucket to execute deletion
  --stack <name>          CloudFormation stack name (default: udacity-static-website)
  --region <aws-region>   AWS region (default: us-east-1)
  --dry-run               Print planned teardown actions without modifying AWS
  -h, --help              Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --bucket)
      BUCKET_NAME="${2:-}"
      shift 2
      ;;
    --confirm)
      CONFIRM_BUCKET="${2:-}"
      shift 2
      ;;
    --stack)
      STACK_NAME="${2:-}"
      shift 2
      ;;
    --region)
      AWS_REGION="${2:-}"
      shift 2
      ;;
    --dry-run)
      DRY_RUN="true"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Error: unknown argument '$1'" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ -z "${BUCKET_NAME}" ]]; then
  echo "Error: --bucket is required." >&2
  usage >&2
  exit 1
fi

if [[ "${DRY_RUN}" == "true" ]]; then
  echo "[dry-run] Would delete CloudFormation stack '${STACK_NAME}' in '${AWS_REGION}'."
  echo "[dry-run] Because WebsiteBucket has DeletionPolicy: Retain, would also empty and remove 's3://${BUCKET_NAME}'."
  exit 0
fi

if [[ "${CONFIRM_BUCKET}" != "${BUCKET_NAME}" ]]; then
  echo "Error: --confirm must exactly match --bucket ('${BUCKET_NAME}') to proceed." >&2
  exit 1
fi

if ! command -v aws >/dev/null 2>&1; then
  echo "Error: AWS CLI ('aws') is required." >&2
  exit 1
fi

echo "Deleting CloudFormation stack '${STACK_NAME}' in '${AWS_REGION}'..."
aws cloudformation delete-stack --stack-name "${STACK_NAME}" --region "${AWS_REGION}"
aws cloudformation wait stack-delete-complete --stack-name "${STACK_NAME}" --region "${AWS_REGION}"

echo "Emptying retained bucket 's3://${BUCKET_NAME}'..."
aws s3 rm "s3://${BUCKET_NAME}" --recursive --region "${AWS_REGION}"

echo "Deleting bucket '${BUCKET_NAME}'..."
aws s3api delete-bucket --bucket "${BUCKET_NAME}" --region "${AWS_REGION}"

echo "Teardown complete."

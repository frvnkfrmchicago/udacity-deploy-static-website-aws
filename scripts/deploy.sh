#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
TEMPLATE_PATH="${REPO_ROOT}/infra/cloudformation/static-website.yaml"
WEBSITE_DIR="${REPO_ROOT}/website"

BUCKET_NAME="${BUCKET_NAME:-}"
STACK_NAME="${STACK_NAME:-udacity-static-website}"
AWS_REGION="${AWS_REGION:-us-east-1}"
PRICE_CLASS="${PRICE_CLASS:-PriceClass_100}"
DRY_RUN="false"

usage() {
  cat <<'EOF'
Usage: ./scripts/deploy.sh --bucket <bucket-name> [options]

Options:
  --bucket <name>         Globally unique S3 bucket name (required)
  --stack <name>          CloudFormation stack name (default: udacity-static-website)
  --region <aws-region>   AWS region (default: us-east-1)
  --price-class <class>   CloudFront price class (default: PriceClass_100)
  --dry-run               Validate inputs and print planned commands without calling AWS
  -h, --help              Show this help message
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --bucket)
      BUCKET_NAME="${2:-}"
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
    --price-class)
      PRICE_CLASS="${2:-}"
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

if ! [[ "${BUCKET_NAME}" =~ ^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$ ]] || [[ "${BUCKET_NAME}" == *".."* ]]; then
  echo "Error: bucket name '${BUCKET_NAME}' violates AWS S3 naming rules." >&2
  exit 1
fi

if [[ "${BUCKET_NAME}" =~ ^([0-9]{1,3}\.){3}[0-9]{1,3}$ ]]; then
  echo "Error: bucket name '${BUCKET_NAME}' must not be formatted as an IP address." >&2
  exit 1
fi

if [[ "${BUCKET_NAME}" == xn--* ]] || [[ "${BUCKET_NAME}" == *-s3alias ]]; then
  echo "Error: bucket name '${BUCKET_NAME}' uses a reserved prefix or suffix." >&2
  exit 1
fi

case "${PRICE_CLASS}" in
  PriceClass_100|PriceClass_200|PriceClass_All) ;;
  *)
    echo "Error: invalid --price-class '${PRICE_CLASS}'." >&2
    exit 1
    ;;
esac

if [[ ! -f "${TEMPLATE_PATH}" ]]; then
  echo "Error: CloudFormation template not found at ${TEMPLATE_PATH}" >&2
  exit 1
fi

if [[ ! -f "${WEBSITE_DIR}/index.html" ]]; then
  echo "Error: website/index.html not found at ${WEBSITE_DIR}/index.html" >&2
  exit 1
fi

if [[ "${DRY_RUN}" == "true" ]]; then
  echo "[dry-run] Inputs validated."
  echo "[dry-run] Would deploy stack '${STACK_NAME}' in '${AWS_REGION}' with bucket '${BUCKET_NAME}' (${PRICE_CLASS})."
  echo "[dry-run] Template: ${TEMPLATE_PATH}"
  echo "[dry-run] Static assets directory: ${WEBSITE_DIR}"
  echo "[dry-run] Planned commands:"
  echo "  1. aws cloudformation deploy --template-file infra/cloudformation/static-website.yaml --stack-name ${STACK_NAME} --region ${AWS_REGION} --no-fail-on-empty-changeset --parameter-overrides BucketName=${BUCKET_NAME} IndexDocument=index.html ErrorDocument=index.html PriceClass=${PRICE_CLASS}"
  echo "  2. aws s3 sync website/ s3://${BUCKET_NAME}/ --delete --exclude '*.html' --cache-control 'public, max-age=86400' --region ${AWS_REGION}"
  echo "  3. aws s3 sync website/ s3://${BUCKET_NAME}/ --exclude '*' --include '*.html' --cache-control 'public, max-age=300, must-revalidate' --region ${AWS_REGION}"
  echo "  4. aws cloudfront create-invalidation --distribution-id <OUTPUT_ID> --paths '/*'"
  echo "  5. python3 scripts/verify_live.py --cloudfront-url <OUTPUT_URL> --website-endpoint <OUTPUT_URL> --object-url <OUTPUT_URL>"
  exit 0
fi

if ! command -v aws >/dev/null 2>&1; then
  echo "Error: AWS CLI ('aws') is required for live deployment. Run this script from AWS CloudShell or install AWS CLI v2." >&2
  exit 1
fi

echo "Checking active AWS identity (credentials are never printed)..."
aws sts get-caller-identity --region "${AWS_REGION}" --query "Account" --output text >/dev/null

echo "Validating CloudFormation template..."
aws cloudformation validate-template \
  --template-body "file://${TEMPLATE_PATH}" \
  --region "${AWS_REGION}" >/dev/null

echo "Deploying CloudFormation stack '${STACK_NAME}' in '${AWS_REGION}'..."
aws cloudformation deploy \
  --template-file "${TEMPLATE_PATH}" \
  --stack-name "${STACK_NAME}" \
  --region "${AWS_REGION}" \
  --no-fail-on-empty-changeset \
  --parameter-overrides \
    "BucketName=${BUCKET_NAME}" \
    "IndexDocument=index.html" \
    "ErrorDocument=index.html" \
    "PriceClass=${PRICE_CLASS}"

echo "Reading stack outputs..."
CF_DIST_ID="$(aws cloudformation describe-stacks --stack-name "${STACK_NAME}" --region "${AWS_REGION}" --query "Stacks[0].Outputs[?OutputKey=='CloudFrontDistributionId'].OutputValue" --output text)"
CF_DOMAIN="$(aws cloudformation describe-stacks --stack-name "${STACK_NAME}" --region "${AWS_REGION}" --query "Stacks[0].Outputs[?OutputKey=='CloudFrontDomainName'].OutputValue" --output text)"
CF_URL="$(aws cloudformation describe-stacks --stack-name "${STACK_NAME}" --region "${AWS_REGION}" --query "Stacks[0].Outputs[?OutputKey=='CloudFrontURL'].OutputValue" --output text)"
S3_WEBSITE_URL="$(aws cloudformation describe-stacks --stack-name "${STACK_NAME}" --region "${AWS_REGION}" --query "Stacks[0].Outputs[?OutputKey=='S3WebsiteEndpointURL'].OutputValue" --output text)"
S3_OBJECT_URL="$(aws cloudformation describe-stacks --stack-name "${STACK_NAME}" --region "${AWS_REGION}" --query "Stacks[0].Outputs[?OutputKey=='S3ObjectURL'].OutputValue" --output text)"

echo "Uploading static assets (excluding HTML for separate cache policy)..."
aws s3 sync "${WEBSITE_DIR}/" "s3://${BUCKET_NAME}/" \
  --delete \
  --exclude "*.html" \
  --cache-control "public, max-age=86400" \
  --region "${AWS_REGION}"

echo "Uploading HTML documents with short cache TTL..."
aws s3 sync "${WEBSITE_DIR}/" "s3://${BUCKET_NAME}/" \
  --exclude "*" \
  --include "*.html" \
  --content-type "text/html; charset=utf-8" \
  --cache-control "public, max-age=300, must-revalidate" \
  --region "${AWS_REGION}"

echo "Creating CloudFront invalidation for distribution '${CF_DIST_ID}'..."
aws cloudfront create-invalidation \
  --distribution-id "${CF_DIST_ID}" \
  --paths "/*" >/dev/null

echo ""
echo "Deployment complete. Wait for CloudFront status 'Deployed' (up to 10 minutes) before verifying:"
echo "  Bucket Name:            ${BUCKET_NAME}"
echo "  CloudFront Domain:      ${CF_DOMAIN}"
echo "  CloudFront HTTPS URL:   ${CF_URL}"
echo "  S3 Website Endpoint:    ${S3_WEBSITE_URL}"
echo "  S3 Direct Object URL:   ${S3_OBJECT_URL}"
echo ""
echo "Next step — run live endpoint verification:"
echo "  python3 scripts/verify_live.py --cloudfront-url '${CF_URL}' --website-endpoint '${S3_WEBSITE_URL}' --object-url '${S3_OBJECT_URL}' --output evidence/live-verification.json"

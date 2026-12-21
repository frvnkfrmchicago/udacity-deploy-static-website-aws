# Deploy Static Website on AWS

Udacity Cloud DevOps Engineer Nanodegree (`nd9991`) — Course project `cd12097`: **Deploy Static Website on AWS**.

This repository packages the customized static website, CloudFormation Infrastructure as Code, least-privilege IAM/bucket policy templates, automated deployment and verification scripts, GitHub Actions CI/CD workflows, zero-secret scanning, and unit tests.

## Live Deployment Status

- **Stack:** `udacity-static-website` in `us-east-1` (live and verified)
- **S3 Bucket:** `frank-lawrence-cd12097-7646-static-website` (26 website objects at bucket root, static website hosting enabled, public `s3:GetObject` bucket policy)
- **CloudFront Distribution ID:** `E1UVX006L2E371`
- **CloudFront URL:** [https://dktgp1nhfmytp.cloudfront.net](https://dktgp1nhfmytp.cloudfront.net)
- **S3 Website Endpoint URL:** [http://frank-lawrence-cd12097-7646-static-website.s3-website-us-east-1.amazonaws.com](http://frank-lawrence-cd12097-7646-static-website.s3-website-us-east-1.amazonaws.com)
- **S3 Direct Object URL:** [https://frank-lawrence-cd12097-7646-static-website.s3.us-east-1.amazonaws.com/index.html](https://frank-lawrence-cd12097-7646-static-website.s3.us-east-1.amazonaws.com/index.html)
- **Live Verification:** `12/12` checks passed (`evidence/live-verification.json`, checked `2026-12-21T04:41:47Z` — HTTP 200 across all 3 root URLs and 8 assets, HTTP 301 HTTPS redirect, CloudFront security headers present)

## Verification Screenshots

1. [01-s3-bucket-list.png](evidence/01-s3-bucket-list.png) — S3 buckets list showing `frank-lawrence-cd12097-7646-static-website` in `us-east-1`
2. [02-s3-bucket-objects.png](evidence/02-s3-bucket-objects.png) — Bucket root objects (`index.html`, `post.html`, `css/`, `img/`, `js/`, `vendor/`)
3. [03-s3-static-website-hosting.png](evidence/03-s3-static-website-hosting.png) — Static website hosting enabled with the S3 website endpoint URL
4. [04-s3-bucket-policy.png](evidence/04-s3-bucket-policy.png) — Block public access settings and `s3:GetObject` bucket policy JSON
5. [05-cloudfront-distribution.png](evidence/05-cloudfront-distribution.png) — CloudFront distribution `E1UVX006L2E371` (`dktgp1nhfmytp.cloudfront.net`)
6. [06-browser-cloudfront-url.png](evidence/06-browser-cloudfront-url.png) — Live site rendered via `https://dktgp1nhfmytp.cloudfront.net` (zero 404s)
7. [07-browser-s3-website-endpoint.png](evidence/07-browser-s3-website-endpoint.png) — Live site rendered via `http://frank-lawrence-cd12097-7646-static-website.s3-website-us-east-1.amazonaws.com/` (zero 404s)

## Architecture

### Primary Path (Matches Udacity `cd12097` Rubric)

```mermaid
flowchart LR
  U["Viewer Browser"] -->|HTTPS| CF["Amazon CloudFront (CachingOptimized + SecurityHeadersPolicy)"]
  CF -->|HTTP port 80| S3W["Amazon S3 Static Website Endpoint"]
  S3W --> B["S3 Bucket (BucketOwnerEnforced + AES-256 + s3:GetObject Policy)"]
  U -.->|Direct HTTP check| S3W
```

- **Template:** [infra/cloudformation/static-website.yaml](infra/cloudformation/static-website.yaml)
- **Why HTTP-only to origin:** S3 static website hosting endpoints serve HTTP only. CloudFront terminates HTTPS for viewers (`redirect-to-https`), compresses assets, caches globally with AWS managed policy `CachingOptimized` (`658327ea-f89d-4fab-a63d-7e88639e58f6`), and adds response security headers using `SecurityHeadersPolicy` (`67f7725c-6f97-4210-82d7-5512b31e9d03`).
- **ACL hardening:** Object Ownership is locked to `BucketOwnerEnforced`, `BlockPublicAcls` and `IgnorePublicAcls` remain `true`, and only `s3:GetObject` is allowed via the bucket policy so the public S3 website endpoint satisfies the rubric without allowing writes or bucket listing.

### Optional Production-Hardened Path (Private Origin + OAC)

```mermaid
flowchart LR
  U["Viewer Browser"] -->|HTTPS| CF["Amazon CloudFront"]
  CF -->|SigV4 via OAC| S3R["Private S3 REST Endpoint (All 4 Public Access Blocks ON)"]
```

- **Template:** [infra/cloudformation/optional-oac-hardened.yaml](infra/cloudformation/optional-oac-hardened.yaml)
- **Policy:** [infra/policies/oac-bucket-policy.json](infra/policies/oac-bucket-policy.json)
- Keeps the bucket completely private and scopes access to `cloudfront.amazonaws.com` using `AWS:SourceArn`. Use `static-website.yaml` for the Udacity submission because the rubric requires direct S3 static website endpoint access.

## Repository Structure

```text
.
├── .github/workflows/
│   ├── ci.yml                         # SHA-pinned tests, bash -n, and zero-secret scan
│   └── deploy-aws.yml                 # Manual OIDC CloudFormation deploy workflow
├── docs/
│   ├── aws-console-walkthrough.md     # Exact console steps & 403 troubleshooting
│   └── starter-README.txt             # Original Udacity starter README
├── evidence/
│   ├── README.md                      # Required rubric screenshot checklist
│   ├── 01-s3-bucket-list.png
│   ├── 02-s3-bucket-objects.png
│   ├── 03-s3-static-website-hosting.png
│   ├── 04-s3-bucket-policy.png
│   ├── 05-cloudfront-distribution.png
│   ├── 06-browser-cloudfront-url.png
│   └── 07-browser-s3-website-endpoint.png
├── infra/
│   ├── cloudformation/
│   │   ├── static-website.yaml        # Primary Udacity rubric template
│   │   └── optional-oac-hardened.yaml # Private S3 + CloudFront OAC template
│   └── policies/
│       ├── bucket-policy.json         # Public read s3:GetObject template
│       ├── oac-bucket-policy.json     # Private OAC bucket policy template
│       └── github-oidc-trust-policy.json
├── scripts/
│   ├── deploy.sh                      # Validates, deploys CFN, syncs S3, invalidates CF
│   ├── teardown.sh                    # Safe confirmed stack + retained bucket cleanup
│   ├── verify_live.py                 # Live HTTP/asset/HTTPS/header verifier
│   └── secret_scan.py                 # Stdlib zero-secret scanner (redacted output)
├── tests/
│   ├── test_infrastructure.py         # CFN, IAM JSON, OIDC, workflows, script tests
│   ├── test_secret_scan.py            # Synthetic leak detection + clean repo check
│   ├── test_verify_live.py            # Local HTTP server verifier tests
│   └── test_website.py                # HTML/CSS/font/image/link validation
├── website/                           # Clean runtime site (26 files, 3.4 MB)
│   ├── index.html                     # Customized to "Frank Lawrence's Travel Blog"
│   ├── post.html                      # Working featured article page (prevents 404s)
│   ├── css/                           # Clean Blog stylesheets
│   ├── img/van-336606_1280.jpg        # Starter hero background image
│   ├── js/clean-blog.min.js           # Scroll-aware navbar script
│   └── vendor/                        # Bootstrap, jQuery, Font Awesome runtime files
├── .env.example
├── .gitignore
├── LICENSE
└── THIRD_PARTY_NOTICES.md
```

## Rubric Coverage Matrix

| Rubric Criterion | Repository Artifact | Verification |
| --- | --- | --- |
| Create S3 bucket visible in AWS Console | `infra/cloudformation/static-website.yaml` (`WebsiteBucket`) | [01-s3-bucket-list.png](evidence/01-s3-bucket-list.png) |
| Upload all website files to S3 bucket | `website/` + `scripts/deploy.sh` | [02-s3-bucket-objects.png](evidence/02-s3-bucket-objects.png) |
| Enable static website hosting | `WebsiteConfiguration` (`index.html` / `index.html`) | [03-s3-static-website-hosting.png](evidence/03-s3-static-website-hosting.png) |
| Allow public access + IAM bucket policy | `PublicAccessBlockConfiguration` + `WebsiteBucketPolicy` + `infra/policies/bucket-policy.json` | [04-s3-bucket-policy.png](evidence/04-s3-bucket-policy.png) |
| Distribute website via CloudFront | `WebsiteDistribution` pointing at S3 website endpoint hostname | [05-cloudfront-distribution.png](evidence/05-cloudfront-distribution.png) |
| Public web browser access (CloudFront + S3 website URLs) | `scripts/verify_live.py` | [06-browser-cloudfront-url.png](evidence/06-browser-cloudfront-url.png), [07-browser-s3-website-endpoint.png](evidence/07-browser-s3-website-endpoint.png) |
| Stand-out suggestion: customize site copy | `website/index.html`, `website/post.html` | Checked by `tests/test_website.py` |

To swap the hero image with a personal photo before deploying, replace `website/img/van-336606_1280.jpg` (or update the `background-image` URL in both HTML files) and re-run `python3 -m unittest discover -s tests -v`.

## Local Validation (No AWS Credentials Required)

```bash
bash -n scripts/*.sh
python3 -m unittest discover -s tests -v
python3 scripts/secret_scan.py
./scripts/deploy.sh --bucket my-123456789012-static-website --dry-run
```

## Deploy to AWS (Cloud Lab or AWS CLI)

Option A — **Automated deployment (AWS CloudShell or local AWS CLI v2):**

```bash
export AWS_REGION="us-east-1"
export BUCKET_NAME="my-<12-digit-account-id>-static-website"
export STACK_NAME="udacity-static-website"

./scripts/deploy.sh --bucket "$BUCKET_NAME" --stack "$STACK_NAME" --region "$AWS_REGION"
```

After CloudFront status reaches **Deployed** (up to 10 minutes), verify all three URLs and security headers:

```bash
python3 scripts/verify_live.py \
  --cloudfront-url "https://<distribution-domain>.cloudfront.net" \
  --website-endpoint "http://${BUCKET_NAME}.s3-website-${AWS_REGION}.amazonaws.com" \
  --object-url "https://${BUCKET_NAME}.s3.${AWS_REGION}.amazonaws.com/index.html" \
  --output evidence/live-verification.json
```

Option B — **AWS Management Console:** follow [docs/aws-console-walkthrough.md](docs/aws-console-walkthrough.md).

## Cleanup / Teardown

`WebsiteBucket` uses `DeletionPolicy: Retain` to prevent accidental loss. When finished with your Cloud Lab session:

```bash
./scripts/teardown.sh \
  --bucket "$BUCKET_NAME" \
  --confirm "$BUCKET_NAME" \
  --stack "$STACK_NAME" \
  --region "$AWS_REGION"
```

## CI/CD & GitHub Actions OIDC

- `.github/workflows/ci.yml` runs on every push and pull request to `main` with read-only permissions and SHA-pinned actions.
- `.github/workflows/deploy-aws.yml` triggers manually via `workflow_dispatch` using short-lived OIDC federation (`id-token: write` scoped to the deploy job only) and `infra/policies/github-oidc-trust-policy.json`. Zero static AWS keys are stored in GitHub Secrets.

## Works Cited

| Publisher | Title | URL | Opened | Rule Applied |
| --- | --- | --- | --- | --- |
| AWS Documentation | S3 static website hosting CloudFormation reference | https://docs.aws.amazon.com/AmazonS3/latest/userguide/WebsiteHosting.html | 2026-12-20 | Configured `WebsiteConfiguration`, `PublicAccessBlockConfiguration`, and `s3:GetObject` bucket policy |
| AWS Documentation | Amazon S3 bucket naming rules and website endpoints | https://docs.aws.amazon.com/AmazonS3/latest/userguide/bucketnamingrules.html | 2026-12-20 | Enforced naming regex, IP/prefix/suffix checks in `deploy.sh`, and region-safe hostname extraction |
| AWS Documentation | CloudFront managed cache policies (`CachingOptimized`) | https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-cache-policies.html | 2026-12-20 | Used policy ID `658327ea-f89d-4fab-a63d-7e88639e58f6` for static asset caching |
| AWS Documentation | CloudFront managed response headers policies (`SecurityHeadersPolicy`) | https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/using-managed-response-headers-policies.html | 2026-12-20 | Attached policy ID `67f7725c-6f97-4210-82d7-5512b31e9d03` on CloudFront default cache behavior |
| AWS Documentation | CloudFront Origin Access Control (OAC) CloudFormation config | https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/aws-properties-cloudfront-originaccesscontrol-originaccesscontrolconfig.html | 2026-12-20 | Built `optional-oac-hardened.yaml` with `s3`, `always`, `sigv4`, and empty `OriginAccessIdentity` |
| AWS Documentation | S3 website endpoint as CloudFront `CustomOriginConfig` | https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/DownloadDistS3AndCustomOrigins.html | 2026-12-20 | Configured `OriginProtocolPolicy: http-only` because S3 website endpoints serve HTTP only |
| AWS Documentation | CloudFormation `Fn::Split` and `Fn::Select` for `WebsiteURL` | https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/intrinsic-function-reference-split.html | 2026-12-20 | Extracted bare origin hostname with `!Select [2, !Split ["/", !GetAtt WebsiteBucket.WebsiteURL]]` |
| AWS re:Post | Prevent confused deputy with `AWS:SourceArn` on OAC | https://repost.aws/knowledge-center/s3-website-cloudfront-error-403 | 2026-12-20 | Scoped optional OAC bucket policy condition to the exact CloudFront distribution ARN |
| GitHub | `actions/checkout` `v7.0.1` release | https://github.com/actions/checkout/releases/tag/v7.0.1 | 2026-12-20 | Pinned immutable commit SHA `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| GitHub | `aws-actions/configure-aws-credentials` `v6.3.3` release | https://github.com/aws-actions/configure-aws-credentials/releases/tag/v6.3.3 | 2026-12-20 | Pinned immutable commit SHA `789683517d297d8e6dae7a179e3ab5483a61a739` |
| GitHub Docs | Configuring OpenID Connect in Amazon Web Services | https://docs.github.com/en/actions/how-tos/security-for-github-actions/security-hardening-your-deployments/configuring-openid-connect-in-amazon-web-services | 2026-12-20 | Scoped `id-token: write` to the deploy job only and locked trust policy `sub` to `main` |
| MDN Web Docs | HTTP security headers (`X-Content-Type-Options`, HSTS, `Referrer-Policy`) | https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/X-Content-Type-Options | 2026-12-20 | Verified required response headers in `scripts/verify_live.py` |

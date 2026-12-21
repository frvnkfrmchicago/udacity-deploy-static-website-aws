# AWS Management Console Walkthrough (Udacity cd12097)

Use this step-by-step guide if deploying manually through the AWS Management Console instead of `scripts/deploy.sh`.

## 1. Create S3 Bucket
1. Open **S3** in the AWS Management Console and select your desired Region (for example, `us-east-1`).
2. Click **Create bucket**.
3. Choose a globally unique name such as `my-<12-digit-account-id>-static-website`.
4. Leave **Object Ownership** on **ACLs disabled (recommended)** (`BucketOwnerEnforced`).
5. Under **Block Public Access settings for this bucket**, uncheck **Block public access to buckets and objects granted through new public bucket or access point policies** and **Block public and cross-account access to buckets and objects through any public bucket or access point policies**. Keep the two ACL block options enabled.
   - If using the Udacity console path verbatim, uncheck **Block all public access** and acknowledge the warning.
6. Click **Create bucket**.

## 2. Upload Website Files
1. Open the bucket and click **Upload**.
2. Upload the **contents** of `website/` directly at bucket root (do NOT upload a wrapping `website/` folder):
   - Files: `index.html`, `post.html`
   - Folders: `css/`, `img/`, `js/`, `vendor/`
3. Click **Upload**.
4. **Adblocker / slow browser workaround:** Upload `website.zip` and extract it from AWS CloudShell:
   ```bash
   aws s3 cp s3://<bucket-name>/website.zip /tmp/site.zip
   unzip /tmp/site.zip -d /tmp/site/
   aws s3 cp /tmp/site/ s3://<bucket-name>/ --recursive
   ```

## 3. Configure Bucket Policy (Permissions Tab)
1. Open the **Permissions** tab -> **Bucket policy** -> **Edit**.
2. Paste `infra/policies/bucket-policy.json`, replacing `REPLACE_WITH_BUCKET_NAME` with your bucket name:
   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Sid": "AddPerm",
         "Effect": "Allow",
         "Principal": "*",
         "Action": ["s3:GetObject"],
         "Resource": ["arn:aws:s3:::<bucket-name>/*"]
       }
     ]
   }
   ```
3. Click **Save changes**.

## 4. Enable Static Website Hosting (Properties Tab)
1. Open the **Properties** tab -> scroll to **Static website hosting** -> **Edit**.
2. Select **Enable**.
3. Hosting type: **Host a static website**.
4. Index document: `index.html`.
5. Error document: `index.html`.
6. Click **Save changes** and copy the **Bucket website endpoint**.
   - Dash format example (`us-east-1`): `http://<bucket-name>.s3-website-us-east-1.amazonaws.com`
   - Dot format example (`us-east-2`): `http://<bucket-name>.s3-website.us-east-2.amazonaws.com`

## 5. Create CloudFront Distribution
1. Open **CloudFront** -> **Create distribution**.
2. **Origin domain:** Do NOT pick the S3 bucket from the dropdown. Paste the bare **Static website hosting endpoint hostname** (`<bucket-name>.s3-website-<region>.amazonaws.com`, without `http://`).
3. **Origin protocol policy:** `HTTP only` (S3 static website endpoints do not accept direct HTTPS).
4. **Origin Shield:** `No`.
5. **Default cache behavior:**
   - Viewer protocol policy: **Redirect HTTP to HTTPS**
   - Allowed HTTP methods: `GET, HEAD`
   - Cache policy: `CachingOptimized`
   - Response headers policy: `SecurityHeadersPolicy` (optional hardening)
6. **Web Application Firewall (WAF):** Choose **Do not enable security protections** for the course lab exercise.
7. **Default root object:** `index.html`.
8. Click **Create distribution** and wait until Status switches from **Deploying** to **Deployed** (up to 10 minutes).

## 6. Troubleshooting 403 Access Denied
- Confirm **Origin domain** is the **S3 static website endpoint**, not the REST bucket endpoint (`<bucket>.s3.amazonaws.com`).
- Confirm **Block Public Access** allows public bucket policies (both policy toggles off).
- Confirm the bucket policy grants `s3:GetObject` on `arn:aws:s3:::<bucket-name>/*` (with `/*`).
- Confirm `index.html` sits at bucket root with exact lowercase filename.
- Wait 10 to 30 minutes if CloudFront initially cached a redirect or error before propagation settled; run a `/*` invalidation after fixing origin or policy settings.

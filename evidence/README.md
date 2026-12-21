# Evidence & Screenshots Checklist

Capture these real screenshots directly from the AWS Management Console and web browser after live deployment with AWS Cloud Lab credentials. Do not commit account credentials, access keys, session tokens, or billing details inside screenshots.

1. `01-s3-bucket-list.png` — Amazon S3 Buckets table showing the newly created bucket name and region.
2. `02-s3-bucket-objects.png` — Bucket Objects tab showing `index.html`, `post.html`, `css/`, `img/`, `js/`, and `vendor/` uploaded directly at bucket root (no extra parent folder).
3. `03-s3-static-website-hosting.png` — Bucket Properties tab showing **Static website hosting: Enabled**, `Index document: index.html`, `Error document: index.html`, and the generated Bucket website endpoint URL.
4. `04-s3-bucket-policy.png` — Bucket Permissions tab showing public bucket policy access allowed (`Block public access` settings configured) and the `s3:GetObject` bucket policy JSON.
5. `05-cloudfront-distribution.png` — CloudFront Distributions table showing status **Deployed** and the generated `*.cloudfront.net` Domain Name.
6. `06-browser-cloudfront-url.png` — Web browser showing `https://<distribution>.cloudfront.net` rendering the site cleanly with zero 404s.
7. `07-browser-s3-website-endpoint.png` — Web browser showing `http://<bucket>.s3-website-<region>.amazonaws.com/` (or dot format in dot regions) rendering the same site.

After running `scripts/verify_live.py --output evidence/live-verification.json`, confirm all checks return `PASS`. Local JSON reports are ignored by `.gitignore` until explicitly reviewed.

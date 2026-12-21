#!/usr/bin/env python3
"""Verify live S3 static website and CloudFront endpoints using Python stdlib."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

KEY_ASSETS = [
    "css/clean-blog.min.css",
    "img/van-336606_1280.jpg",
    "js/clean-blog.min.js",
    "post.html",
    "vendor/bootstrap/css/bootstrap.min.css",
    "vendor/bootstrap/js/bootstrap.bundle.min.js",
    "vendor/fontawesome-free/css/all.min.css",
    "vendor/jquery/jquery.min.js",
]

REQUIRED_SECURITY_HEADERS = [
    "x-content-type-options",
    "x-frame-options",
    "strict-transport-security",
    "referrer-policy",
]


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> None:
        return None


def _fetch(url: str, timeout: float = 15.0, follow_redirects: bool = True) -> tuple[int, dict[str, str], bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": "udacity-static-site-verifier/1.0"})
    opener = urllib.request.build_opener() if follow_redirects else urllib.request.build_opener(_NoRedirectHandler())
    try:
        with opener.open(req, timeout=timeout) as resp:
            headers = {k.lower(): v for k, v in resp.headers.items()}
            return resp.status, headers, resp.read()
    except urllib.error.HTTPError as exc:
        headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
        return exc.code, headers, exc.read() if exc.fp else b""


def _join_url(base_url: str, rel_path: str) -> str:
    return urllib.parse.urljoin(base_url.rstrip("/") + "/", rel_path.lstrip("/"))


def verify_endpoints(
    cloudfront_url: str | None = None,
    website_endpoint: str | None = None,
    object_url: str | None = None,
    expected_text: str = "Frank Lawrence",
    check_assets: bool = True,
    check_security_headers: bool = True,
    timeout: float = 15.0,
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    targets = [
        ("cloudfront", cloudfront_url),
        ("s3_website_endpoint", website_endpoint),
        ("s3_object_url", object_url),
    ]
    configured_targets = [(name, url) for name, url in targets if url]
    if not configured_targets:
        raise ValueError("Provide at least one URL to verify.")

    for name, url in configured_targets:
        assert url is not None
        status, headers, body = _fetch(url, timeout=timeout)
        decoded = body.decode("utf-8", errors="replace")
        passed = status == 200 and expected_text in decoded
        entry: dict[str, Any] = {
            "check": f"{name}_root",
            "url": url,
            "status": status,
            "content_type": headers.get("content-type", ""),
            "expected_text_found": expected_text in decoded,
            "passed": passed,
        }
        if name == "cloudfront":
            entry["x_cache"] = headers.get("x-cache", "")
            if check_security_headers:
                missing = [h for h in REQUIRED_SECURITY_HEADERS if h not in headers]
                entry["missing_security_headers"] = missing
                if missing:
                    entry["passed"] = False
        results.append(entry)

    # Check HTTP -> HTTPS redirect on CloudFront when an https:// URL is provided.
    if cloudfront_url and cloudfront_url.startswith("https://"):
        http_url = "http://" + cloudfront_url[len("https://") :]
        try:
            code, hdrs, _ = _fetch(http_url, timeout=timeout, follow_redirects=False)
            location = hdrs.get("location", "")
            redirect_ok = code in (301, 302, 307, 308) and location.startswith("https://")
            results.append(
                {
                    "check": "cloudfront_https_redirect",
                    "url": http_url,
                    "status": code,
                    "location": location,
                    "passed": redirect_ok,
                }
            )
        except OSError as exc:
            results.append(
                {
                    "check": "cloudfront_https_redirect",
                    "url": http_url,
                    "error": str(exc),
                    "passed": False,
                }
            )

    asset_base = cloudfront_url or website_endpoint
    if check_assets and asset_base:
        for asset in KEY_ASSETS:
            asset_url = _join_url(asset_base, asset)
            status, headers, body = _fetch(asset_url, timeout=timeout)
            results.append(
                {
                    "check": f"asset:{asset}",
                    "url": asset_url,
                    "status": status,
                    "content_type": headers.get("content-type", ""),
                    "bytes": len(body),
                    "passed": status == 200 and len(body) > 0,
                }
            )

    overall_passed = all(item["passed"] for item in results)
    return {
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "overall_passed": overall_passed,
        "total_checks": len(results),
        "failed_checks": sum(1 for item in results if not item["passed"]),
        "results": results,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verify live S3 and CloudFront static website endpoints.")
    parser.add_argument("--cloudfront-url", help="Public HTTPS CloudFront URL (e.g., https://dxxxx.cloudfront.net)")
    parser.add_argument("--website-endpoint", help="S3 static website hosting endpoint URL")
    parser.add_argument("--object-url", help="Direct S3 object URL for index.html")
    parser.add_argument("--expected-text", default="Frank Lawrence", help="Substring expected on index page")
    parser.add_argument("--skip-assets", action="store_true", help="Skip asset availability checks")
    parser.add_argument("--skip-security-headers", action="store_true", help="Skip CloudFront security header checks")
    parser.add_argument("--timeout", type=float, default=15.0, help="HTTP request timeout in seconds")
    parser.add_argument("--output", help="Optional path to write JSON verification report")
    args = parser.parse_args(argv)

    try:
        report = verify_endpoints(
            cloudfront_url=args.cloudfront_url,
            website_endpoint=args.website_endpoint,
            object_url=args.object_url,
            expected_text=args.expected_text,
            check_assets=not args.skip_assets,
            check_security_headers=not args.skip_security_headers,
            timeout=args.timeout,
        )
    except (ValueError, OSError) as exc:
        print(f"Verification error: {exc}", file=sys.stderr)
        return 2

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    for item in report["results"]:
        mark = "PASS" if item["passed"] else "FAIL"
        detail = item.get("status", item.get("error", ""))
        print(f"[{mark}] {item['check']} -> {detail} ({item['url']})")

    print(f"Summary: {report['total_checks'] - report['failed_checks']}/{report['total_checks']} checks passed.")
    return 0 if report["overall_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

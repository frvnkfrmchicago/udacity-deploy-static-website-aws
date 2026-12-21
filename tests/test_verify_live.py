from __future__ import annotations

import functools
import http.server
import sys
import threading
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import verify_live  # noqa: E402


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


class VerifyLiveTests(unittest.TestCase):
    def test_verify_against_local_website_server(self) -> None:
        handler = functools.partial(_QuietHandler, directory=str(REPO_ROOT / "website"))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            report = verify_live.verify_endpoints(
                website_endpoint=base,
                object_url=f"{base}/index.html",
                expected_text="Frank Lawrence",
                check_assets=True,
                check_security_headers=False,
                timeout=5.0,
            )
            self.assertTrue(report["overall_passed"], report)
            self.assertEqual(report["failed_checks"], 0)
            self.assertGreaterEqual(report["total_checks"], 10)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)

    def test_verify_flags_missing_cloudfront_security_headers(self) -> None:
        handler = functools.partial(_QuietHandler, directory=str(REPO_ROOT / "website"))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            base = f"http://127.0.0.1:{port}"
            report = verify_live.verify_endpoints(
                cloudfront_url=base,
                check_assets=False,
                check_security_headers=True,
                timeout=5.0,
            )
            self.assertFalse(report["overall_passed"])
            cf_check = report["results"][0]
            self.assertIn("strict-transport-security", cf_check["missing_security_headers"])
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=2.0)


if __name__ == "__main__":
    unittest.main()

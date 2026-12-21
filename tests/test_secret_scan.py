from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import secret_scan  # noqa: E402


class SecretScanTests(unittest.TestCase):
    def test_repository_has_zero_secrets(self) -> None:
        findings = secret_scan.scan_directory(REPO_ROOT)
        self.assertEqual(findings, [], f"Secret scan found issues: {findings}")

    def test_detects_synthetic_credentials_and_redacts_output(self) -> None:
        # Constructed at runtime so static scanners do not flag this test file.
        fake_aws_id = "AKIA" + "IOSFODNN7EXAMPLE"
        fake_gh = "ghp_" + ("a" * 36)
        fake_pem = "-----BEGIN " + "RSA PRIVATE KEY-----"

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "leak.txt").write_text(
                f"key={fake_aws_id}\ntoken={fake_gh}\n{fake_pem}\n",
                encoding="utf-8",
            )
            (tmp_path / ".env").write_text("AWS_REGION=us-east-1\n", encoding="utf-8")

            findings = secret_scan.scan_directory(tmp_path)
            rules = {item["rule"] for item in findings}
            self.assertIn("aws_access_key_id", rules)
            self.assertIn("github_pat", rules)
            self.assertIn("private_key_block", rules)
            self.assertIn("forbidden_env_or_credentials_file", rules)
            for item in findings:
                self.assertNotIn(fake_aws_id, str(item["preview"]))
                self.assertNotIn(fake_gh, str(item["preview"]))


if __name__ == "__main__":
    unittest.main()

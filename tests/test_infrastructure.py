from __future__ import annotations

import json
import os
import re
import subprocess
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


class InfrastructureTests(unittest.TestCase):
    def test_primary_cloudformation_template_contract(self) -> None:
        template = (REPO_ROOT / "infra/cloudformation/static-website.yaml").read_text(encoding="utf-8")
        required_snippets = [
            'AWSTemplateFormatVersion: "2010-09-09"',
            "Type: AWS::S3::Bucket",
            "Type: AWS::S3::BucketPolicy",
            "Type: AWS::CloudFront::Distribution",
            "ObjectOwnership: BucketOwnerEnforced",
            "SSEAlgorithm: AES256",
            "BlockPublicAcls: true",
            "IgnorePublicAcls: true",
            "BlockPublicPolicy: false",
            "RestrictPublicBuckets: false",
            "WebsiteConfiguration:",
            "IndexDocument: !Ref IndexDocument",
            "ErrorDocument: !Ref ErrorDocument",
            "- s3:GetObject",
            '!Select [2, !Split ["/", !GetAtt WebsiteBucket.WebsiteURL]]',
            "OriginProtocolPolicy: http-only",
            "ViewerProtocolPolicy: redirect-to-https",
            "CachePolicyId: 658327ea-f89d-4fab-a63d-7e88639e58f6",
            "ResponseHeadersPolicyId: 67f7725c-6f97-4210-82d7-5512b31e9d03",
            "HttpVersion: http2and3",
            "S3WebsiteEndpointURL:",
            "S3ObjectURL:",
            "CloudFrontDistributionId:",
            "CloudFrontDomainName:",
            "CloudFrontURL:",
        ]
        for snippet in required_snippets:
            self.assertIn(snippet, template, f"Missing required CloudFormation snippet: {snippet}")

        self.assertNotIn("s3:PutObject", template)
        self.assertNotIn("s3:DeleteObject", template)
        self.assertNotIn("s3:ListBucket", template)
        self.assertNotIn("s3:*", template)

    def test_optional_oac_template_is_private(self) -> None:
        template = (REPO_ROOT / "infra/cloudformation/optional-oac-hardened.yaml").read_text(encoding="utf-8")
        required_snippets = [
            "BlockPublicAcls: true",
            "IgnorePublicAcls: true",
            "BlockPublicPolicy: true",
            "RestrictPublicBuckets: true",
            "Type: AWS::CloudFront::OriginAccessControl",
            "OriginAccessControlOriginType: s3",
            "SigningBehavior: always",
            "SigningProtocol: sigv4",
            'OriginAccessIdentity: ""',
            "Service: cloudfront.amazonaws.com",
            "AWS:SourceArn:",
        ]
        for snippet in required_snippets:
            self.assertIn(snippet, template, f"Missing OAC security snippet: {snippet}")

    def test_iam_and_bucket_policies_valid_json_and_least_privilege(self) -> None:
        policy_dir = REPO_ROOT / "infra/policies"
        policy_files = sorted(policy_dir.glob("*.json"))
        self.assertEqual(len(policy_files), 3)

        for path in policy_files:
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data.get("Version"), "2012-10-17")
            statements = data.get("Statement", [])
            self.assertGreaterEqual(len(statements), 1)
            for stmt in statements:
                actions = stmt.get("Action")
                action_list = [actions] if isinstance(actions, str) else actions
                self.assertNotIn("*", action_list, f"Wildcard Action forbidden in {path.name}")
                self.assertNotIn("s3:*", action_list, f"Wildcard S3 Action forbidden in {path.name}")

        oac_policy = json.loads((policy_dir / "oac-bucket-policy.json").read_text(encoding="utf-8"))
        self.assertIn("AWS:SourceArn", oac_policy["Statement"][0]["Condition"]["StringEquals"])

        oidc_policy = json.loads((policy_dir / "github-oidc-trust-policy.json").read_text(encoding="utf-8"))
        cond = oidc_policy["Statement"][0]["Condition"]["StringEquals"]
        self.assertEqual(cond["token.actions.githubusercontent.com:aud"], "sts.amazonaws.com")
        self.assertEqual(
            cond["token.actions.githubusercontent.com:sub"],
            "repo:frvnkfrmchicago/udacity-deploy-static-website-aws:ref:refs/heads/main",
        )

    def test_github_workflows_pin_shas_and_avoid_unsafe_triggers(self) -> None:
        wf_dir = REPO_ROOT / ".github/workflows"
        if not wf_dir.is_dir():
            wf_dir = REPO_ROOT / "ci/github-workflows"
        wf_files = sorted(wf_dir.glob("*.yml"))
        self.assertGreaterEqual(len(wf_files), 2)
        uses_re = re.compile(r"uses:\s*([^\s#]+)")
        sha_pin_re = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+@[0-9a-f]{40}$")

        for wf in wf_files:
            text = wf.read_text(encoding="utf-8")
            self.assertNotIn("pull_request_target", text, f"Unsafe trigger in {wf.name}")
            self.assertIn("persist-credentials: false", text, f"Missing persist-credentials: false in {wf.name}")
            uses = uses_re.findall(text)
            self.assertGreater(len(uses), 0, f"No actions found in {wf.name}")
            for action_ref in uses:
                self.assertRegex(action_ref, sha_pin_re, f"Action not pinned to full 40-char SHA in {wf.name}: {action_ref}")

    def test_shell_scripts_syntax_strict_mode_and_dry_run(self) -> None:
        scripts = sorted((REPO_ROOT / "scripts").glob("*.sh"))
        self.assertEqual(len(scripts), 2)
        for script in scripts:
            content = script.read_text(encoding="utf-8")
            self.assertIn("set -euo pipefail", content, f"Missing strict mode in {script.name}")
            res = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, f"bash -n failed for {script.name}: {res.stderr}")
            self.assertTrue(os.access(script, os.X_OK), f"Script is not executable: {script.name}")

        deploy = subprocess.run(
            [str(REPO_ROOT / "scripts/deploy.sh"), "--bucket", "my-123456789012-site", "--dry-run"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(deploy.returncode, 0, deploy.stderr)
        self.assertIn("[dry-run] Inputs validated.", deploy.stdout)

        bad_bucket = subprocess.run(
            [str(REPO_ROOT / "scripts/deploy.sh"), "--bucket", "INVALID_UPPERCASE", "--dry-run"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(bad_bucket.returncode, 0)

        teardown = subprocess.run(
            [str(REPO_ROOT / "scripts/teardown.sh"), "--bucket", "my-123456789012-site", "--dry-run"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(teardown.returncode, 0, teardown.stderr)
        self.assertIn("[dry-run]", teardown.stdout)


if __name__ == "__main__":
    unittest.main()

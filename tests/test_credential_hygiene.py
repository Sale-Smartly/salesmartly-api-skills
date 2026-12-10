"""Offline credential regression checks; report locations, never secret values.

Run with: python3 -m unittest discover -s tests -p 'test_credential_hygiene.py' -v
These focused rules complement GitHub secret scanning; they are not a general
purpose secret scanner and do not certify that historical commits are clean.
"""

import hashlib
import re
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
# A fingerprint cannot be used to authenticate. Keep exposed values out of tests.
EXPOSED_CREDENTIAL_SHA256 = {
    "97215473f7a42b3fd67bb3a867597ca228b50947c03a6948afc510cf1d6cd68a",
}
PLACEHOLDERS = {"your_api_key", "your_api_token", "your_token", "your_access_token"}
CREDENTIAL = re.compile(
    r"\b(?:SALESMARTLY_)?(?:api[_-]?key|api[_-]?token|access[_-]?token|token)"
    r"[\"']?\s*[:=]\s*[\"']([A-Za-z0-9_./+=-]{12,})[\"']",
    re.IGNORECASE,
)
WEBHOOK_TOKEN = re.compile(r"\baccess_token=([A-Za-z0-9_-]{12,})", re.IGNORECASE)
ENV_CREDENTIAL = re.compile(
    r"^\s*(?:export\s+)?SALESMARTLY_(?:API_KEY|API_TOKEN)\s*=\s*"
    r"([A-Za-z0-9_./+=-]{12,})\s*(?:#.*)?$"
)
SIGNATURE = re.compile(
    r"(?:External-Sign|MD5\s*签名)\s*[\"']?\s*[:：=]\s*[\"']?([a-f0-9]{32})\b",
    re.IGNORECASE,
)


def credential_locations(text, fingerprints=EXPOSED_CREDENTIAL_SHA256):
    """Return line numbers only, so failures cannot leak credentials into CI logs."""
    found = set()
    for number, line in enumerate(text.splitlines(), 1):
        for pattern in (CREDENTIAL, WEBHOOK_TOKEN, ENV_CREDENTIAL):
            for match in pattern.finditer(line):
                if match.group(1).lower() not in PLACEHOLDERS:
                    found.add(number)
        if SIGNATURE.search(line):
            found.add(number)
        for candidate in re.findall(r"[A-Za-z0-9_./+=-]{12,}", line):
            if hashlib.sha256(candidate.encode()).hexdigest() in fingerprints:
                found.add(number)
    return sorted(found)


class CredentialDetectionTests(unittest.TestCase):
    def test_detects_python_and_json_credentials(self):
        value = "Fixture" + "Secret12345678"
        for assignment in (f'api_key = "{value}"', f'"apiKey": "{value}"'):
            self.assertEqual(credential_locations(assignment), [1])

    def test_detects_credentials_in_environment_examples(self):
        value = "Fixture" + "Secret12345678"
        for assignment in (
            f'export SALESMARTLY_API_KEY="{value}"',
            f"SALESMARTLY_API_KEY={value}",
        ):
            with self.subTest(form=assignment.split("=", 1)[0]):
                self.assertEqual(credential_locations(assignment), [1])

    def test_detects_reusable_signature_and_webhook(self):
        self.assertEqual(credential_locations("External-Sign: " + "a" * 32), [1])
        self.assertEqual(
            credential_locations("https://example.invalid/?access_token=" + "b" * 32),
            [1],
        )

    def test_detects_exposed_value_outside_assignment(self):
        value = "Fixture" + "Secret12345678"
        fingerprints = {hashlib.sha256(value.encode()).hexdigest()}
        self.assertEqual(credential_locations(f"example: {value}&page=1", fingerprints), [1])

    def test_accepts_placeholders_and_runtime_configuration(self):
        for text in (
            'api_key = "your_api_key"',
            '"apiKey": "<your_api_key>"',
            'api_key = os.environ["SALESMARTLY_API_KEY"]',
            "External-Sign: <computed_signature>",
            "https://example.invalid/?access_token=YOUR_ACCESS_TOKEN",
        ):
            self.assertEqual(credential_locations(text), [])


class RepositoryCredentialTests(unittest.TestCase):
    def test_tracked_files_contain_no_credentials(self):
        files = subprocess.check_output(
            ["git", "ls-files", "-z"], cwd=ROOT
        ).decode().split("\0")
        violations = []
        for name in filter(None, files):
            path = ROOT / name
            if not path.is_file():
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for line in credential_locations(text):
                violations.append(f"{name}:{line}")
        self.assertFalse(violations, "Potential credential at " + ", ".join(violations))

    def test_local_credential_files_are_ignored(self):
        for name in (
            "api-key.json", "api-key-temp.json", "api-key-project1.json",
            "scripts/api-key-project2.json", ".env", ".env.local", ".env.production",
        ):
            with self.subTest(path=name):
                result = subprocess.run(
                    ["git", "check-ignore", "--no-index", "-q", "--", name], cwd=ROOT
                )
                self.assertEqual(result.returncode, 0, f"Credential file is not ignored: {name}")

    def test_public_configuration_templates_remain_trackable(self):
        for name in ("api-key.json.example", ".env.example"):
            result = subprocess.run(
                ["git", "check-ignore", "--no-index", "-q", "--", name], cwd=ROOT
            )
            self.assertEqual(result.returncode, 1, f"Template is unexpectedly ignored: {name}")


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Tests for check_addon.py and run.sh. Run: python3 -m unittest discover scripts"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import check_addon as ca  # noqa: E402

DIGEST = "@sha256:" + "a" * 64
GOOD_DOCKERFILE = f"FROM cloudflare/cloudflared:2026.12.2{DIGEST} AS cloudflared\nFROM alpine:3.25{DIGEST}\n"
GOOD_CONFIG = (ca.CONFIG).read_text()
RUN_SH = ca.ROOT / "cloudflared" / "run.sh"


class CheckTests(unittest.TestCase):
    def test_repo_config_passes_with_pinned_dockerfile(self):
        self.assertEqual(ca.check(GOOD_CONFIG, GOOD_DOCKERFILE), [])

    def test_each_forbidden_key_fails(self):
        for key in ["map", "hassio_api", "host_network", "privileged", "full_access", "image", "ports"]:
            with self.subTest(key=key):
                problems = ca.check(GOOD_CONFIG + f"{key}: true\n", GOOD_DOCKERFILE)
                self.assertTrue(any(f"'{key}'" in p for p in problems), problems)

    def test_indented_keys_are_not_mistaken_for_top_level(self):
        config = GOOD_CONFIG.replace("  tunnel_token: password", "  tunnel_token: password\n  map: str?")
        self.assertEqual(ca.check(config, GOOD_DOCKERFILE), [])

    def test_apparmor_off_fails(self):
        problems = ca.check(GOOD_CONFIG + "apparmor: false\n", GOOD_DOCKERFILE)
        self.assertTrue(any("AppArmor" in p for p in problems))

    def test_unpinned_from_fails(self):
        problems = ca.check(GOOD_CONFIG, GOOD_DOCKERFILE.replace(DIGEST, "", 1))
        self.assertTrue(any("digest" in p for p in problems))

    def test_version_mismatch_fails(self):
        df = GOOD_DOCKERFILE.replace("2026.12.2", "2027.1.0")
        problems = ca.check(GOOD_CONFIG, df)
        self.assertTrue(any("doesn't match" in p for p in problems))

    def test_suffix_version_matches(self):
        config = GOOD_CONFIG.replace('version: "2026.12.2"', 'version: "2026.12.2-1"')
        self.assertEqual(ca.check(config, GOOD_DOCKERFILE), [])

    def test_version_ordering(self):
        self.assertLess(ca.version_key("2026.9.0"), ca.version_key("2026.12.2"))
        self.assertLess(ca.version_key("2026.12.2"), ca.version_key("2026.12.2-1"))


class RunShTests(unittest.TestCase):
    """run.sh with RUN_AS=echo prints the command instead of starting cloudflared."""

    def run_sh(self, options):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "options.json")
            if options is not None:
                path.write_text(json.dumps(options))
            env = dict(os.environ, OPTIONS_FILE=str(path), RUN_AS="fakesu",
                       PATH=f"{d}:{os.environ['PATH']}")
            fake = Path(d, "cloudflared")
            fake.write_text("#!/bin/sh\necho 'cloudflared version test'\n")
            fake.chmod(0o755)
            # Stands in for "su -p -s /bin/sh cloudflared -c": shows its args and env.
            su = Path(d, "fakesu")
            su.write_text('#!/bin/sh\necho "ARGS: $*"\necho "ENV_TOKEN: $TUNNEL_TOKEN"\n')
            su.chmod(0o755)
            script = RUN_SH.read_text().replace("/usr/local/bin/cloudflared --version", "cloudflared --version")
            s = Path(d, "run.sh")
            s.write_text(script)
            return subprocess.run(["sh", str(s)], env=env, capture_output=True, text=True)

    def test_missing_token_fails(self):
        r = self.run_sh({"tunnel_token": ""})
        self.assertEqual(r.returncode, 1)
        self.assertIn("No tunnel token", r.stderr)

    def test_missing_options_fails(self):
        r = self.run_sh(None)
        self.assertEqual(r.returncode, 1)

    def test_bad_token_fails(self):
        r = self.run_sh({"tunnel_token": "abc def; rm -rf /"})
        self.assertEqual(r.returncode, 1)
        self.assertIn("doesn't look right", r.stderr)

    def test_token_goes_in_environment_not_arguments(self):
        token = "eyJhIjoiMTIzIiwidCI6IjQ1NiIsInMiOiI3ODkifQ=="
        r = self.run_sh({"tunnel_token": token})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"ENV_TOKEN: {token}", r.stdout)
        args = next(line for line in r.stdout.splitlines() if line.startswith("ARGS:"))
        self.assertNotIn(token, args)
        self.assertIn("--no-autoupdate tunnel run", args)

    def test_token_is_not_logged(self):
        token = "eyJhIjoiMTIzIiwidCI6IjQ1NiIsInMiOiI3ODkifQ=="
        r = self.run_sh({"tunnel_token": token})
        self.assertNotIn(token, r.stderr)
        self.assertNotIn(token, "\n".join(l for l in r.stdout.splitlines() if not l.startswith("ENV_TOKEN")))

    def test_base64url_characters_accepted(self):
        r = self.run_sh({"tunnel_token": "abc_DEF-123="})
        self.assertIn("ENV_TOKEN: abc_DEF-123=", r.stdout)


if __name__ == "__main__":
    unittest.main()

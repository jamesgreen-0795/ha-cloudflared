#!/usr/bin/env python3
"""Checks that keep this app least-privilege and its versions honest.

Run by CI on every push and pull request. No dependencies beyond Python.

  python3 scripts/check_addon.py          check everything
  python3 scripts/check_addon.py --bump   set config.yaml's version to the
                                          pinned cloudflared version, if older
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "cloudflared" / "config.yaml"
DOCKERFILE = ROOT / "cloudflared" / "Dockerfile"

# Any of these would give the app more than the add-on network and its own
# options. Adding one should be a deliberate, reviewed decision, so CI fails.
FORBIDDEN_KEYS = {
    "map", "hassio_api", "hassio_role", "homeassistant_api", "auth_api",
    "host_network", "host_pid", "host_ipc", "host_dbus", "host_uts",
    "privileged", "full_access", "devices", "usb", "uart", "gpio", "udev",
    "video", "audio", "docker_api", "kernel_modules", "devicetree",
    "ports", "ingress", "ingress_port", "panel_icon", "discovery", "services",
    "stdin", "realtime", "journald", "backup_pre", "backup_post",
    # A prebuilt image would bypass building from Cloudflare's image on-device.
    "image",
}

FROM_RE = re.compile(r"^FROM\s+(\S+)", re.MULTILINE)
CLOUDFLARED_RE = re.compile(r"^cloudflare/cloudflared:(\d{4}\.\d+\.\d+)(@sha256:[0-9a-f]{64})?$")
VERSION_RE = re.compile(r'^version:\s*"?([^"\s]+)"?\s*$', re.MULTILINE)


def top_level_keys(text: str) -> dict[str, str]:
    """Top-level keys of a simple YAML file, with the rest of their line."""
    keys = {}
    for line in text.splitlines():
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):(.*)$", line)
        if m:
            keys[m.group(1)] = m.group(2).strip()
    return keys


def pinned_cloudflared(dockerfile: str) -> str:
    for ref in FROM_RE.findall(dockerfile):
        m = CLOUDFLARED_RE.match(ref)
        if m:
            return m.group(1)
    raise SystemExit("Dockerfile has no FROM cloudflare/cloudflared:<version> line.")


def version_key(v: str) -> tuple:
    base, _, suffix = v.partition("-")
    return tuple(int(p) for p in base.split(".")) + (int(suffix or 0),)


def check(config: str, dockerfile: str) -> list[str]:
    problems = []
    keys = top_level_keys(config)

    for key in sorted(FORBIDDEN_KEYS & keys.keys()):
        problems.append(f"config.yaml asks for '{key}', which breaks least privilege.")
    if keys.get("apparmor", "").lower() == "false":
        problems.append("config.yaml turns AppArmor off.")
    if "schema" not in keys or "tunnel_token: password" not in config:
        problems.append("config.yaml must keep tunnel_token as a password field.")

    for ref in FROM_RE.findall(dockerfile):
        if "@sha256:" not in ref:
            problems.append(f"Dockerfile FROM {ref} isn't pinned to a digest.")

    cloudflared = pinned_cloudflared(dockerfile)
    m = VERSION_RE.search(config)
    if not m:
        problems.append("config.yaml has no version.")
    elif m.group(1).split("-")[0] != cloudflared:
        problems.append(
            f"config.yaml version {m.group(1)} doesn't match cloudflared {cloudflared}. "
            "Run: python3 scripts/check_addon.py --bump"
        )
    return problems


def bump() -> bool:
    config = CONFIG.read_text()
    cloudflared = pinned_cloudflared(DOCKERFILE.read_text())
    m = VERSION_RE.search(config)
    current = m.group(1) if m else "0.0.0"
    if current.split("-")[0] == cloudflared:
        return False
    if version_key(cloudflared) < version_key(current):
        raise SystemExit(f"cloudflared {cloudflared} is older than app version {current}; not bumping.")
    CONFIG.write_text(VERSION_RE.sub(f'version: "{cloudflared}"', config, count=1))
    print(f"Bumped app version {current} -> {cloudflared}")
    return True


def main(argv: list[str]) -> int:
    if "--bump" in argv:
        bump()
        return 0
    problems = check(CONFIG.read_text(), DOCKERFILE.read_text())
    for p in problems:
        print(f"::error::{p}")
    if not problems:
        print("All checks passed: least privilege, digests pinned, versions match.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

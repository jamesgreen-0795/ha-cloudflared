# Security policy

## Reporting a vulnerability

Please report it privately through
[GitHub Security Advisories](https://github.com/jamesgreen-0795/ha-cloudflared/security/advisories/new),
not in a public issue. Include what you found, how it could be exploited, and how to reproduce it.

Vulnerabilities in `cloudflared` itself belong with Cloudflare: see
[Cloudflare's disclosure policy](https://www.cloudflare.com/disclosure/). Once Cloudflare ships a
fix, this app picks it up through its normal Dependabot update.

## Design

- **Least privilege.** The app asks Home Assistant for no config folders, APIs, host access,
  ports or devices. CI fails if that changes.
- **No middleman image.** Home Assistant builds the app on your device from Cloudflare's official
  image. There's no prebuilt image from this project.
- **Pinned and reviewed.** Base images are pinned by digest. Updates arrive as Dependabot pull
  requests (after a cooldown) and are merged by a person, never automatically. Third-party
  GitHub Actions are pinned to full commit SHAs.
- **Unprivileged.** The tunnel runs as uid 65532. The token is passed in the environment, not
  on the command line, and isn't logged.
- **No self-update.** `cloudflared` runs with `--no-autoupdate`.

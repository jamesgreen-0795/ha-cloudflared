# Cloudflared (least privilege) for Home Assistant

A Home Assistant app (add-on) that runs a [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/),
so you can reach Home Assistant from outside without opening ports, while giving the app as
little access as possible.

It does one thing: runs Cloudflare's official `cloudflared` with your tunnel token. Everything
else (which hostname goes where, who's allowed in) is set in the Cloudflare dashboard.

## Why another cloudflared app?

The popular community app, [homeassistant-apps/app-cloudflared](https://github.com/homeassistant-apps/app-cloudflared),
is well maintained and has more features. This one exists for people who want the smallest
possible footprint on the box that runs their home:

| | This app | A typical full-featured app |
| --- | --- | --- |
| Access to your Home Assistant config folder (incl. `.storage`, where integrations keep their logins) | **None** | Often read-only access, to configure itself |
| Supervisor / Home Assistant API access | **None** | Often yes |
| Host network, ports, devices, privileged | **None** | Varies |
| Where the image comes from | **Built on your device** from Cloudflare's official `cloudflare/cloudflared` image | Usually a prebuilt image from the app maintainer's registry |
| Base images pinned | **Tag and `sha256` digest** | Usually tag |
| How updates arrive | A Dependabot pull request, merged by a person; then you click Update | Often merged automatically |
| User the tunnel runs as | **Unprivileged (uid 65532)** | Often root |
| Features | Tunnel token only | Local tunnel config, extra hosts, helpers |

CI enforces this: it fails if `config.yaml` ever asks for config folders, APIs, host access,
ports, devices or a prebuilt image, or if a `FROM` line isn't pinned to a digest.

If you need the extra features, use the full-featured app.

## Install

1. In Home Assistant: **Settings → Apps → App store → ⋮ → Repositories**, add
   `https://github.com/jamesgreen-0795/ha-cloudflared`.
2. Install **Cloudflared (least privilege)**. Home Assistant builds it on your device, which
   takes a minute or two.
3. Follow [the setup guide](cloudflared/DOCS.md) to create the tunnel and paste its token.

Turn off **Auto update** for the app if you want to read each release before installing it.

## How updates work

1. Cloudflare or Alpine publishes a new image.
2. After a 3-day cooldown, Dependabot opens a pull request changing the pinned version and digest.
3. A workflow sets the app's version to match, and CI builds both architectures and re-runs the
   least-privilege checks.
4. A maintainer reads it and merges it.
5. Home Assistant shows "Update available". Nothing changes on your device until you click it.

## Security

See [SECURITY.md](SECURITY.md). Please report vulnerabilities privately through GitHub Security
Advisories, not in an issue.

## Licence

MIT. `cloudflared` itself is © Cloudflare, under the Apache License 2.0, and isn't modified here.
This project isn't affiliated with Cloudflare or Home Assistant.

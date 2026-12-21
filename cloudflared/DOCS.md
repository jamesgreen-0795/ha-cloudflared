# Cloudflared (least privilege)

This app runs Cloudflare's official `cloudflared` with your tunnel token and nothing else. It has
no access to your Home Assistant config, its API, the host network or any devices.

## Setup

### 1. Create the tunnel in Cloudflare

1. In the Cloudflare dashboard, go to **Zero Trust → Networks → Tunnels → Create a tunnel** and
   choose **Cloudflared**.
2. Name it (for example `home-assistant`) and copy the **token**: the long string after
   `--token` in the install command shown. You don't need to run that command.
3. Add a **public hostname**, for example `home.example.com`, with:
   - Service type: `HTTP`
   - URL: `homeassistant:8123`

### 2. Lock it down (strongly recommended)

Without this, anyone can reach your Home Assistant login page. In **Zero Trust → Access →
Applications**, add a self-hosted application for the same hostname, with a policy that only
lets in the people or services you choose (for example your email address, with a one-time code).

### 3. Let Home Assistant trust the tunnel

Add this to `configuration.yaml`, then restart Home Assistant:

```yaml
http:
  use_x_forwarded_for: true
  trusted_proxies:
    - 172.30.33.0/24
```

This app can't do it for you, because it has no access to your config. That's deliberate.

### 4. Start the app

Paste the token into the app's **Configuration** tab as `tunnel_token`, save and start the app.
The log should show the tunnel connecting. Then open your hostname.

## Options

| Option | Description |
| --- | --- |
| `tunnel_token` | Your tunnel's token from the Cloudflare dashboard. Stored as a password field. |

Everything else is configured in the Cloudflare dashboard.

## Troubleshooting

- **"No tunnel token set"**: add the token on the Configuration tab.
- **"The tunnel token doesn't look right"**: copy it again; it should be one long string with no
  spaces.
- **400: Bad Request** when opening Home Assistant: step 3 is missing or Home Assistant hasn't been
  restarted since.

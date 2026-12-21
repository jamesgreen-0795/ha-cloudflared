#!/bin/sh
# Start the tunnel with the token from the app's options.
#
# The token is the only input. The tunnel's routes (for example
# home.example.com -> http://homeassistant:8123) are set in the Cloudflare
# dashboard, so this app never needs to read Home Assistant's config.
set -eu

OPTIONS="${OPTIONS_FILE:-/data/options.json}"

if [ ! -r "$OPTIONS" ]; then
    echo "[cloudflared] Can't read $OPTIONS." >&2
    exit 1
fi

# Tunnel tokens are base64url, so they never contain quotes or backslashes.
TOKEN="$(sed -n 's/.*"tunnel_token"[[:space:]]*:[[:space:]]*"\([^"\\]*\)".*/\1/p' "$OPTIONS")"

if [ -z "$TOKEN" ]; then
    echo "[cloudflared] No tunnel token set. Add it on the app's Configuration tab." >&2
    exit 1
fi

case "$TOKEN" in
    *[!A-Za-z0-9_=-]*)
        echo "[cloudflared] The tunnel token doesn't look right. Copy it again from the Cloudflare dashboard." >&2
        exit 1
        ;;
esac

# Pass the token in the environment, not on the command line, so it doesn't
# show up in the process list.
export TUNNEL_TOKEN="$TOKEN"
unset TOKEN

echo "[cloudflared] Starting $(/usr/local/bin/cloudflared --version)"

# Drop root before starting the tunnel. --no-autoupdate: updates only ever come
# through a reviewed version bump of this app. RUN_AS is only overridden by
# the tests.
# shellcheck disable=SC2086 # RUN_AS is a command plus arguments, split on purpose
exec ${RUN_AS:-su -p -s /bin/sh cloudflared -c} \
    'exec /usr/local/bin/cloudflared --no-autoupdate tunnel run'

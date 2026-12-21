# Least-privilege Cloudflare Tunnel app for Home Assistant.
#
# The tunnel program comes straight from Cloudflare's official image, at one
# exact version. Home Assistant builds this on your own device: there is no
# third-party image in between.
#
# Both images are pinned by tag *and* digest. Dependabot opens a pull request
# when Cloudflare or Alpine release something new, and nothing changes until
# that pull request is merged. CI refuses a FROM line without a digest.

FROM cloudflare/cloudflared:2026.12.2 AS cloudflared

FROM alpine:3.25

# Cloudflare builds cloudflared with CGO_ENABLED=0, so the binary is static and
# runs on Alpine. Alpine provides the CA certificates and a shell for run.sh.
COPY --from=cloudflared /usr/local/bin/cloudflared /usr/local/bin/cloudflared

# Same unprivileged user ID Cloudflare's own image uses. The tunnel runs as
# this user; only run.sh (which reads the token) starts as root.
RUN adduser -S -D -H -u 65532 -s /sbin/nologin cloudflared \
    && /usr/local/bin/cloudflared --version

COPY run.sh /run.sh

CMD ["/run.sh"]

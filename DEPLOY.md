# Stage or publish the public ITMO Code site

This repository publishes the static `docs/` tree to GitHub Pages. The **same files** can be served from the root of a VM hostname. The private extension repository, build tools, databases, and credentials are not needed.

## 1. Stage the reviewed revision on the VM

Sign in with a key on a verified SSH host. Run the following in a fresh directory as the site operator, not as root:

```bash
git clone --branch main --single-branch https://github.com/mohammad-nour-alawad/ITMO-Code.git "$HOME/itmocode-public-docs"
cd "$HOME/itmocode-public-docs"

python3 scripts/check-site.py -v

revision=$(git rev-parse HEAD)
install -d "$HOME/itmocode-site/releases"
release=$(mktemp -d "$HOME/itmocode-site/releases/${revision:0:12}.XXXXXX")
git archive --format=tar "$revision:docs" | tar -xf - -C "$release"
chmod 0755 "$release"
printf 'Staged %s in %s\n' "$revision" "$release"
```

For later releases, run `git pull --ff-only origin main` from the existing public checkout and repeat the validation and export. Use a fresh release directory. If the VM cannot reach GitHub, create an archive on a trusted machine with `git archive --format=tar.gz HEAD:docs > itmocode-docs.tar.gz`, copy that one file over verified SSH, and extract it to a new release directory on the VM. Never serve the checkout itself.

## 2. Preview on the VM

If Docker is approved on the VM, run the [official Nginx image](https://hub.docker.com/_/nginx) with only the staged files mounted read-only. This foreground preview binds to loopback, not a public interface:

```bash
docker run --rm --name itmocode-docs-preview \
  --publish 127.0.0.1:8080:80 \
  --mount "type=bind,source=$release,target=/usr/share/nginx/html,readonly" \
  nginx:stable-alpine
```

From another VM shell, verify the expected pages and a static asset:

```bash
for path in / /guide/ /guide/agent-teams/ /guide/plugins-and-mcp/ \
  /guide/troubleshooting/ /workspace/ /privacy.html /terms.html /support/ /assets/site.css; do
  curl --fail --silent --show-error --output /dev/null "http://127.0.0.1:8080$path" || exit 1
done
```

If port 8080 is already used, pick a free port; do not stop another service. An operator can also preview without Docker using `python3 -m http.server 8080 --bind 127.0.0.1 --directory "$release"` as a temporary check, not as a public web server.

## 3. Hand off to the web operator

- Share the revision, release directory and preview result. The operator can serve that directory with the approved web server or container and expose only the site through the managed HTTPS ingress. A proxy on a different machine cannot use the VM's loopback address: let the infrastructure team choose and restrict the upstream listener.
- Keep the prior release. Change the production web root or container mount to the reviewed release, test the configuration, and verify public HTTP 200 responses for the homepage, docs, privacy policy and terms without a login. If something fails, point the web root or mount back to the prior release.
- The HTML currently declares the GitHub Pages URLs as canonical. Leave those, the existing site, and Google branding settings alone until the new hostname is live and accepted as the primary site. When switching, update the canonical URLs and check the new host; Search Console and Google verification are separate.

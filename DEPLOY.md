# Deploy the public ITMO Code docs on a VM

GitHub checks and packages `docs/`. The VM serves the released files; neither the private application repository nor GitHub Pages is needed at runtime.

## Publish an approved release

In GitHub, go to **Actions → Docs CI and release → Run workflow** on `main` and enter a new tag, such as `docs-v1.0.0`. The workflow runs the site and deployment tests, then publishes a [GitHub Release](https://github.com/mohammad-nour-alawad/ITMO-Code/releases) with `itmocode-docs.tar.gz` and `SHA256SUMS`. Push and PR checks do not publish. Never replace an approved release's files: publish a new tag. Limit write and release access to maintainers.

## First deployment on the VM

Use a verified SSH connection. These commands assume Python 3, Git, Docker with Compose, and outbound HTTPS to GitHub and the approved container registry. They run only the docs service and bind its origin to the VM's loopback interface.

```bash
git clone --depth 1 --branch docs-v1.0.0 \
  https://github.com/mohammad-nour-alawad/ITMO-Code.git "$HOME/itmocode-deploy-tools"
cd "$HOME/itmocode-deploy-tools"

export ITMO_DOCS_ROOT="$HOME/itmocode-site"
python3 scripts/deploy-site.py deploy docs-v1.0.0
docker compose -p itmocode-docs -f deploy/compose.yaml up -d
python3 scripts/deploy-site.py deploy docs-v1.0.0 --port 8080
```

The deployer downloads only the public release assets, checks the SHA-256 digest, and stages and checks the pages before switching the web root. The final command verifies the actual NGINX responses. If 8080 is used, choose a free port with `ITMO_DOCS_PORT` and use the same value for `--port`; don't stop unrelated services.

## Updates and rollback

```bash
python3 scripts/deploy-site.py deploy docs-v1.0.1 --port 8080
# If needed, restore a version already deployed to this VM:
python3 scripts/deploy-site.py rollback docs-v1.0.0 --port 8080
```

Live smoke checks must match the release's bytes; a failed check restores the old pointer. Approve a specific version rather than following whichever release happens to be latest. After the first deployment passes, optionally install the included systemd user timer:

```bash
tag=docs-v1.0.0
approval=$(mktemp "$HOME/itmocode-site/.approval.XXXXXX")
printf '%s\n' "$tag" > "$approval"
mv -T "$approval" "$HOME/itmocode-site/approved-tag"

install -d "$HOME/.config/systemd/user"
install -m 0644 deploy/itmocode-docs.{service,timer} "$HOME/.config/systemd/user/"
systemctl --user daemon-reload
systemctl --user enable --now itmocode-docs.timer
```

The timer checks only the approved tag and uses port 8080. Change the unit if you selected a different port; have the VM operator arrange user-service persistence after logout if needed. To promote another release, repeat the atomic approval-file update with its new tag. Before rolling back, pause the timer or approve the rollback tag so the timer doesn't promote the newer release again.

## Public handoff

The infrastructure team configures DNS and TLS at ITMO's approved public ingress. An ingress on a different machine can't reach a loopback-only origin: have the team choose and restrict the upstream listener. Verify the homepage, guides, privacy policy, and terms publicly over HTTPS before switching canonical URLs or retiring GitHub Pages. Don't change Search Console or OAuth settings during this VM deployment.

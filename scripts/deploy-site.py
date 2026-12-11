"""Install or roll back an approved public docs release. Linux and Python 3 only."""

import argparse

import fcntl
import hashlib
import http.server
import io
import os
from pathlib import Path, PurePosixPath
import re
import tarfile
import tempfile
import threading
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler, ProxyHandler

RELEASES = "https://github.com/mohammad-nour-alawad/ITMO-Code/releases/download"
TAG = re.compile(r"docs-v[0-9]{1,6}\.[0-9]{1,6}\.[0-9]{1,6}")
DIGEST = re.compile(r"[0-9a-f]{64}")
ASSET = "itmocode-docs.tar.gz"
ARCHIVE_LIMIT = 16 * 1024 * 1024
SITE_LIMIT = 32 * 1024 * 1024
CONTENT = {".html", ".css", ".svg", ".png", ".md"}
REQUIRED = (
    "index.html", "guide/index.html", "guide/agent-teams/index.html",
    "guide/plugins-and-mcp/index.html", "guide/troubleshooting/index.html", "workspace/index.html",
    "workspace/data-use/index.html", "privacy.html", "terms.html", "support/index.html",
    "assets/site.css", "assets/itmo-code-logo.svg",
)


class DeployError(Exception):
    pass


class HTTPSReleaseAssets(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlsplit(newurl)
        if url.scheme != "https" or url.hostname not in (
            "github.com", "release-assets.githubusercontent.com", "objects.githubusercontent.com",
        ) or url.username or url.password or url.port not in (None, 443):
            raise DeployError("Unexpected release asset redirect")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise DeployError(f"Unexpected redirect while checking {req.full_url}")


def download(tag, asset, limit):
    with build_opener(HTTPSReleaseAssets()).open(f"{RELEASES}/{tag}/{asset}", timeout=15) as result:
        body = result.read(limit + 1)
    if len(body) > limit:
        raise DeployError(f"Release asset exceeds its size limit: {asset}")
    return body


def unpack_site(archive, site):
    """Only copy regular, allowlisted public files; never extract links or modes."""
    seen, extracted = set(), 0
    with tarfile.open(fileobj=io.BytesIO(archive), mode="r|gz") as payload:
        for entry in payload:
            name = PurePosixPath(entry.name.rstrip("/"))
            if not name.parts or name.is_absolute() or any(
                not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]*", part)
                for part in name.parts
            ):
                if name == PurePosixPath(".nojekyll") and entry.isfile() and entry.size == 0:
                    continue
                raise DeployError("Unsafe member name in docs archive")
            if len(seen) >= 300 or name in seen:
                raise DeployError("Too many archive members or duplicate paths")
            seen.add(name)
            destination = site.joinpath(*name.parts)
            if entry.isdir() and entry.size == 0:
                destination.mkdir(parents=True, mode=0o755, exist_ok=True)
                continue
            if not entry.isfile() or name.suffix not in CONTENT or entry.size < 0:
                raise DeployError(f"Unsupported member type in docs archive: {name}")
            extracted += entry.size
            if extracted > SITE_LIMIT:
                raise DeployError("Unpacked docs exceed their size limit")
            destination.parent.mkdir(parents=True, mode=0o755, exist_ok=True)
            with payload.extractfile(entry) as stream:
                contents = stream.read(entry.size)
            if len(contents) != entry.size:
                raise DeployError(f"Incomplete archive member: {name}")
            with destination.open("xb") as file:
                file.write(contents)
            destination.chmod(0o644)


def check_pages(site, port):
    opener = build_opener(ProxyHandler({}), NoRedirect())
    for name in REQUIRED:
        expected = (site / name).read_bytes()
        route = name[:-len("index.html")] if name.endswith("index.html") else name
        with opener.open(f"http://127.0.0.1:{port}/{route}", timeout=5) as reply:
            if reply.status != 200 or reply.read(len(expected) + 1) != expected:
                raise DeployError(f"Live content does not match release: /{route}")


def check_staged(site):
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=site, **kwargs)

        def log_message(self, *_):
            pass

    for page in REQUIRED:
        if not (site / page).is_file() or (site / page).stat().st_size == 0:
            raise DeployError(f"Release is missing required content: {page}")
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), QuietHandler) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            check_pages(site, server.server_port)
        finally:
            server.shutdown()
            worker.join()


def stage(root, tag):
    target = root / "releases" / tag
    expected = download(tag, "SHA256SUMS", 256).decode("ascii").strip()
    match = re.fullmatch(r"([0-9a-f]{64})  itmocode-docs\.tar\.gz", expected)
    if not match:
        raise DeployError("Invalid release checksum format")
    digest = match[1]
    if target.exists():
        if target.is_symlink() or (target / "sha256").read_text().strip() != digest:
            raise DeployError("Existing release differs from GitHub; keep it and use a new version")
        return
    archive = download(tag, ASSET, ARCHIVE_LIMIT)
    if hashlib.sha256(archive).hexdigest() != digest:
        raise DeployError("Checksum mismatch: refusing to stage the archive")

    with tempfile.TemporaryDirectory(prefix=".staging-", dir=root / "releases") as temp:
        release = Path(temp) / tag
        site = release / "site"
        site.mkdir(parents=True, mode=0o755)
        unpack_site(archive, site)
        check_staged(site)
        (release / "sha256").write_text(digest + "\n")
        release.rename(target)


def active_release(root):
    current = root / "current"
    if not current.is_symlink():
        if current.exists():
            raise DeployError("Current web root is not a release symlink; refusing to replace it")
        return None
    target = PurePosixPath(os.readlink(current))
    if len(target.parts) != 3 or target.parts[0] != "releases" or target.parts[2] != "site":
        raise DeployError("Current symlink is not managed by the docs deployer")
    if not TAG.fullmatch(target.parts[1]):
        raise DeployError("Invalid active release tag")
    return target.parts[1]


def point_at(root, tag):
    current = root / "current"
    if tag is None:
        current.unlink()
        return
    with tempfile.TemporaryDirectory(prefix=".switch-", dir=root) as temp:
        pointer = Path(temp) / "current"
        pointer.symlink_to(Path("releases") / tag / "site", target_is_directory=True)
        pointer.replace(current)


def rollout(root, tag, *, pull, port=None):
    if not TAG.fullmatch(tag):
        raise DeployError("Expected an approved tag of the form docs-v1.2.3")
    root.mkdir(parents=True, mode=0o755, exist_ok=True)
    (root / "releases").mkdir(mode=0o755, exist_ok=True)
    with (root / ".deploy.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise DeployError("Another docs deployment is in progress") from error
        old = active_release(root)
        site = root / "releases" / tag / "site"
        if pull and old != tag:
            stage(root, tag)
        release = site.parent
        if release.is_symlink() or site.is_symlink() or not (release / "sha256").is_file() or not site.is_dir():
            raise DeployError("Release is not staged")
        if not DIGEST.fullmatch((release / "sha256").read_text().strip()):
            raise DeployError("Staged release has an invalid checksum marker")
        if old == tag:
            if port:
                check_pages(site, port)
            return old
        check_staged(site)
        point_at(root, tag)
        try:
            if port:
                check_pages(site, port)
        except (DeployError, OSError):
            point_at(root, old)
            raise
        return old


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("deploy", "rollback", "sync"))
    parser.add_argument("tag", nargs="?")
    parser.add_argument("--root", type=Path, default=Path.home() / "itmocode-site")
    parser.add_argument("--port", type=int, help="Verify the live loopback origin; restore old release on failure")
    args = parser.parse_args()
    if args.port is not None and not 1 <= args.port <= 65535:
        parser.error("--port must be a TCP port")
    if (args.action == "sync") == (args.tag is not None):
        parser.error("sync reads the approved-tag file; deploy and rollback require an explicit tag")
    # Keep release contents readable by the static-server user, never writable.
    previous_umask = os.umask(0o022)
    try:
        tag = args.tag or (args.root / "approved-tag").read_text().strip()
        old = rollout(args.root.resolve(), tag, pull=args.action != "rollback", port=args.port)
        print(f"Active docs release: {tag}" + (f" (previous: {old})" if old and old != tag else ""))
    except (DeployError, OSError, UnicodeError, tarfile.TarError) as error:
        parser.exit(1, f"Docs deployment failed: {error}\n")
    finally:
        os.umask(previous_umask)


if __name__ == "__main__":
    main()

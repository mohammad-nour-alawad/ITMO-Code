from pathlib import Path
import hashlib
import importlib.util
import io
import os
import tarfile
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("deploy_site", Path(__file__).with_name("deploy-site.py"))
deploy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deploy)


def archive(files, links=()):
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:gz") as payload:
        for name, body in files.items():
            entry = tarfile.TarInfo(name)
            entry.size = len(body)
            payload.addfile(entry, io.BytesIO(body))
        for name, target in links:
            entry = tarfile.TarInfo(name)
            entry.type = tarfile.SYMTYPE
            entry.linkname = target
            payload.addfile(entry)
    return output.getvalue()


def docs(version):
    return archive({name: f"Public docs {name}: {version}\n".encode() for name in deploy.REQUIRED})


def release_assets(tag, asset, _limit):
    body = docs(tag)
    if asset == "SHA256SUMS":
        return f"{hashlib.sha256(body).hexdigest()}  {deploy.ASSET}\n".encode()
    return body


class DeploymentChecks(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name) / "site"

    @patch.object(deploy, "download", side_effect=release_assets)
    def test_deploy_promote_and_rollback(self, download):
        self.assertIsNone(deploy.rollout(self.root, "docs-v1.0.0", pull=True))
        before = os.readlink(self.root / "current")
        self.assertEqual(deploy.rollout(self.root, "docs-v1.0.1", pull=True), "docs-v1.0.0")
        self.assertIn("docs-v1.0.1", (self.root / "current/index.html").read_text())
        self.assertEqual(deploy.rollout(self.root, "docs-v1.0.0", pull=False), "docs-v1.0.1")
        self.assertEqual(os.readlink(self.root / "current"), before)
        self.assertEqual(download.call_count, 4)

    def test_bad_checksum_leaves_no_current_release(self):
        assets = [b"0" * 64 + b"  itmocode-docs.tar.gz", docs("bad")]
        with patch.object(deploy, "download", side_effect=assets):
            with self.assertRaisesRegex(deploy.DeployError, "Checksum mismatch"):
                deploy.rollout(self.root, "docs-v1.0.0", pull=True)
        self.assertFalse((self.root / "current").exists())
        self.assertFalse((self.root / "releases/docs-v1.0.0").exists())

    @patch.object(deploy, "download", side_effect=release_assets)
    def test_failed_live_probe_restores_existing_pointer(self, _download):
        deploy.rollout(self.root, "docs-v1.0.0", pull=True)
        check_pages = deploy.check_pages

        def check(site, port):
            if port == 18081:
                raise deploy.DeployError("Preview does not match")
            check_pages(site, port)

        with patch.object(deploy, "check_pages", side_effect=check):
            with self.assertRaisesRegex(deploy.DeployError, "Preview does not match"):
                deploy.rollout(self.root, "docs-v1.0.1", pull=True, port=18081)
        self.assertEqual(deploy.active_release(self.root), "docs-v1.0.0")

    def test_static_only_archive(self):
        self.root.mkdir()
        for unsafe in (
            archive({"index.html": b"home"}, [("example.html", "index.html")]),
            archive({"scripts/a.js": b"undeployable"}),
            archive({"../unrelated.html": b"undeployable"}),
        ):
            with self.assertRaises(deploy.DeployError):
                deploy.unpack_site(unsafe, self.root)
        self.assertFalse((self.root.parent / "unrelated.html").exists())

    @patch.object(deploy, "download", side_effect=release_assets)
    def test_does_not_replace_an_unmanaged_current_directory(self, download):
        (self.root / "current").mkdir(parents=True)
        sentinel = self.root / "current/unrelated.txt"
        sentinel.write_text("unchanged")
        with self.assertRaisesRegex(deploy.DeployError, "refusing to replace"):
            deploy.rollout(self.root, "docs-v1.0.0", pull=True)
        self.assertEqual(sentinel.read_text(), "unchanged")
        download.assert_not_called()


if __name__ == "__main__":
    unittest.main()

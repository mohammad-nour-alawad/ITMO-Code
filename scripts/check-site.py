"""Offline structural/link/privacy checks for the buildless GitHub Pages site."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'docs'

class Document(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path, self.links, self.ids, self.tags, self.metas = path, [], set(), [], {}
        self.feed(path.read_text())
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append(tag)
        if 'id' in a:
            if a['id'] in self.ids:
                raise AssertionError(f'Duplicate id in {self.path}: {a["id"]}')
            self.ids.add(a['id'])
        for key in ['href', 'src']:
            if key in a:
                self.links.append(a[key])
        if tag == 'meta':
            self.metas[a.get('name', a.get('http-equiv', ''))] = a.get('content', '')

class WebsiteChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {p.resolve(): Document(p) for p in SITE.rglob('*.html')}
    def test_required_pages_and_accessibility(self):
        self.assertEqual(len(self.docs), 5)
        for d in self.docs.values():
            text = d.path.read_text()
            self.assertIn('<html lang="en">', text)
            self.assertEqual(d.tags.count('h1'), 1)
            self.assertIn('viewport', d.metas)
            self.assertIn('main', d.ids)
            self.assertIn('Skip to content', text)
    def test_relative_project_site_links_and_fragments(self):
        for d in self.docs.values():
            for link in d.links:
                u = urlsplit(link)
                if u.scheme:
                    self.assertIn(u.scheme, ['https', 'mailto'])
                    continue
                self.assertFalse(u.netloc, link)
                self.assertFalse(u.path.startswith('/'), 'Root-relative paths break project Pages sites')
                target = (d.path.parent / unquote(u.path)).resolve() if u.path else d.path.resolve()
                if target.is_dir(): target = target / 'index.html'
                self.assertTrue(target.is_relative_to(SITE.resolve()), link)
                self.assertTrue(target.is_file(), f'{d.path}: {link}')
                if u.fragment:
                    self.assertIn(u.fragment, self.docs[target].ids)
    def test_no_executable_scripts_forms_or_remote_embeds(self):
        for d in self.docs.values():
            self.assertFalse(set(d.tags) & {'script', 'iframe', 'form', 'embed', 'object'})
            self.assertIn("default-src 'none'", d.metas['Content-Security-Policy'])
            for match in re.finditer(r'<(?:img|link)\b[^>]+(?:src|href)="([^"]+)"', d.path.read_text()):
                tag = match.group(0)
                if 'rel="canonical"' not in tag:
                    self.assertFalse(urlsplit(match.group(1)).scheme, tag)
    def test_no_credentials_or_confidential_infrastructure_in_new_html(self):
        for d in self.docs.values():
            self.assertNotRegex(d.path.read_text(), r'GOCSPX-|ya29\.|1//[A-Za-z0-9_-]{20}|AIza[A-Za-z0-9_-]{20}|https?://(?:localhost|127\.|10\.|192\.168\.)')
    def test_privacy_discloses_implemented_data_flow_and_limitations(self):
        p = (SITE/'privacy.html').read_text()
        for phrase in ['SecretStorage', 'PKCE', 'gateway/proxy', 'upstream model', 'not local-only', 'task history', 'Limited Use', 'does not delete Google account data', 'zero retention']:
            self.assertIn(phrase, p)
        self.assertIn('itmocode.support@gmail.com', (SITE/'support/index.html').read_text())
    def test_existing_repository_content_preserved(self):
        import subprocess
        original = subprocess.check_output(['git', 'show', 'cdb745c:README.md'], cwd=ROOT)
        self.assertEqual((ROOT/'README.md').read_bytes(), original)
        for image in (SITE/'images').glob('*.png'):
            self.assertEqual(image.read_bytes(), subprocess.check_output(['git','show',f'cdb745c:{image.relative_to(ROOT)}'],cwd=ROOT))

if __name__ == '__main__': unittest.main()

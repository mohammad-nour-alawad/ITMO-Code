"""Structural/link/privacy checks and an opt-in anonymous deployment check."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote
from urllib.request import build_opener, HTTPRedirectHandler, Request
import os
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'docs'
SITE_URL = 'https://mohammad-nour-alawad.github.io/ITMO-Code/'

PAGES = {
    '': 'index.html',
    'guide/': 'guide/index.html',
    'guide/agent-teams/': 'guide/agent-teams/index.html',
    'guide/plugins-and-mcp/': 'guide/plugins-and-mcp/index.html',
    'guide/troubleshooting/': 'guide/troubleshooting/index.html',
    'privacy.html': 'privacy.html',
    'terms.html': 'terms.html',
    'workspace/': 'workspace/index.html',
    'workspace/data-use/': 'workspace/data-use/index.html',
    'support/': 'support/index.html',
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise AssertionError(f'Unexpected HTTP {code} redirect at {req.full_url}: {newurl}')


class Document(HTMLParser):
    def __init__(self, path):
        super().__init__(convert_charrefs=True)
        self.path, self.links, self.ids, self.tags, self.metas = path, [], set(), [], {}
        self.text, self.headings, self.current_heading, self.canonicals = [], [], None, []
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
        if tag == 'h1': self.current_heading = []
        if tag == 'link' and a.get('rel') == 'canonical': self.canonicals.append(a['href'])
        if tag == 'meta':
            self.metas[a.get('name', a.get('property', a.get('http-equiv', '')))] = a.get('content', '')

    def handle_data(self, data):
        self.text.append(data)
        if self.current_heading is not None: self.current_heading.append(data)
    def handle_endtag(self, tag):
        if tag == 'h1' and self.current_heading is not None:
            self.headings.append(''.join(self.current_heading))
            self.current_heading = None

class WebsiteChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs = {p.resolve(): Document(p) for p in SITE.rglob('*.html')}
    def test_required_pages_and_accessibility(self):
        self.assertEqual(set(self.docs), {(SITE / name).resolve() for name in PAGES.values()})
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
            self.assertNotIn('refresh', d.metas)
            self.assertIn("default-src 'none'", d.metas['Content-Security-Policy'])
            self.assertIn("form-action 'none'", d.metas['Content-Security-Policy'])
            for match in re.finditer(r'<(?:img|link)\b[^>]+(?:src|href)="([^"]+)"', d.path.read_text()):
                tag = match.group(0)
                if 'rel="canonical"' not in tag:
                    self.assertFalse(urlsplit(match.group(1)).scheme, tag)
    def test_no_credentials_or_confidential_infrastructure_in_new_html(self):
        for d in self.docs.values():
            self.assertNotRegex(d.path.read_text(), r'GOCSPX-|ya29\.|1//[A-Za-z0-9_-]{20}|AIza[A-Za-z0-9_-]{20}|https?://(?:localhost|127\.|10\.|192\.168\.)')
    def test_guides_are_discoverable_and_link_to_the_published_docs(self):
        self.assertIn('guide/', self.docs[(SITE / 'index.html').resolve()].links)
        readme = (ROOT / 'README.md').read_text()
        for url, path in PAGES.items():
            document = self.docs[(SITE / path).resolve()]
            self.assertEqual(document.canonicals, [SITE_URL + url])
            if url.startswith('guide/'):
                self.assertIn(SITE_URL + url, readme)
                self.assertIn('aria-label="Documentation navigation"', document.path.read_text())

    def test_vm_export_tree_is_static_content_only(self):
        permitted = {'.html', '.css', '.svg', '.png', '.md'}
        for path in SITE.rglob('*'):
            with self.subTest(path=path):
                self.assertFalse(path.is_symlink())
                if path.is_file():
                    self.assertTrue(path.suffix in permitted or path.name == '.nojekyll')
                    self.assertTrue(path.name == '.nojekyll' or not path.name.startswith('.'))

    def test_privacy_discloses_implemented_data_flow_and_limitations(self):
        p = (SITE/'privacy.html').read_text()
        for phrase in ['SecretStorage', 'PKCE', 'gateway/proxy', 'upstream model', 'not local-only', 'task history', 'Limited Use', 'does not delete Google account data', 'zero retention']:
            self.assertIn(phrase, p)
        self.assertIn('itmocode.support@gmail.com', (SITE/'support/index.html').read_text())
    def test_exact_brand_is_prominent_on_public_pages(self):
        for d in self.docs.values():
            self.assertIn('ITMO Code', d.headings[0])
            self.assertNotIn('noindex', d.metas.get('robots', ''))
            self.assertEqual(len(d.canonicals), 1)
        home = self.docs[(SITE/'index.html').resolve()]
        self.assertEqual(home.headings, ['ITMO Code'])
        self.assertEqual(home.canonicals, [SITE_URL])
        self.assertIn('<title>ITMO Code</title>', home.path.read_text())
        self.assertIn('app-purpose', home.ids)
        self.assertIn('public-access', home.ids)
        for key in ('application-name', 'og:title', 'og:site_name'):
            self.assertEqual(home.metas.get(key), 'ITMO Code')

    def test_homepage_explains_purpose_google_data_use_and_public_access(self):
        home = ' '.join(self.docs[(SITE/'index.html').resolve()].text)
        for phrase in ['desktop extension for Visual Studio Code', 'Google Workspace', 'own AI-provider API account',
                       'No sign-in', 'Gmail, Calendar, Drive, Docs, Sheets, Slides, Chat, Tasks and Forms',
                       'AI-generated non-consensual intimate imagery', 'privacy policy']:
            self.assertIn(phrase, home)
        first_words = ' '.join(home.split()[:170])
        self.assertIn('ITMO Code is a desktop extension for Visual Studio Code', first_words)
        self.assertIn('No sign-in is required to read this website.', first_words)
        for link in ['privacy.html', 'terms.html', 'workspace/', 'workspace/data-use/']:
            self.assertIn(link, self.docs[(SITE/'index.html').resolve()].links)
    def test_privacy_has_actionable_data_and_ai_disclosures(self):
        policy = ' '.join(self.docs[(SITE/'privacy.html').resolve()].text)
        for phrase in ['own API account', 'generalized (non-personalized)', 'Limited Use',
                       'not encrypted by SecretStorage', 'no single automatic expiry', 'support mailbox',
                       'request/log/backup retention', 'Google Account connections', 'Uninstall',
                       'central archive']:
            self.assertIn(phrase, policy)
        for section in ['collection','authorization','sharing','limited-use','retention','deletion','security','telemetry','website']:
            self.assertIn(section, self.docs[(SITE/'privacy.html').resolve()].ids)
    def test_google_data_use_is_specific_and_easy_to_find(self):
        privacy = self.docs[(SITE / 'privacy.html').resolve()]
        detail = self.docs[(SITE / 'workspace/data-use/index.html').resolve()]
        home = self.docs[(SITE / 'index.html').resolve()]
        self.assertIn('privacy-summary', privacy.ids)
        self.assertIn('workspace/data-use/#safeguards', privacy.links)
        self.assertIn('workspace/data-use/', home.links)
        self.assertIn('../../privacy.html', detail.links)
        self.assertTrue({'before', 'example', 'choices', 'safeguards', 'cleanup'}.issubset(detail.ids))
        for app in ('Gmail', 'Google Calendar', 'Google Drive', 'Google Docs', 'Google Sheets',
                    'Google Slides', 'Google Chat', 'Google Tasks', 'Google Forms'):
            self.assertIn(f'<th scope="row">{app}</th>', privacy.path.read_text())
        self.assertIn('Example of sharing for a requested feature', privacy.path.read_text())
        self.assertIn('to develop, improve, or train generalized (non-personalized)',
                      privacy.path.read_text())
        for phrase in ('Gmail forwarding', 'AI-generated non-consensual intimate imagery (AI NCII)'):
            self.assertIn(phrase, ' '.join(home.text))
        self.assertIn('OAuth authorization', ' '.join(detail.text))
        self.assertIn('not image recognition', ' '.join(detail.text))

    def test_current_nine_app_release_not_retired_services_or_controls(self):
        workspace = ' '.join(self.docs[(SITE/'workspace/index.html').resolve()].text)
        for name in ['Gmail', 'Google Calendar', 'Google Drive', 'Google Docs', 'Google Sheets',
                     'Google Slides', 'Google Chat', 'Google Tasks', 'Google Forms']:
            self.assertIn(name, workspace)
        self.assertNotRegex(workspace, r'Classroom|People|Contacts|Developer Preview')
        self.assertIn('ITMO-managed tools using the official Forms REST API', workspace)
        self.assertIn('Google-hosted MCP', workspace)
        self.assertIn('Uninstall', workspace)
    def test_harmful_imagery_prohibition_is_visible_in_home_and_terms(self):
        for name in ['index.html','terms.html']:
            text = ' '.join(self.docs[(SITE/name).resolve()].text)
            self.assertIn('AI-generated non-consensual intimate imagery (AI NCII)', text)
            self.assertIn('prohibited', text)
        self.assertIn('acceptable-use', self.docs[(SITE/'terms.html').resolve()].ids)
    def test_all_public_contact_uses_support_address(self):
        for d in self.docs.values():
            for link in d.links:
                if link.startswith('mailto:'):
                    self.assertEqual(link, 'mailto:itmocode.support@gmail.com')
    def test_previous_icon_and_public_verification_tag_preserved(self):
        import subprocess
        original_logo = subprocess.check_output(['git', 'show', '98df459:docs/assets/mark.svg'], cwd=ROOT)
        self.assertEqual((SITE/'assets/mark.svg').read_bytes(), original_logo)
        home = self.docs[(SITE/'index.html').resolve()]
        self.assertEqual(home.metas.get('google-site-verification'), 'Fr0SRIU0Z73_y8ojvKchxMY03dSVa7gCzh7HD8g0TVA')
    def test_owner_supplied_wordmark_is_active_and_self_contained(self):
        import hashlib
        import xml.etree.ElementTree as ET
        ns = '{http://www.w3.org/2000/svg}'
        expected = [
            '03aecff5543911185e288678c8f87b055d3592bb7710dfb5388aa5502b8d2212',
            '168e51aa31b756bc147224c58572c18077f254780e6879169ac9709461a6afee',
        ]
        for name in ['itmo-code-logo.svg','itmo-code-icon.svg']:
            data = (SITE/'assets'/name).read_text()
            self.assertNotRegex(data, r'<script|<foreignObject|<image|href=|url\(|<!DOCTYPE|<!ENTITY')
            svg = ET.fromstring(data)
            self.assertEqual(svg.tag, ns+'svg')
            paths = list(svg.iter(ns+'path'))
            self.assertEqual([hashlib.sha256(path.attrib['d'].encode()).hexdigest() for path in paths], expected)
            self.assertTrue(all(path.attrib['fill'] == '#e6e6e6' for path in paths))
        for d in self.docs.values():
            self.assertTrue(any(link.endswith('assets/itmo-code-logo.svg') for link in d.links))
            self.assertTrue(any(link.endswith('assets/itmo-code-icon.svg') for link in d.links))
            self.assertIn('alt="ITMO Code"', d.path.read_text())
    def test_branding_png_exports_are_square_and_bounded(self):
        import struct
        for size in [120,512]:
            data = (SITE/'assets'/f'itmo-code-oauth-{size}.png').read_bytes()
            self.assertEqual(data[:8], b'\x89PNG\r\n\x1a\n')
            self.assertEqual(data[12:16], b'IHDR')
            self.assertEqual(struct.unpack('>II', data[16:24]), (size,size))
            self.assertLess(len(data), 1024*1024)
    @unittest.skipUnless(os.environ.get('ITMO_SITE_CHECK_LIVE') == '1', 'opt-in live HTTPS check')
    def test_exact_published_urls_serve_current_html_to_anonymous_visitors(self):
        opener = build_opener(NoRedirect())
        base = os.environ.get('ITMO_SITE_BASE_URL', SITE_URL).rstrip('/') + '/'
        for remote, local in PAGES.items():
            with self.subTest(page=remote):
                req = Request(base + remote, headers={'Cache-Control': 'no-cache'})
                with opener.open(req, timeout=20) as response:
                    self.assertEqual(response.status, 200)
                    self.assertEqual(response.geturl(), base + remote)
                    self.assertEqual(response.headers.get_content_type(), 'text/html')
                    self.assertIsNone(response.headers.get('WWW-Authenticate'))
                    self.assertIsNone(response.headers.get('Location'))
                    self.assertNotRegex(response.headers.get('X-Robots-Tag', '').lower(), r'\b(noindex|none)\b')
                    self.assertEqual(response.read(), (SITE/local).read_bytes())
    def test_existing_repository_content_preserved(self):
        import subprocess
        original = subprocess.check_output(['git', 'show', 'cdb745c:README.md'], cwd=ROOT)
        readme = (ROOT / 'README.md').read_bytes()
        without_docs_links, count = re.subn(
            rb'^## User documentation\n\n.*?(?=^<p align="center">)', b'', readme, count=1, flags=re.MULTILINE | re.DOTALL
        )
        self.assertEqual(count, 1)
        self.assertEqual(without_docs_links, original)
        for image in (SITE/'images').glob('*.png'):
            self.assertEqual(image.read_bytes(), subprocess.check_output(['git','show',f'cdb745c:{image.relative_to(ROOT)}'],cwd=ROOT))

if __name__ == '__main__': unittest.main()

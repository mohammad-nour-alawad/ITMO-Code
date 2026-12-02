# Public website

This repository contains public product information only. The existing README and screenshots are retained. GitHub Pages serves **`main:/docs`** without a framework, package installation, executable JavaScript, analytics, remote fonts or application credentials.

## Public pages

- Home: <https://mohammad-nour-alawad.github.io/ITMO-Code/>
- Workspace: <https://mohammad-nour-alawad.github.io/ITMO-Code/workspace/>
- Privacy: <https://mohammad-nour-alawad.github.io/ITMO-Code/privacy.html>
- Terms: <https://mohammad-nour-alawad.github.io/ITMO-Code/terms.html>
- Support: <https://mohammad-nour-alawad.github.io/ITMO-Code/support/>

All public contact uses **itmocode.support@gmail.com**. Do not copy private extension source, configuration, tokens, credentials, internal endpoint names or confidential infrastructure details into this repository.

## Validation

```sh
python3 scripts/check-site.py -v
```

This checks project-path links, page structure, local assets, absence of scripts/forms/remote embeds, privacy disclosures, obvious credential patterns, and preservation of the original README/screenshots. It is not a security certification or proof of Google verification.

## Search Console ownership

1. Sign in with an Owner/Editor account for the OAuth Cloud project.
2. Add **URL-prefix** property `https://mohammad-nour-alawad.github.io/ITMO-Code/` in <https://search.google.com/search-console>.
3. Choose **HTML tag** and copy the exact supplied `google-site-verification` meta element into the labelled location in `docs/index.html`'s `<head>`. It is a public ownership-verification token, not an OAuth secret. Commit and publish, verify the live page source, then click Verify. Keep the tag after verification.
4. This verifies only the project URL prefix. It does not automatically verify the host root `https://mohammad-nour-alawad.github.io/`. If Google's OAuth verifier requires ownership at the top-private hostname, verify that root separately. That normally means adding the real meta tag/file to a user-site repository named `mohammad-nour-alawad.github.io`. Inspect and preserve any existing root site first. A verification file under `/ITMO-Code/` does not prove a requested root file location.
5. Candidate OAuth authorized domain: **`mohammad-nour-alawad.github.io`**, with no scheme, slash or path. Do not enter `github.io` or attempt DNS verification of a domain you do not control.

**Important limitation:** Google requires ownership verification of the top private domain and a suitable product homepage. Search Console URL-prefix verification is not approval for OAuth verification. Current official documentation does not guarantee acceptance of a GitHub Pages subdomain. If the Console or reviewer rejects it, obtain an operator-controlled domain, verify it, and serve these same pages through GitHub Pages with the custom domain. Hosting can remain free; a domain may have a registration cost. Do not claim ownership of GitHub's shared domain.

Sources: [Google brand/domain verification](https://developers.google.com/identity/protocols/oauth2/production-readiness/brand-verification#authorized-domains), [homepage requirements](https://support.google.com/cloud/answer/13807376), [Search Console methods](https://support.google.com/webmasters/answer/9008080), [GitHub Pages sources](https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site).

## Policy maintenance

Review the privacy policy whenever data flow changes. It distinguishes tokens in SecretStorage from content in task histories and AI-provider/gateway processing, and does not promise zero retention, local-only processing or automatic deletion of upstream copies. Before public distribution, the operator must confirm actual downstream processing/retention terms, required Google verification and any applicable security assessment. Website publication does not establish those facts.

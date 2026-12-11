# Public website

This repository contains public product information only. The existing README and screenshots are retained. GitHub Pages serves **`main:/docs`** without a framework, package installation, executable JavaScript, analytics, remote fonts or application credentials.

## Public pages

- Docs: <https://mohammad-nour-alawad.github.io/ITMO-Code/guide/>

- Home: <https://mohammad-nour-alawad.github.io/ITMO-Code/>
- Workspace: <https://mohammad-nour-alawad.github.io/ITMO-Code/workspace/>
- Google data guide: <https://mohammad-nour-alawad.github.io/ITMO-Code/workspace/data-use/>
- Privacy: <https://mohammad-nour-alawad.github.io/ITMO-Code/privacy.html>
- Terms: <https://mohammad-nour-alawad.github.io/ITMO-Code/terms.html>
- Support: <https://mohammad-nour-alawad.github.io/ITMO-Code/support/>

All public contact uses **itmocode.support@gmail.com**. Do not copy private extension source, configuration, tokens, credentials, internal endpoint names or confidential infrastructure details into this repository.

## Validation

```sh
python3 scripts/check-site.py -v
```

This checks project-path links, page structure, local assets, absence of scripts/forms/remote embeds, privacy disclosures, obvious credential patterns, and preservation of the original README/screenshots. It is not a security certification or proof of Google verification.

## VM staging

Follow [the docs-only deployment guide](DEPLOY.md) to export a reviewed revision and preview it without exposing the repository or publishing an endpoint.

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


## Verification-content update — 7 December 2026

The homepage now identifies **ITMO Code** in its main heading and explains both its coding purpose and optional Google-data use in public, server-rendered HTML. The privacy policy includes the actual nine-app surface, data categories and purposes, separate local authorization/history, user-selected AI API services, optional gateways, Limited Use/no generalized-model-training commitments, retention, deletion and protection limits. The homepage and terms prohibit AI-generated non-consensual intimate imagery (AI NCII).

The maintainer confirms that the connector has no central maintainer-hosted archive of Google content and that users normally choose AI services using their own API accounts. This does not mean there is no local history, support correspondence, optional usage telemetry or downstream provider processing. The published policy makes these distinctions rather than promising universal zero retention or encrypted conversation history.

Domain ownership, DNS/custom-domain configuration and the existing logo are intentionally unchanged. The supplied public Search Console tag remains in place. These content updates are **not** evidence that Google has accepted the domain, logo or OAuth application.

Keep the OAuth app name exactly `ITMO Code`. After the separately pending ownership/logo issues are resolved, use the public homepage, `privacy.html` and `terms.html` URLs in the final submission. Wait the interval Google requested after ownership verification; do not resubmit with unresolved findings. See [Google homepage guidance](https://support.google.com/cloud/answer/13807376), [privacy guidance](https://support.google.com/cloud/answer/13806988) and [brand/name guidance](https://support.google.com/cloud/answer/13804963).

Do not label arbitrary user-selected AI providers as approved processors. Their actual API settings, retention, training permissions and any gateway agreements must support Google-data use; names such as “popular providers” do not establish that fact. This policy does not certify third-party configurations.


## Owner-supplied logo — 7 December 2026 (subsequent update)

At the owner's request, the public header and favicon now use the ITMO Code vector
wordmark supplied after the content remediation. The previous navigation icon remains
in the repository for history. See [asset provenance and exact variants](docs/assets/BRANDING.md).
The earlier remediation record's “logo unchanged” statement describes that earlier step,
not this subsequent logo update. Domain/ownership settings remain unchanged, and no
Google Cloud logo upload or verification submission has been performed.

Branding downloads: [512 px PNG](https://mohammad-nour-alawad.github.io/ITMO-Code/assets/itmo-code-oauth-512.png),
[120 px PNG](https://mohammad-nour-alawad.github.io/ITMO-Code/assets/itmo-code-oauth-120.png),
[original-aspect vector](https://mohammad-nour-alawad.github.io/ITMO-Code/assets/itmo-code-logo.svg).
Use only with appropriate permission for the branding; a matching logo does not prove
that Google will accept the brand identity.

## Verification regression check

The exact submitted homepage URL serves plain HTML with both the title and main
heading set to `ITMO Code`, and the product purpose, Google-data use, and
acceptable-use rules are visible without visiting any login page.

After each Pages deployment, run:

```sh
ITMO_SITE_CHECK_LIVE=1 python3 scripts/check-site.py -v
```

This checks the public page URLs without cookies or redirects and confirms their
HTML matches the checked-out release. It does not check OAuth-domain ownership
or substitute for Google's branding review. Hosting and logo are unchanged by
this homepage/content update.

## Branding re-review evidence

The exact URLs under **Public pages** are the public product and policy pages, not an OAuth consent flow or an app login. The registered product name is displayed as **ITMO Code** in the homepage heading and page metadata. The homepage explains what the extension does without a Google account, why the optional connector requests Google permissions, and where to find the full privacy policy and terms. The [Google data guide](docs/workspace/data-use/index.html) documents a real type of request, where its data travels, technical safeguards against misuse, and how to withdraw access and remove retained records.

Run the anonymous verification check above against the public URLs before resubmitting. It checks exact HTTP 200 HTML responses and the deployed bytes, with no redirects, authentication challenge, or no-index header. This is evidence for a reviewer; it does not simulate Google's verifier, prove ownership, or certify every downstream provider. When ownership is resolved, wait Google's requested interval and use the exact URLs in the active branding submission. If the homepage findings recur after that, request a manual review with the public page evidence rather than repeatedly changing the product name or OAuth configuration.

The website describes implemented controls and Limited Use commitments. Production approval can also depend on how the app is operated, including the terms, training restrictions, retention and security of any configured AI or gateway route. Do not claim those have been independently approved merely because the policy is public.

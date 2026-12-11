# West Wood Design — Website

Static site for [www.westwooddsgn.com](https://www.westwooddsgn.com/), the sole official domain, hosted on Azure Static Web Apps.

## Structure

- `index.html`, `portfolio.html`, `about.html`, `quote.html`: public pages
- `css/style.css`, `js/main.js`, `images/`: static assets
- `robots.txt`, `sitemap.xml`: crawler configuration and preferred URLs
- `staticwebapp.config.json`: route aliases and security headers
- `scripts/seo_check.py`: dependency-free Python SEO regression and HTTP checks
- `.github/workflows/`: Azure deployment, SEO source checks and production SEO checks

## Business identity and search

Use West Wood Design as the public brand and West Wood Design LLC as the legal name. The current website publishes Port Angeles, WA; (949) 529-4249; info@westwooddsgn.com; and Washington State contractor registration WESTWWD747KQ (owner-confirmed active on 2026-12-10). Keep visible content, JSON-LD, directories and quote contact information synchronized. Do not publish an unapproved street address or unverified profile links. Confirm changes to contact details or service coverage with the owner.

Canonical URLs are the www homepage (`/`) and the existing `.html` paths. Extensionless aliases remain supported. If adding public pages, add matching canonical tags and update the sitemap and checks. Keep robots directives consistent with Cloudflare's effective production policy. OAI-SearchBot is explicitly allowed; the wildcard also allows other crawlers (including GPTBot unless another policy blocks it). Training-crawler policy is a separate owner decision.

## Quote form

The existing Formspree integration is configured in `quote.html` and `js/main.js`. Do not submit a live inquiry as part of SEO checks. The optional referral dropdown includes ChatGPT Search (`chatgpt`).

## Deployment and domain

- Azure Static Web Apps resource: `wonderful-smoke-05fd4c810`.
- Deployment workflow: `.github/workflows/azure-static-web-apps-wonderful-smoke-05fd4c810.yml`.
- Pushes to `main` deploy automatically unless CI is skipped. Pull requests can trigger preview deployments.
- Registrar: Network Solutions; DNS and apex-to-www forwarding: Cloudflare (owner-reported verification 2026-12-02).
- Preserve paths and query strings in permanent apex redirects. Do not change DNS or deploy without owner approval.

## Verification

Run from a checkout of the proposed branch before merge:

```sh
python scripts/seo_check.py
```

The SEO workflow runs source-only checks on PRs and main pushes (and supports manual runs). A review-only commit with `[skip ci]` deliberately skips initial PR checks and preview deployment; run the source check locally before approval. When the owner approves deployment, do not include `[skip ci]` in the merge/squash commit message.

### Automated production verification

The [Production SEO checks](https://github.com/semigh/westwooddsgn-web/actions/workflows/production-seo-check.yml) workflow runs after a successful Azure CI/CD push deployment to `main`. It checks out the triggering deployment revision, ignores pull-request preview deployments and failed deployments, and retries temporary failures up to three attempts. The workflow reports its final result in GitHub Actions; it does not deploy or use Azure credentials. GitHub notification delivery depends on your Actions notification settings.

To check production without a deployment, open GitHub Actions → Production SEO checks → Run workflow → main. Manual checks use the selected main revision, so run after any in-progress deployment finishes. The checks inspect the current public site; a newer deployment can supersede an earlier one while verification is running. They do not prove that every deployed byte matches the source revision.

Local fallback (from the deployed revision):

```sh
python scripts/seo_check.py --live
```

The live mode makes GET requests only. It checks the canonical pages, robots.txt, sitemap.xml, redirect path/query preservation, true 404s, CSS and logo using simulated crawler user agents. It cannot establish access from real crawler IPs or indexing status. Review Cloudflare security events and Google/Bing webmaster reports separately. Never submit the quote form in these checks.

## TODO

- Add team photos to About and real portfolio case studies.
- Verify actual crawler access and submit the sitemap in webmaster consoles after deployment.
- Confirm directory consistency and customer-facing address policy before expanding business listings.

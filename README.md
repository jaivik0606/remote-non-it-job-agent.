# Worldwide Job Agent — Cloudflare Edition (JavaScript)

This edition replaces the Python/FastAPI backend with Cloudflare Pages Functions (JavaScript) and Cloudflare D1 (SQLite-compatible managed database). The dashboard and `/api/*` endpoints run on the same Cloudflare Pages domain, so there is no Render service URL and no CORS setup to troubleshoot.

## Included

- Responsive dashboard for desktop and Android browsers.
- Resume upload for PDF, DOCX, TXT and Markdown; PDF/DOCX text extraction runs in the JavaScript backend.
- Resume-derived role suggestions, editable target roles and keyword-based match scoring.
- Free public feeds: Arbeitnow, Remotive, Remote OK, Jobicy and Himalayas.
- Optional public Greenhouse, Lever and Ashby boards configured with environment variables.
- D1 persistence for resume/profile, discovered jobs, application status, references, recruiter contacts and follow-up dates.
- Search filters, deduplication, job details, CSV export, tailored resume/cover-letter drafts, six CV presentation styles, batch draft preparation and recruiter follow-up tracking.
- Chrome autofill helper retained in `../chrome-extension` (see note below).

No Python runtime, paid AI API, local model or always-on PC is required. Matching and tailoring are lightweight rules, not a generative AI model.

## Deploy on Cloudflare Pages (free tier)

1. Create/sign in to a Cloudflare account: https://dash.cloudflare.com/ .
2. In **Workers & Pages → Create → Pages → Connect to Git**, connect the GitHub repository containing this project.
3. Set the **Root directory** to `cloudflare-pages`.
4. Set the **Build command** to `npm install --no-audit --no-fund` so the PDF/DOCX parsing packages are installed. Set the **Build output directory** to `.` (the current project root).
5. Deploy. Cloudflare Pages will serve `index.html` and the Functions under `functions/api/`.
6. In **Storage & databases → D1 SQL Database**, create a database named `worldwide-job-agent-db`.
7. Open the database's **Console**, paste the contents of `migrations/0001_init.sql`, and execute it.
8. In your Pages project, open **Settings → Functions → D1 database bindings**. Add a binding with variable name `DB` and select `worldwide-job-agent-db`. Save and redeploy.
9. In **Settings → Variables and Secrets**, add a secret named `APP_API_KEY`. Generate a long random password (at least 32 characters). Do not put it in GitHub or in source files.
10. Redeploy after adding the binding and secret. Open your Pages site, enter the secret in the dashboard's **Cloudflare APP_API_KEY secret** field, and tap **Connect**. Leave Backend URL blank.
11. Open `https://YOUR-PAGES-SITE.pages.dev/api/health`. It should return JSON with `ok: true`. The dashboard's status should then say Connected after the key is entered.

### Optional company ATS boards

In Pages project **Settings → Variables and Secrets**, optionally add comma-separated variables:
- `GREENHOUSE_BOARDS` — public Greenhouse board slugs
- `LEVER_BOARDS` — public Lever company slugs
- `ASHBY_BOARDS` — public Ashby job-board slugs

Use public board slugs only. Do not add private account URLs or credentials. Redeploy after changing variables.

## Important privacy and free-tier notes

- This is a **single-owner / trusted-user** deployment. The resume and job records are stored in one D1 database. Anyone who has both the site address and `APP_API_KEY` can access that shared data. Keep the key private and do not share it. The dashboard stores the key in that browser's local storage; enter it separately on each device/browser.
- Do not disable the API-key protection. The health endpoint is public but reveals only whether the service is alive and the job count / resume-loaded flag.
- Cloudflare free-plan limits and product terms can change. D1 is persistent managed storage, but it has quotas and request limits; large-scale frequent polling may exceed them.
- The app is not a fully isolated multi-user SaaS. Do not use one shared deployment for unrelated users or upload sensitive documents if you cannot protect the key.
- Public job feeds may rate-limit, change their schemas or be unavailable. A failed source is reported separately; it does not mean there are no jobs.
- This is a broad starter set, not 90+ board integrations and not a guarantee of finding every vacancy worldwide.
- Application drafts are prepared for manual review. The app does not submit applications, bypass logins/CAPTCHAs, send recruiter emails or track email opens.
- Tailoring reorders resume content and uses existing facts only. It does not invent qualifications, employers, dates or metrics. Review all drafts.
- CV Studio downloads HTML. Open the file and use **Print → Save as PDF** to create a PDF. The six styles are lightweight, not premium graphic templates.
- The Chrome extension helper is not yet wired to the Cloudflare deployment. To use it with this cloud edition, edit `chrome-extension/popup.js` and set its API base URL to your Cloudflare Pages site; then update `manifest.json` host permissions to that site. It only fills common fields and never clicks Submit.

## Local testing

Install Node.js 20+, then from `cloudflare-pages` run `npm install`. For local Pages Functions + D1 testing, install Wrangler and use `npx wrangler pages dev . --d1 DB=<your-database-id>`. Configure a local `APP_API_KEY` secret using Wrangler's local secrets workflow. Production deployment through the Cloudflare dashboard is simpler for first-time setup.

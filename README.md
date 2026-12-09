# Worldwide AI Job Agent v2.0

A local FastAPI + browser application for broad job discovery, company ATS-board searches, master-resume upload, AI tailoring and application tracking.

## Included capabilities

- Six live public feeds: Jobicy, Remote OK, Arbeitnow, Remotive, Himalayas and Working Nomads. Each source reports success/failure and returned counts; no silent one-job success state.
- Employer career-site search through public Greenhouse, Lever (US/EU), Ashby and Workable job-board endpoints. Add one board per line as `provider:slug` (examples in the UI).
- All job families; role keywords are optional. Work arrangement filters: any, remote, hybrid, on-site. Employment filters: any, full-time, part-time, contract, freelance, internship.
- Country / location matching, deduplication, result export and saved application tracker.
- Targeted search-engine queries for employer career pages and ATS domains to discover less-advertised vacancies.
- Upload master resume in PDF, DOCX, TXT or MD; backend extracts text locally.
- AI-generated tailored ATS resume, cover letter, match report, gaps and recruiter checklist using an OpenAI-compatible API. Supply your own provider API key; it is used for the request and not persisted by the app.
- Reference/referral field and candidate-controlled application tracking.

## Run locally

1. Install Python 3.10+.
2. Windows: double-click `start_windows.bat`.
3. macOS/Linux: run `./start_mac_linux.sh`.
4. Open `http://127.0.0.1:8000`.

## Search coverage and limitations

There is no single free API that can search every public job board, every company career page and all so-called hidden jobs. Public feeds and ATS APIs expose only their own indexed vacancies. To expand company coverage, add the employer's board slug in the ATS section. The directory lists the 90 platforms from the supplied infographic, but it cannot scrape all of them: many require accounts, block automated access, have paid tiers, or do not publish a public search API. Search-engine links help locate additional company career pages; they do not guarantee complete indexing.

The backend searches public vacancy data only. It does not log into job boards, bypass CAPTCHAs, evade access controls, or automatically submit forms. Most ATS providers do not offer public application-submission APIs. The app prepares the application pack and opens the original employer application page. Human review and submission are required; per-application consent is essential. Never submit fabricated reference details.

The AI does not guarantee ATS ranking, interviews or selection. Always review the generated resume for accuracy. Keep API keys private. Uploaded resumes are processed by your local backend; do not expose the local server publicly without authentication and security hardening.

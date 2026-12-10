# Worldwide Job Agent — Free lightweight edition

A local-first job discovery dashboard for Windows 10 (including low-memory PCs) with a responsive interface that can also be opened from Android on the same Wi-Fi network.

## What is included

- Resume upload: PDF, DOCX, TXT and Markdown.
- Resume-derived role suggestions; target roles remain editable and are not limited to IT or any single industry.
- Free public job feeds: Arbeitnow, Remotive, Remote OK, Jobicy and Himalayas.
- Public employer ATS endpoints for Greenhouse, Lever and Ashby, configurable by company board slug.
- SQLite storage, deduplication, filters, match scoring, job status tracking, referral/reference field and CSV export.
- Tailoring draft and cover-letter draft based only on supplied resume text.
- Mobile-responsive browser dashboard; no large local language model required.

## Windows setup

1. Install Python 3.10 or newer.
2. Extract this ZIP to a folder.
3. Double-click `start_windows.bat`.
4. Open `http://127.0.0.1:8000` in the browser.
5. Upload your resume, review suggested roles, then select **Search jobs now**.

The first start installs small Python dependencies. No API key, paid AI plan, Ollama, Claude or ChatGPT subscription is required.

## Android access

Run the app on your Windows computer. Connect the Android phone to the same Wi-Fi network, find the Windows computer's local IPv4 address (`ipconfig`), then open `http://WINDOWS-IP:8000` on the phone. Allow Python through Windows Firewall on a private network if prompted. The server must remain running. This is a responsive web dashboard, not a standalone Android APK.

## Add company career sites

Edit `config.json`. Add the company's public ATS board slug under `ats_companies`:
- Greenhouse: `greenhouse` array
- Lever: `lever` array
- Ashby: `ashby` array

Examples of slug format are the segment used in the public board URL. Do not add private account URLs or credentials. Restart the app after editing.

## Matching and accuracy

The match score is a transparent, lightweight keyword-overlap heuristic with a small title/workplace bonus. It is **not** an employer ATS score, probability of interview, or guarantee of eligibility. Inspect each job and compare the full requirements with your experience. The score improves when the resume includes accurate skills, role titles and experience details.

Tailoring reorders existing resume lines; it does not invent qualifications or metrics. Review and edit every generated draft before use.

## Important limitations

- Public endpoints vary, can rate-limit or change without notice. A source error is displayed; it does not mean no jobs exist.
- This is a broad starter set of free public sources, not a live integration of every job board worldwide and not a guarantee of finding every vacancy. It does not bypass logins, CAPTCHAs, paywalls or private/unadvertised listings.
- This version prepares drafts and opens official application pages. It does **not** automatically submit applications, create accounts, answer employer screening questions or store credentials. Those steps need your review and explicit authorization, and many sites prohibit automation.
- The app stores resume text and job history locally in `data/jobs.sqlite3`. Keep the folder private and delete it if you no longer want that local data retained.

## Troubleshooting

- If a PDF yields no text, it may be scanned; use an OCR/text-based copy or DOCX/TXT.
- If port 8000 is busy, edit the last line of `start_windows.bat` and use another port.
- If a source is unavailable, retry later; sources are independent.

## Arya-inspired workflow additions

- **CV Studio:** six selectable lightweight DOCX styles (Professional, Modern, Minimal, Classic, Creative, Sidebar), job-specific keyword comparison and downloadable CV. The generated CV reorders source resume lines and never invents experience or metrics.
- **Batch preparation:** select up to 20 saved jobs and prepare a grouped view of CV keyword matches and application email drafts. This is preparation, not bulk submission.
- **Form autofill helper:** optional Chrome extension in `chrome-extension/`. Load it as an unpacked extension in Chrome from `chrome://extensions` (enable Developer mode, then choose Load unpacked and select the `chrome-extension` folder) while the local server is running. Click the extension on a supported application page to fill common name, email and phone fields extracted from the uploaded resume. It does not click Submit and does not handle custom screening questions, CAPTCHA or login.
- **Recruiter contact research:** each job has a recruiter panel with a public web-search shortcut and fields to save verified name, email, role and source URL. No private contact harvesting is performed.
- **Follow-up tracker:** save follow-up due dates and see the follow-up queue. The app generates application email drafts, but sending and email-open tracking are not built in. Sending requires an authorized email account integration; open tracking requires a compliant email tracking provider and recipient privacy controls.

The six CV styles are intentionally simple to keep DOCX generation fast on a 4 GB PC. They are not six premium graphic designs. Always inspect the downloaded document before sending it.

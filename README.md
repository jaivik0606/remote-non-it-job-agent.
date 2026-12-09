# Remote Non-IT Job Agent (Free)

A no-code, static web app for finding remote non-IT roles. It can be hosted for free with GitHub Pages.

## Included
- `index.html` — complete app, no build tools or coding setup required
- Live search from public Jobicy and Remotive feeds when the page is opened or Search is tapped
- Non-IT keyword filtering, job-family filter, remote region filter, optional employment type and salary filter
- Save/remove jobs in the current browser
- Export saved jobs to CSV
- External job-board search shortcuts

## Publish free with GitHub Pages (phone or computer)
1. Sign in to https://github.com/ or create a free account.
2. Tap **+** → **New repository**.
3. Name it `remote-non-it-job-agent`, select **Public**, and create the repository.
4. Open the repository → **Add file** → **Upload files**.
5. Upload `index.html` from this folder. You may also upload this README.
6. Commit the files to the `main` branch.
7. Open **Settings** → **Pages**.
8. Under **Build and deployment**, choose **Deploy from a branch**.
9. Select branch `main`, folder `/(root)`, then **Save**.
10. Wait a few minutes. GitHub will show a public address similar to:
   `https://YOUR-USERNAME.github.io/remote-non-it-job-agent/`
11. Share that URL. Anyone can open it; users can bookmark it or use their browser's Add to Home screen option.

## Important limitations
- GitHub Pages is static hosting. This app fetches listings only while a visitor has the page open; it is not an always-running background agent.
- No app subscription, API key, or server is required for the basic app. Third-party public feeds are external services and can change, impose fair-use limits, or become unavailable. “Free indefinitely” cannot be guaranteed for any third-party service.
- Jobicy and Remotive results may not include every job, may be delayed, and may contain roles that do not accept applicants in India. Check the original listing for country eligibility, work authorisation, time-zone, compensation, and closing date.
- Saved jobs are stored in the browser on the device only. Export your CSV to move your shortlist to another device.
- It does not automatically apply for jobs, email alerts, or search when closed.
- The app preserves links back to the original listing sources. Review their terms if you modify or redistribute the app.

## If live listings do not appear
Some networks or browser settings may block cross-origin API requests. Try a different network/browser or use the external job-board links in the app. No account credentials are requested or stored.

# Wikimedia Video URL Extractor for publicdomainmovies.info

This bundle uses **Python + Playwright** to:

1. open a real browser so you can log in once,
2. save the authenticated session to `auth.json`,
3. visit each page URL in `urls.txt`,
4. extract the Wikimedia Commons video URL used by the player,
5. write results to `wikimedia_videos.csv`.

## Why this approach

Because the target site requires authentication, the simplest robust method is to use a real browser session and reuse saved authentication state.

## Ubuntu setup

### 1) Create a virtual environment (recommended)

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2) Install Python dependencies

```bash
pip install -r requirements.txt
```

### 3) Install the Playwright browser

This bundle only needs Chromium:

```bash
python -m playwright install chromium
```

If your Ubuntu server is missing required system packages for headed browser use, install them with:

```bash
python -m playwright install-deps chromium
```

## Files in this bundle

- `login_once.py` — launches a visible browser and saves `auth.json`
- `extract_videos.py` — reads `urls.txt` and writes `wikimedia_videos.csv`
- `urls.sample.txt` — starter example input list
- `requirements.txt` — Python dependency list

## Prepare your input

Copy your list into `urls.txt`, one URL per line.

Example:

```text
https://publicdomainmovies.info/20000-leagues-sea-1916-film/
https://publicdomainmovies.info/3-bad-men-1926-directed-by-john-ford/
https://publicdomainmovies.info/7th-heaven-1927-nominated-for-the-academy-award-for-best-picture/
https://publicdomainmovies.info/a-bucket-of-blood-1959/
```

## Step 1: log in once and save session

If your server has a desktop session or X forwarding available:

```bash
python login_once.py
```

It will open Chromium. Log in normally, verify you can open one protected page, then return to the terminal and press Enter. The script will save `auth.json`.

### If your server does not have a GUI

The easiest option is to run this bundle on your local Ubuntu desktop or laptop once, create `auth.json`, then copy that file to the server.

## Step 2: extract the video URLs

```bash
python extract_videos.py
```

Output goes to:

- `wikimedia_videos.csv`
- `run.log`

## CSV columns

- `page_url`
- `video_url`
- `status`
- `note`

## Notes

- The extractor tries multiple strategies: `video`, `source`, `iframe`, raw HTML, page scripts, and nested frames.
- It saves progress after each row, so you can stop and resume.
- If a page redirects back to login or shows an access/error page, the row is still written with a failure status.
- The script waits a little between pages to be polite.

## Resume behavior

If `wikimedia_videos.csv` already exists, rerunning `extract_videos.py` will skip page URLs that already appear in the CSV.

## Troubleshooting

### “Browser closed” or missing Linux libraries

Run:

```bash
python -m playwright install-deps chromium
```

### Login works locally but not on the server

Your session may depend on IP, MFA, or browser fingerprinting. In that case, generate `auth.json` on the same machine that will run the crawl.

### No Wikimedia URL found

The player markup may differ for that page. Check the saved HTML dump path printed in `run.log` for failed rows and inspect the page structure.

## Ethics / caution

Make sure your subscription terms allow this kind of automated access, and throttle your requests to avoid stressing the site.

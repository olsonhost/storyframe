import csv
import json
import re
import time
from pathlib import Path
from typing import Optional
from urllib.parse import urljoin

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import Page, sync_playwright

AUTH_FILE = Path("auth.json")
URLS_FILE = Path("urls.txt")
OUT_CSV = Path("wikimedia_videos.csv")
RUN_LOG = Path("run.log")
FAIL_DIR = Path("fail_dumps")

WIKIMEDIA_HINTS = (
    "wikimedia.org",
    "commons.wikimedia.org",
    "upload.wikimedia.org",
)

PAGE_DELAY_SECONDS = 1.25
GOTO_TIMEOUT_MS = 45000


def log(message: str) -> None:
    print(message)
    with RUN_LOG.open("a", encoding="utf-8") as f:
        f.write(message + "\n")


def looks_like_wikimedia(url: str) -> bool:
    u = (url or "").lower()
    return any(h in u for h in WIKIMEDIA_HINTS)


def normalize_candidate(url: str, base_url: str) -> str:
    url = (url or "").strip()
    url = url.rstrip('"\' );,')
    if url.startswith("//"):
        return "https:" + url
    if url.startswith("/"):
        return urljoin(base_url, url)
    return url


def collect_from_selectors(page: Page, base_url: str) -> list[str]:
    candidates: list[str] = []
    selectors = [
        "video source",
        "video",
        "source",
        "iframe",
        "a[href*='wikimedia.org']",
        "a[href*='commons.wikimedia.org']",
        "a[href*='upload.wikimedia.org']",
    ]

    for sel in selectors:
        try:
            locator = page.locator(sel)
            count = min(locator.count(), 50)
            for i in range(count):
                el = locator.nth(i)
                for attr in ("src", "href", "data-src"):
                    val = el.get_attribute(attr)
                    if val:
                        candidates.append(normalize_candidate(val, base_url))
        except Exception:
            pass

    return candidates


def collect_from_html(page: Page, base_url: str) -> list[str]:
    candidates: list[str] = []
    try:
        html = page.content()
        patterns = [
            r'https?://[^\s"\'<>]+',
            r'//[^\s"\'<>]+',
        ]
        for pattern in patterns:
            candidates.extend(re.findall(pattern, html, flags=re.I))

        # Some players expose JSON-ish config.
        for match in re.findall(r'"(https?:\\/\\/[^\"]+)"', html, flags=re.I):
            candidates.append(match.replace('\\/', '/'))
    except Exception:
        pass

    return [normalize_candidate(c, base_url) for c in candidates]


def collect_from_frames(page: Page) -> list[str]:
    candidates: list[str] = []
    for frame in page.frames:
        try:
            base_url = frame.url
            html = frame.content()
            candidates.extend(re.findall(r'https?://[^\s"\'<>]+', html, flags=re.I))
            try:
                locator = frame.locator("video source, video, source, iframe")
                count = min(locator.count(), 25)
                for i in range(count):
                    el = locator.nth(i)
                    for attr in ("src", "href", "data-src"):
                        val = el.get_attribute(attr)
                        if val:
                            candidates.append(normalize_candidate(val, base_url))
            except Exception:
                pass
        except Exception:
            pass
    return candidates


def first_wikimedia_candidate(candidates: list[str]) -> Optional[str]:
    seen = set()
    for c in candidates:
        if not c or c in seen:
            continue
        seen.add(c)
        if looks_like_wikimedia(c):
            return c
    return None


def page_looks_like_login_or_error(page: Page) -> tuple[bool, str]:
    try:
        url = page.url.lower()
        title = page.title().lower()
        html = page.content().lower()[:15000]
    except Exception:
        return False, ""

    if "login" in url or "signin" in url or "log in" in title:
        return True, "redirected_to_login"

    markers = {
        "401": "http_401_or_401_text",
        "402": "http_402_or_402_text",
        "404": "http_404_or_404_text",
        "unauthorized": "unauthorized_text",
        "payment required": "payment_required_text",
        "not found": "not_found_text",
    }
    for needle, note in markers.items():
        if needle in title or needle in html:
            return True, note

    return False, ""


def dump_failure(page: Page, slug: str) -> None:
    FAIL_DIR.mkdir(exist_ok=True)
    try:
        (FAIL_DIR / f"{slug}.html").write_text(page.content(), encoding="utf-8")
    except Exception:
        pass
    try:
        page.screenshot(path=str(FAIL_DIR / f"{slug}.png"), full_page=True)
    except Exception:
        pass


def slugify(text: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text)
    return text.strip("-").lower()[:80] or "page"


def read_input_urls() -> list[str]:
    if not URLS_FILE.exists():
        raise FileNotFoundError(
            f"Missing {URLS_FILE}. Copy urls.sample.txt to urls.txt and add your full list."
        )
    return [
        line.strip()
        for line in URLS_FILE.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def load_completed_urls() -> set[str]:
    done: set[str] = set()
    if not OUT_CSV.exists():
        return done
    with OUT_CSV.open("r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row.get("page_url"):
                done.add(row["page_url"])
    return done


def append_row(row: dict[str, str]) -> None:
    exists = OUT_CSV.exists()
    with OUT_CSV.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["page_url", "video_url", "status", "note"],
        )
        if not exists:
            writer.writeheader()
        writer.writerow(row)


def main() -> None:
    if not AUTH_FILE.exists():
        raise FileNotFoundError(
            "Missing auth.json. Run login_once.py first, or copy in a saved session file."
        )

    urls = read_input_urls()
    completed = load_completed_urls()
    pending = [u for u in urls if u not in completed]

    log(f"Loaded {len(urls)} URL(s); {len(completed)} already completed; {len(pending)} pending.")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(storage_state=str(AUTH_FILE))
        page = context.new_page()

        for idx, page_url in enumerate(pending, start=1):
            slug = slugify(page_url)
            video_url = ""
            status = "ok"
            note = ""

            log(f"[{idx}/{len(pending)}] Visiting: {page_url}")
            try:
                response = page.goto(page_url, wait_until="networkidle", timeout=GOTO_TIMEOUT_MS)
                http_status = response.status if response else None

                looks_bad, bad_note = page_looks_like_login_or_error(page)
                if looks_bad:
                    status = "auth_or_error_page"
                    note = bad_note
                    dump_failure(page, slug)
                else:
                    candidates: list[str] = []
                    candidates.extend(collect_from_selectors(page, page_url))
                    candidates.extend(collect_from_html(page, page_url))
                    candidates.extend(collect_from_frames(page))

                    # Small chance the player script attaches late.
                    if not first_wikimedia_candidate(candidates):
                        page.wait_for_timeout(2500)
                        candidates.extend(collect_from_selectors(page, page_url))
                        candidates.extend(collect_from_html(page, page_url))
                        candidates.extend(collect_from_frames(page))

                    found = first_wikimedia_candidate(candidates)
                    if found:
                        video_url = found
                        note = f"http_status={http_status}"
                    else:
                        status = "not_found"
                        note = f"No Wikimedia candidate found; http_status={http_status}"
                        dump_failure(page, slug)

            except PlaywrightTimeoutError:
                status = "timeout"
                note = "Page load timed out"
                dump_failure(page, slug)
            except Exception as e:
                status = "error"
                note = str(e)[:500]
                dump_failure(page, slug)

            append_row(
                {
                    "page_url": page_url,
                    "video_url": video_url,
                    "status": status,
                    "note": note,
                }
            )
            log(f"    -> {status} | {video_url or note}")
            time.sleep(PAGE_DELAY_SECONDS)

        context.close()
        browser.close()

    log("Done.")


if __name__ == "__main__":
    main()

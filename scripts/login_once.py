from pathlib import Path
from playwright.sync_api import sync_playwright

BASE_URL = "https://publicdomainmovies.info/"
AUTH_FILE = Path("auth.json")


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()
        page.goto(BASE_URL, wait_until="domcontentloaded")

        print("\nA Chromium window has opened.")
        print("1. Log in normally.")
        print("2. Open at least one protected movie page to confirm you are truly authenticated.")
        print("3. Return here and press Enter to save session state.\n")
        input("Press Enter after you are fully logged in... ")

        context.storage_state(path=str(AUTH_FILE))
        print(f"\nSaved authenticated session to: {AUTH_FILE.resolve()}")
        browser.close()


if __name__ == "__main__":
    main()

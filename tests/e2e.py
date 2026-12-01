# End-to-end test of the score service: a real browser opens the page and checks the score
# Run it while the service is up: python tests/e2e.py [url]   (default: http://localhost:8777)
import sys

from playwright.sync_api import sync_playwright, Error as PlaywrightError

# Where the service is when started with docker compose (host port 8777)
DEFAULT_URL = "http://localhost:8777"

# How long to wait for the page and the score element before failing; Playwright counts in milliseconds
WAIT_TIMEOUT_MS = 10_000

# The browser test's acceptance range (task 13's test file holds 100); not a limit on real scores
LOWEST_SCORE = 1
HIGHEST_SCORE = 1000


# Open the page in a real browser and return the score element's text; None means the browser part failed
def _read_score_text(url):
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page()
            page.goto(url, timeout=WAIT_TIMEOUT_MS)
            # Wait for the element itself, not a fixed sleep: passes as soon as it appears, fails after the limit
            score_element = page.wait_for_selector("#score", timeout=WAIT_TIMEOUT_MS)
            return score_element.text_content()
        # Any Playwright failure (server down, timeout, no #score element): report why instead of crashing
        except PlaywrightError as error:
            print(f"FAIL: the browser could not read the score: {error}")
            return None
        # Close the browser on every path, so no Chromium process is left running
        finally:
            browser.close()


# The brief's test: True only if the page shows one whole number from 1 to 1000
def test_scores_service(app_url):
    score_text = _read_score_text(app_url)
    # None: the browser part failed and already printed why
    if score_text is None:
        return False
    score_text = score_text.strip()
    # Same rule as read_score: ASCII digits only, so "-4", "3.5", "٣٤" or a red error message all fail
    if not (score_text.isascii() and score_text.isdigit()):
        print(f"FAIL: the score is not a whole number: {score_text!r}")
        return False
    score = int(score_text)
    if not (LOWEST_SCORE <= score <= HIGHEST_SCORE):
        print(f"FAIL: the score {score} is outside {LOWEST_SCORE}-{HIGHEST_SCORE}")
        return False
    print(f"PASS: the score is {score}")
    return True


# Run the test and end with the exit code the brief and CI read: 0 = passed, -1 = failed
def main_function():
    # The URL from the command line if one was given, otherwise the docker compose address
    app_url = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_URL
    print(f"Testing the score service at {app_url}")
    try:
        passed = test_scores_service(app_url)
    # Anything unplanned (e.g. Chromium not installed) counts as a failed test, never a crash with another code
    except Exception as error:
        print(f"FAIL: the test itself crashed: {error}")
        passed = False
    if passed:
        sys.exit(0)
    sys.exit(-1)


# Run only when started directly, not when imported (e.g. by the checks above)
if __name__ == "__main__":
    main_function()

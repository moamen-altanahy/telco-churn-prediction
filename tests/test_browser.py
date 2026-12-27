"""The browser suite: the pages a reader opens, driven in a real Chromium.

The other suites talk HTTP. This one loads the landing page, the status page and the guided demo,
runs a demo probe by clicking it the way a reader would, and checks the record the app publishes.
It needs a running server (BASE_URL, default http://127.0.0.1:8000) and is marked `browser` so the
plain coverage run does not try to start one.
"""
import json
import os

import pytest

BASE = os.environ.get("BASE_URL", "http://127.0.0.1:8000").rstrip("/")

pytestmark = pytest.mark.browser

sync_api = pytest.importorskip(
    "playwright.sync_api", reason="the browser suite needs the playwright package"
)


@pytest.fixture(scope="module")
def page():
    with sync_api.sync_playwright() as p:
        browser = p.chromium.launch()
        context = browser.new_context(base_url=BASE)
        pg = context.new_page()
        errors = []
        pg.on("pageerror", lambda e: errors.append(f"pageerror: {e}"))
        pg.failures = errors
        yield pg
        browser.close()


def test_the_landing_page_renders(page):
    response = page.goto("/", wait_until="domcontentloaded")
    assert response is not None and response.status == 200
    page.wait_for_selector("h1", state="visible", timeout=20000)
    assert page.locator("h1").first.inner_text().strip()


def test_the_status_page_shows_the_record(page):
    response = page.goto("/status", wait_until="domcontentloaded")
    assert response is not None and response.status == 200
    page.wait_for_selector("h1", state="visible", timeout=20000)
    assert "Status" in page.locator("h1").first.inner_text()


def test_the_demo_page_script_parses(page):
    """The demo's inline script broke once and every probe silently did nothing; this is the guard."""
    page.goto("/demo", wait_until="domcontentloaded")
    page.wait_for_selector("button[data-probe]", state="visible", timeout=20000)
    assert page.evaluate("typeof RUNNERS") == "object", "the demo script did not define its runners"
    assert page.evaluate("RUNNERS.length") >= 1


def test_a_demo_probe_runs_when_clicked(page):
    page.goto("/demo", wait_until="domcontentloaded")
    button = page.locator("button[data-probe]").first
    button.wait_for(state="visible", timeout=20000)
    name = button.get_attribute("data-probe")
    page.click("button[data-probe]")
    page.wait_for_function(
        "n => document.getElementById('out-' + n).textContent.trim() !== 'not run yet'",
        arg=name,
        timeout=30000,
    )


def test_health_and_the_status_record_answer(page):
    assert page.request.get("/api/health").status == 200
    response = page.request.get("/status.json")
    assert response.status == 200
    record = json.loads(response.body())
    # the record may carry its numbers at the top level or under "ci", depending on the build
    tests = record.get("tests") or record.get("ci", {}).get("tests")
    assert tests and tests.get("total"), "the status record carries no test numbers"


def test_the_pages_leave_no_script_errors(page):
    for path in ("/", "/status", "/demo"):
        page.goto(path, wait_until="domcontentloaded")
        page.wait_for_selector("h1", state="visible", timeout=20000)
    assert page.failures == [], "\n".join(page.failures)

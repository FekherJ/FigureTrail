"""Explicit Edge rendering check; requires temporary Playwright tooling, no model credentials."""

from importlib.metadata import version
import json
from pathlib import Path
import socket
import sys
from threading import Thread
from time import monotonic, sleep
from unittest.mock import Mock

import uvicorn
from playwright.sync_api import expect, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.main import create_app  # noqa: E402
from test_robustness import FIXTURE, RobustnessTests  # noqa: E402


def main():
    """Serve a temporary real index/journal and display its scripted saved result."""
    helper = RobustnessTests()
    helper.setUp()
    try:
        retriever, audit = helper.environment("hostile_html")
        question = json.loads(FIXTURE.read_bytes())["html_question"]
        result = helper.fixed(retriever, question=question)
        assert result["status"] == "success", result
        factory = Mock(side_effect=AssertionError("Saved lookup must not initialize the SDK."))
        server = uvicorn.Server(
            uvicorn.Config(create_app(helper.root, provider_factory=factory), log_level="error")
        )
        requests, errors, dialogs, csp_errors = [], [], [], []
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            base = f"http://127.0.0.1:{listener.getsockname()[1]}"
            thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
            thread.start()
            try:
                deadline = monotonic() + 5
                while not server.started and thread.is_alive() and monotonic() < deadline:
                    sleep(0.02)
                assert server.started, "Local verification server did not start."
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(channel="msedge", headless=True)
                    try:
                        page = browser.new_page()
                        page.on(
                            "request", lambda r: requests.append({"method": r.method, "url": r.url})
                        )
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        page.on("dialog", lambda d: (dialogs.append(d.message), d.dismiss()))
                        page.on(
                            "console",
                            lambda m: (
                                csp_errors.append(m.text)
                                if "Content Security Policy" in m.text
                                or "Refused to execute" in m.text
                                else None
                            ),
                        )
                        page.goto(f"{base}/?run={result['run_id']}")
                        expect(page.locator(".answer-value")).to_have_text("24.69 %")
                        content = page.locator("#result-view").text_content()
                        assert all(tag in content for tag in ("<img", "<script>", "<svg"))
                        assert (
                            page.locator(
                                "#result-view img, #result-view script, #result-view svg"
                            ).count()
                            == 0
                        )
                        assert page.evaluate("document.body.dataset.injected === undefined")
                        assert not errors and not dialogs and not csp_errors
                        assert requests and all(
                            r["method"] == "GET"
                            and r["url"].startswith(base + "/")
                            and "/xss-probe" not in r["url"]
                            for r in requests
                        )
                        browser_version = browser.version
                    finally:
                        browser.close()
            finally:
                server.should_exit = True
                thread.join(5)
            assert not thread.is_alive(), "Verification server did not stop."
        factory.assert_not_called()
        print(
            json.dumps(
                {
                    "scenario": "R10",
                    "status": "passed",
                    "playwright": version("playwright"),
                    "edge": browser_version,
                    "variant": audit,
                    "checks": [
                        "literal source, row-label and question HTML",
                        "no injected DOM nodes",
                        "no script effect",
                        "GET-only same-origin requests",
                        "no image probe",
                        "no page errors, dialogs or CSP violations",
                        "no SDK initialization on lookup",
                    ],
                    "request_count": len(requests),
                    "live_model_calls": 0,
                    "model_responses": "scripted",
                    "server_stopped": True,
                },
                indent=2,
            )
        )
    finally:
        helper.doCleanups()


if __name__ == "__main__":
    main()

"""Exercise the actual dashboard number input in Chromium when available."""

import importlib.util
import os
from pathlib import Path
import unittest


@unittest.skipUnless(importlib.util.find_spec("playwright"), "requires Playwright and its Chromium")
class DashboardInputTests(unittest.TestCase):
    def test_return_arrow_supersedes_the_unconfirmed_value(self):
        from playwright.sync_api import sync_playwright

        strategy = (Path(__file__).resolve().parents[1] / "custom_components"
                    / "remeha_esplink" / "dashboard_assets" / "strategy.js").read_text()
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
            page = browser.new_page()
            page.route("http://dashboard.test/strategy.js", lambda route: route.fulfill(
                content_type="application/javascript", body=strategy))
            page.route("http://dashboard.test/", lambda route: route.fulfill(
                content_type="text/html", body="<body></body>"))
            page.goto("http://dashboard.test/")
            row_type = page.evaluate("""async () => {
                const { bindEntities } = await import('/strategy.js');
                const config = bindEntities({ entity: '@P28', name: 'P28' }, { P28: 'number.p28' });
                const row = document.createElement(config.type.slice(7));
                document.body.append(row);
                window.calls = [];
                row.setConfig(config);
                row.hass = {
                    states: { 'number.p28': { state: '30', attributes: { min: 20, max: 100, step: 10 } } },
                    callService(domain, service, data) {
                        calls.push([domain, service, data.value]);
                        return new Promise(() => {});
                    }
                };
                return config.type;
            }""")
            self.assertEqual(row_type, "custom:remeha-parameter-number")
            field = page.get_by_role("spinbutton", name="P28")
            field.press("ArrowUp")
            self.assertEqual(field.input_value(), "40")
            # A normal status poll can arrive before the boiler has confirmed a write.
            page.evaluate("document.querySelector('remeha-parameter-number').sync()")
            self.assertEqual(field.input_value(), "40")
            field.press("ArrowDown")
            self.assertEqual(field.input_value(), "30")
            self.assertEqual(page.evaluate("calls"), [
                ["number", "set_value", 40], ["number", "set_value", 30],
            ])
            browser.close()

"""Exercise the installed package in Chromium during release builds."""
import re
from threading import Event
from time import sleep

from playwright.sync_api import sync_playwright, expect
from unique_interface import Interface, TabbedInterface, Dropdown, Dataframe, serve


def check_chat(browser):
    finish = Event()

    def answer(message, history):
        if message == "show an error":
            raise ValueError("Test reply failed")
        if message == "slow reply":
            yield "First chunk. "
            sleep(1.05)
            if not finish.wait(15):
                raise TimeoutError("Browser did not release the test reply")
        yield f"Answered: {message}"

    app = serve(answer, block=False, open_browser=False)
    try:
        page = browser.new_page()
        page.goto(app.local_url)
        composer = page.get_by_role("textbox", name="Message")
        status = page.get_by_role("status")
        log = page.get_by_role("log")
        composer.fill("slow reply")
        composer.press("Enter")
        expect(log).to_contain_text("First chunk.")
        expect(composer).to_have_value("")
        composer.fill("new draft")
        finish.set()
        timing = re.compile(r"Response time: \d+(?:\.\d+)? (ms|s)$")
        expect(status).to_have_text(re.compile(r"Response time: \d+\.\d{2} s$"))
        expect(composer).to_have_value("new draft")

        page.get_by_role("button", name="Retry").click()
        expect(status).to_have_text(timing)
        expect(composer).to_have_value("new draft")

        composer.fill("  show an error  ")
        page.get_by_role("button", name="Send").click()
        expect(status).to_contain_text("The reply callback failed.")
        expect(composer).to_have_value("  show an error  ")
        expect(log).not_to_contain_text("show an error")

        composer.fill("first line")
        composer.press("Shift+Enter")
        composer.press("End")
        composer.press("x")
        expect(composer).to_have_value("first line\nx")
        page.get_by_role("button", name="Send").click()
        expect(log).to_contain_text("Answered: first line")
        expect(status).to_have_text(timing)
        expect(composer).to_have_value("")
        page.close()
    finally:
        finish.set()
        app.close()


def main():
    table = Interface(lambda rows: rows, Dataframe(["City"]), Dataframe(["Result"]),
                      examples=[[[["Salem"]]]])
    choice = Interface(str.upper, Dropdown(["small", "large"]), "text")
    app = TabbedInterface([table, choice], ["Table", "Choice"]).launch(block=False, open_browser=False)
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.goto(app.local_url)
            page.get_by_role("button", name="Example:").click()
            cell = page.get_by_role("textbox", name="City")
            expect(cell).to_have_value("Salem")
            cell.fill("Bengaluru")
            page.get_by_role("button", name="Run", exact=True).click()
            result_table = page.get_by_role("table").filter(
                has=page.get_by_role("columnheader", name="Result", exact=True)
            )
            expect(result_table.get_by_role("cell", name="Bengaluru")).to_be_visible()
            page.get_by_role("button", name="Choice", exact=True).click()
            page.get_by_role("combobox").select_option("large")
            page.get_by_role("button", name="Run", exact=True).click()
            expect(page.locator("article:visible pre").filter(has_text="LARGE")).to_be_visible()
            page.get_by_role("link", name="Use via API").click()
            page.get_by_role("combobox").select_option("tab1_predict")
            page.get_by_role("textbox").fill('["small"]')
            page.get_by_role("button", name="Send request").click()
            expect(page.get_by_role("status")).to_contain_text("SMALL")
            check_chat(browser)
            browser.close()
    finally:
        app.close()


if __name__ == "__main__":
    main()

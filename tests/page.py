"""Opens the sidebar page in a real browser."""
import base64
import json
import os
import sys
import time

from playwright.sync_api import sync_playwright

URL = "http://127.0.0.1:8123"
tokens = json.loads(sys.argv[1])
tokens.update(hassUrl=URL, clientId=URL + "/", expires=int(time.time() * 1000) + 1_500_000)
with sync_playwright() as play:
    browser = play.chromium.launch(channel="chrome", args=["--no-sandbox"])
    context = browser.new_context(viewport={"width": 1280, "height": 1000})
    context.add_init_script(f"localStorage.setItem('hassTokens', {json.dumps(json.dumps(tokens))})")
    page = context.new_page()
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(URL + "/monitor-ic-home")
    cards = page.locator("monitor-ic-home-page article")
    try:
        cards.nth(1).wait_for(timeout=60000)
    except Exception:
        print("not shown:", page.url, errors, page.evaluate("document.body.innerText")[:500])
        raise SystemExit(1)
    text = cards.all_inner_texts()
    print([t.replace("\n", " | ")[:260] for t in text])
    print("sidebar", page.locator("a[href='/monitor-ic-home'], [data-panel='monitor-ic-home']").count())
    u1 = cards.filter(has_text="Toolhead 1")
    p1s = cards.filter(has_text="Slot 1.1")
    for card in (u1, p1s):
        card.locator(".play").click()
    time.sleep(6)
    print("camera", [card.locator(".hint").inner_text() for card in (u1, p1s)])

    def picture(name):
        if os.environ.get("SHOT") == "true":
            data = page.screenshot(type="jpeg", quality=45)
            print(f"SHOT {name}", base64.b64encode(data).decode())

    picture("page")
    for card in (u1, p1s):
        card.locator(".play").click()
    u1.locator(".link").click()
    page.locator(".heads button").nth(1).click()
    page.locator(".list button", has_text="SnapSpeed").click()
    page.locator(".colors button").nth(3).click()
    page.locator(".send").click()
    page.locator(".df p.bad").wait_for(timeout=20000)
    print("while printing:", page.locator(".df p").inner_text())
    picture("dialog")
    page.locator(".dh button").click()
    page.locator("header .add").click()
    page.get_by_text("OK", exact=True).click()
    page.get_by_text("Which printer?").wait_for(timeout=30000)
    print("add printer: the choice is shown")
    picture("add")
    print("page errors", errors)
    assert "Creality" in text[0] + text[1] and "42%" in text[0] + text[1] and not errors
    browser.close()

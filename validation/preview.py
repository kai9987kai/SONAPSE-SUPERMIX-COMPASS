from pathlib import Path
from playwright.sync_api import sync_playwright
base = Path(__file__).resolve().parents[1]
output = base / "work" / "preview"
output.mkdir(parents=True, exist_ok=True)
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    page=browser.new_page(viewport={"width":1240,"height":930})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((base/'REPORT.html').as_uri(), wait_until='load')
    assert page.locator("img").count()==5
    assert page.locator("img").evaluate_all("imgs=>imgs.every(i=>i.complete && i.naturalWidth==1320)")
    page.screenshot(path=output / 'summary.png')
    for key in ['heart_disease','online_shoppers','wine_quality','adult']:
        page.locator(f"label[for={key}]").click()
        assert page.locator('article:visible').count()==1
        assert page.locator(f"#{key}-chart").is_visible()
        page.locator(f"#{key}-chart img").screenshot(path=output / f"{key}.png")
    page.set_viewport_size({'width':390,'height':802})
    assert page.evaluate("document.documentElement.scrollWidth===innerWidth")
    page.emulate_media(media='print')
    assert page.locator('article:visible').count()==4
    assert not errors, errors
    print("5 charts loaded, tabs switched, mobile viewport and print visibility OK")
    browser.close()

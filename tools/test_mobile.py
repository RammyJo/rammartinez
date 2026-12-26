"""Browser smoke test: python tools/test_mobile.py URL [BASELINE_URL].

Requires Playwright for Python and Chromium (CHROMIUM env can override the path).
The Facebook link is intercepted; this test never submits a message.
"""
import json
import os
import re
from statistics import median
import sys
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright, expect

BASE = sys.argv[1].rstrip("/") + "/"
FB = "https://www.facebook.com/rammyjo/"
INIT = """window.audit={lcp:null,cls:0,ready:null};
new PerformanceObserver(list => {
  for (const entry of list.getEntries()) window.audit.lcp=entry.startTime;
}).observe({type:'largest-contentful-paint',buffered:true});
new PerformanceObserver(list => {
  for (const entry of list.getEntries()) if (!entry.hadRecentInput) window.audit.cls+=entry.value;
}).observe({type:'layout-shift',buffered:true});
function heroReady() {
  const title=document.querySelector('.hero-title');
  const btn=document.querySelector('.hero-actions .btn-primary');
  const loader=document.querySelector('#loader');
  function solid(el) {
    for (let node=el;node;node=node.parentElement) {
      const css=getComputedStyle(node);
      if (css.visibility!=='visible'||css.display==='none'||parseFloat(css.opacity)<0.90) return false;
    }
    return el.getBoundingClientRect().width>0;
  }
  if(title && btn && solid(title) && solid(title.querySelector('.line>span') || title) && solid(btn)
      && (!loader || getComputedStyle(loader).visibility!=='visible'||parseFloat(getComputedStyle(loader).opacity)<0.10)){
    audit.ready=performance.now();return;
  }
  if(performance.now()<12000) requestAnimationFrame(heroReady);
}
document.addEventListener('DOMContentLoaded',()=>requestAnimationFrame(heroReady),{once:true});"""

def measure(browser, device, url):
    results=[]
    for _ in range(3):
        context=browser.new_context(**device)
        context.add_init_script(INIT)
        page=context.new_page()
        session=context.new_cdp_session(page)
        session.send("Network.enable")
        session.send("Network.setCacheDisabled", {"cacheDisabled":True})
        session.send("Network.emulateNetworkConditions", {
            "offline":False, "latency":90, "downloadThroughput":200_000, "uploadThroughput":90_000})
        session.send("Emulation.setCPUThrottlingRate", {"rate":4})
        page.goto(url,wait_until="load")
        page.wait_for_timeout(2600)
        results.append(page.evaluate("""() => ({
          fcp: performance.getEntriesByName('first-contentful-paint')[0]?.startTime,
          lcp:audit.lcp, cls:audit.cls, hero_ready_ms:audit.ready,
          bytes:[...performance.getEntriesByType('navigation'),...performance.getEntriesByType('resource')]
            .reduce((acc, resource) => acc+resource.transferSize,0)
        })"""))
        context.close()
    return {name:round(median(row[name] for row in results if row[name] is not None),3)
            for name in results[0]}

def luminance(hex_color):
    values=[int(hex_color[i:i+2],16)/255 for i in (1,3,5)]
    channels=[v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in values]
    return sum(a*b for a,b in zip(channels,(0.2126,0.7152,0.0722)))

def contrast(a,b):
    dark,bright=sorted((luminance(a),luminance(b)))
    return (bright+0.05)/(dark+0.05)

def no_overflow(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), page.url

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv("CHROMIUM"),headless=True)
    phone=pw.devices["Pixel 7"]
    context=browser.new_context(**phone,reduced_motion="reduce")
    context.route(FB, lambda route: route.fulfill(status=200,body="Test interception only"))
    page=context.new_page()
    errors=[]
    page.on("pageerror",lambda exc:errors.append(str(exc)))
    page.goto(BASE,wait_until="load")
    expect(page.locator('.hero-lede')).to_be_visible()
    expect(page.locator('.hero-actions')).to_be_visible()
    no_overflow(page)
    assert page.evaluate("""() => document.querySelector('.hero-actions').getBoundingClientRect().bottom <
        document.querySelector('.hero-art').getBoundingClientRect().top""")
    page.keyboard.press("Tab")
    expect(page.locator('.skip-link')).to_be_focused()
    assert page.locator('.skip-link').bounding_box()['width'] > 20
    page.keyboard.press("Enter")
    expect(page.locator('#page-content')).to_be_focused()
    menu=page.locator("#menu-toggle")
    menu.tap()
    expect(menu).to_have_attribute("aria-expanded","true")
    page.keyboard.press("Tab")
    expect(page.locator('.mobile-nav a').first).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(menu).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(page.locator('.mobile-nav a').last).to_be_focused()
    page.keyboard.press("Escape")
    expect(menu).to_be_focused()
    expect(menu).to_have_attribute("aria-expanded","false")
    menu.tap()
    page.locator('.mobile-nav').get_by_role("link",name="Work").tap()
    expect(page.locator('#work-title')).to_be_visible()
    no_overflow(page)
    for key in ("chess","serve","luminous"):
        page.goto(urljoin(BASE,f"work/#case-{key}"),wait_until="load")
        card=page.locator(f"#case-{key}")
        card.scroll_into_view_if_needed()
        assert card.locator("img").evaluate("(img) => img.decode().then(() => img.naturalWidth)") > 0
    page.get_by_role("button",name="Operations",exact=True).tap()
    expect(page.locator("a.work-card").filter(has_text="Champions Serve")).to_be_visible()
    expect(page.locator("a.work-card").filter(has_text="Denta Cure")).to_be_hidden()
    menu.tap()
    page.locator('.mobile-nav').get_by_role("link",name="Let's talk").tap()
    page.wait_for_url(urljoin(BASE,"contact/"))
    expect(page.locator("#contact-title")).to_be_visible()
    no_overflow(page)
    fb=page.get_by_role("link",name="Contact me on Facebook")
    expect(fb).to_have_attribute("href",FB)
    with context.expect_page() as opened:
        fb.tap()
    opened.value.wait_for_url(FB)
    opened.value.close()
    for dark in (False,True):
        if dark: page.locator("#theme-toggle").tap()
        metrics=page.evaluate("""() => ({
            theme:document.documentElement.dataset.theme,
            colors:Object.fromEntries(['bg','bg-elev','ink','ink-soft','muted','accent','action-grad'].map(
                name=>[name,getComputedStyle(document.documentElement).getPropertyValue('--'+name).trim()])),
            anim:getComputedStyle(document.querySelector('.hero-lede')).animationDuration
          })""")
        assert metrics["theme"] == ("dark" if dark else "light"),metrics
        assert all(float(x.strip().removesuffix('s')) <= 0.001 for x in metrics["anim"].split(",")),metrics
        colors=metrics["colors"]
        for fg in ("ink","ink-soft","muted","accent"):
            for bg in ("bg","bg-elev"):
                assert contrast(colors[fg],colors[bg]) >= 4.5, (metrics["theme"],fg,bg)
        for stop in re.findall(r"#[0-9a-fA-F]{6}",colors["action-grad"]):
            assert contrast("#FFFFFF",stop) >= 4.5, stop
        page.locator('#theme-toggle').focus()
        page.keyboard.press("Tab")
        no_overflow(page)
    for path,entry in (("about/","get-to-know-me"),("ministry/","ministry"),("skills/","skills"),
                       ("#/get-to-know-me","get-to-know-me"),("#/contact","contact"),("#/work","work"),
                       ("#/ministry","ministry"),("#/skills","skills"),("#/home","home")):
        page.goto(urljoin(BASE,path),wait_until="load")
        expect(page.locator(f'section[data-page="{entry}"]')).to_be_visible()
        no_overflow(page)
    page.set_viewport_size({"width":360,"height":460})
    page.goto(BASE,wait_until="load")
    page.locator("#menu-toggle").tap()
    menu_contact=page.locator('.mobile-nav').get_by_role("link",name="Let's talk")
    menu_contact.tap()
    page.wait_for_url(urljoin(BASE,"contact/"))
    expect(page.get_by_role("link",name="Contact me on Facebook")).to_be_visible()
    no_overflow(page)
    assert not errors,errors
    context.close()
    if len(sys.argv)>2:
        print(json.dumps({"baseline":measure(browser,phone,sys.argv[2]),
                          "updated":measure(browser,phone,BASE)},indent=2))
    print("Android Chrome emulation: navigation, keyboard focus, filters, screenshots, contact handoff, both themes and legacy links passed.")

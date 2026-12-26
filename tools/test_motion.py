"""Test all six kinetic chapters: python tools/test_motion.py URL.

Requires Python Playwright and Chromium. CHROMIUM can override the executable.
No external requests, form submissions or account actions are initiated by this test.
"""
import os
import sys
from playwright.sync_api import sync_playwright, expect

base=sys.argv[1].rstrip('/')+'/'
routes=['','about/','work/','ministry/','skills/','contact/']
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.getenv('CHROMIUM'),headless=True)
    for device,settings in [('desktop',{'viewport':{'width':1440,'height':900},'device_scale_factor':1}),('phone',p.devices['Pixel 7'])]:
        context=browser.new_context(**settings,reduced_motion='no-preference')
        page=context.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        for route in routes:
            page.goto(base+route,wait_until='load')
            page.evaluate('document.fonts.ready')
            page.wait_for_timeout(400)
            seq=page.locator('section[data-page].is-active [data-sequence]')
            expect(seq).to_have_count(1)
            stage=seq.locator('.sequence-stage')
            meta=seq.evaluate("""e=>{let stage=e.querySelector('.sequence-stage');return {
                top:e.getBoundingClientRect().top+scrollY,travel:e.offsetHeight-stage.offsetHeight,
                sticky:parseFloat(getComputedStyle(stage).top)}}""")
            for expected in (0,.5,1,.18):
                page.evaluate('y=>window.scrollTo({top:y,behavior:"instant"})',meta['top']-meta['sticky']+meta['travel']*expected)
                page.wait_for_timeout(160)
                progress=float(seq.evaluate('e=>e.style.getPropertyValue("--seq-progress")'))
                assert abs(progress-expected)<.04,(device,route,expected,progress)
                assert abs(stage.evaluate('e=>e.getBoundingClientRect().top')-meta['sticky'])<=3,(device,route,expected)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),(device,route)
            skip=seq.get_by_role('link',name='Skip animation')
            target=skip.get_attribute('href')
            skip.click()
            page.wait_for_function('(href)=> Math.abs(document.querySelector(href).getBoundingClientRect().top)<130',arg=target,timeout=5000)
            print(device,route or 'home','forward/reverse and skip passed',flush=True)
        assert not errors,errors
        context.close()
    browser.close()

"""Real Activity markup/CSS; deliberately short clipping panel. No server writes."""
import os
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
source = (ROOT / 'public/user/atividades.php').read_text()
menu = re.search(r'<details class="activity-v3-actions-menu.*?</details>.*?</details>', source).group()
menu = re.sub(r'<\?php.*?\?>', 'Action', menu)
html = '<!doctype html><html><body><div class="activity-detail-preview-host"><section class="activity-detail-panel" style="height:100px!important;margin:80px 20px!important;width:300px!important;min-width:0!important;max-width:calc(100vw - 40px)!important"><header>' + menu + '</header></section></div><button id="outside">Outside</button></body></html>'
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, executable_path=os.getenv('BROWSER_EXECUTABLE', '/usr/bin/brave'), args=['--no-sandbox'])
    for fallback in [False, True]:
        for width, height in [(1920,1080),(1366,768),(920,1080),(390,844)]:
            for theme in ['light', 'dark']:
                page = browser.new_page(viewport={'width':width,'height':height})
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.set_content(html)
                page.evaluate('(theme)=>document.documentElement.dataset.theme=theme', theme)
                for css in ['style.css','atividades.css','activity-detail-v3.css','ui-refresh.css']:
                    page.add_style_tag(path=str(ROOT / 'public/assets/css' / css))
                page.evaluate("""() => {
                    document.querySelectorAll('[data-detail-export] a').forEach(a => {a.href='#export'; a.hidden=false; a.addEventListener('click', e=>{e.preventDefault(); window.exportClicked=a.textContent})})
                }""")
                if fallback:
                    page.evaluate('HTMLElement.prototype.showPopover = undefined')
                if not os.getenv('BASELINE_BEFORE'):
                    page.add_script_tag(path=str(ROOT / 'public/assets/js/ui-action-menu.js'))
                trigger = page.locator('[data-detail-actions-menu] > summary')
                trigger.click()
                page.locator('[data-detail-export] > summary').click()
                panel = page.locator('[role=menu]')
                page.wait_for_timeout(60)
                box = panel.bounding_box()
                assert box and box['x'] >= 0 and box['y'] >= 0 and box['x']+box['width'] <= width and box['y']+box['height'] <= height, box
                # Hit testing proves it is painted and clickable outside the clipping panel.
                for fmt in ['json','tcx','gpx']:
                    link = page.locator('[data-detail-export-'+fmt+']')
                    assert link.evaluate('(el)=>{const r=el.getBoundingClientRect(); return el.contains(document.elementFromPoint(r.x+r.width/2,r.y+r.height/2))}'), (width, fmt, 'clipped')
                    link.click()
                    assert page.evaluate('window.exportClicked') == fmt.upper()
                    if not os.getenv('BASELINE_BEFORE'):
                        trigger.click()
                        page.locator('[data-detail-export] > summary').click()
                page.screenshot(path=f'/tmp/stridebr-menu-{width}-{theme}-{fallback}.png')
                page.keyboard.press('Escape')
                assert trigger.evaluate('(el)=>document.activeElement===el')
                assert not page.locator('[data-detail-actions-menu]').evaluate('(el)=>el.open')
                trigger.click()
                page.keyboard.press('ArrowDown')
                assert page.locator('[data-detail-export] > summary').evaluate('(el)=>document.activeElement===el')
                page.locator('#outside').click()
                assert not page.locator('[data-detail-actions-menu]').evaluate('(el)=>el.open')
                page.locator('.activity-detail-panel').evaluate('(el)=>{el.style.setProperty("margin-top",`${innerHeight-140}px`,"important")}')
                trigger.click()
                page.locator('[data-detail-export] > summary').click()
                page.wait_for_timeout(60)
                edge = panel.bounding_box()
                assert edge['y'] >= 0 and edge['y']+edge['height'] <= height, edge
                assert edge['y'] < trigger.bounding_box()['y'], 'Menu must flip above near viewport bottom'
                page.keyboard.press('Escape')
                for _ in range(8):
                    trigger.click(); page.keyboard.press('Escape')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (width, fallback, page.evaluate('[document.documentElement.scrollWidth, ...[...document.querySelectorAll("body *")].filter(el=>el.getBoundingClientRect().right>innerWidth).map(el=>el.className)]'))
                assert page.evaluate('getComputedStyle(document.body).overflow') != 'hidden'
                trigger.click()
                page.locator('.activity-detail-preview-host').evaluate('(el)=>el.hidden=true')
                page.wait_for_timeout(30)
                assert page.locator('[data-floating-action-panel]').count()==0, 'Orphan overlay after preview closes'
                assert not errors, errors
                page.close()
    browser.close()
print('PASS: 16 viewport/theme/top-layer-or-portal cases; export hit tests, keyboard, dismiss, stress, overflow')

from browser_support import browser_executable
from mobile_reliability_fixture import Fixture, ROOT, php
from playwright.sync_api import sync_playwright
from pathlib import Path
import json
import os
import subprocess
from urllib.parse import urlparse

OUT=Path(os.getenv('STRIDEBR_BROWSER_ARTIFACTS','/tmp/stridebr-mobile-density-v1')); OUT.mkdir(parents=True,exist_ok=True)
WIDTHS=[(320,720),(360,800),(375,812),(390,844),(430,932),(560,900),(620,900),(760,1024),(768,1024),(920,1080),(1366,768)]
if os.getenv('STRIDEBR_DENSITY_WIDTHS'):
    selected={int(w) for w in os.environ['STRIDEBR_DENSITY_WIDTHS'].split(',')}
    WIDTHS=[v for v in WIDTHS if v[0] in selected]
count=0
metrics=[]

def check(v,message):
    global count
    count+=1
    assert v,message

def box(el): return el.bounding_box()

with Fixture() as fixture, sync_playwright() as p:
    if 390 in [w for w,h in WIDTHS]:
        equipment=php("require 'src/function/atividade_modelo.php';echo atividadeSalvarEquipamento($pdo,'"+fixture.uid+"',['nome'=>'Mobile shoes','tipo'=>'tenis']);")
        competition=php("require 'src/function/competitions.php';$c=competitionCreate($pdo,'"+fixture.uid+"',['nome'=>'Mobile fixture event','data_inicio'=>'2026-12-01']);echo $c['idcompeticao'];")
    browser=p.chromium.launch(executable_path=browser_executable(),headless=True,args=['--no-sandbox'])
    # Capture actual baseline CSS against the same server-rendered form, without changing the tree.
    baseline=browser.new_context(viewport={'width':390,'height':844},service_workers='block')
    before=fixture.login(baseline)
    for name in ['atividades.css','ui-refresh.css']:
        source=subprocess.check_output(['git','show','HEAD:public/assets/css/'+name],cwd=ROOT,text=True)
        baseline.route('**/assets/css/'+name+'*',lambda route,request,source=source:route.fulfill(status=200,content_type='text/css',body=source))
    before.goto('http://localhost:8080/user/atividades.php?new=1',wait_until='domcontentloaded')
    before.wait_for_selector('.activity-model-panel:visible')
    before.screenshot(path=str(OUT/'before-390.png'))
    metrics.append({'phase':'before','now':box(before.locator('.activity-editor .time-now-button:visible'))})
    baseline.close()
    errors=[]
    for locale in os.getenv('STRIDEBR_DENSITY_LOCALES','pt-BR,en').split(','):
        context=browser.new_context(service_workers='block')
        page=fixture.login(context)
        page.on('pageerror',lambda e:errors.append(str(e)))
        context.add_cookies([{'name':'stridebr_locale_mode','value':locale,'url':'http://localhost:8080'}])
        for width,height in ([] if os.getenv('STRIDEBR_DENSITY_INTERACTIONS_ONLY') else WIDTHS):
            page.set_viewport_size({'width':width,'height':height})
            for theme in ['light','dark']:
                context.add_cookies([{'name':'stridebr_theme','value':theme,'url':'http://localhost:8080'}])
                for mode,url in [('new','/user/atividades.php?new=1'),('edit','/user/editatividade.php?id='+fixture.activity+'&embed=1')]:
                    page.goto('http://localhost:8080'+url,wait_until='domcontentloaded')
                    form=page.locator('form.activity-editor')
                    form.wait_for()
                    page.wait_for_selector('.activity-model-panel:visible')
                    form.locator('input[type=date]').first.fill('2026-12-01')
                    check(page.locator('html').get_attribute('data-theme')==theme,'Actual theme')
                    check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'),'No page overflow')
                    check(form.evaluate('el=>el.scrollWidth<=el.clientWidth+1'),f'{mode} {width}: editor containment')
                    stem=f'{mode}-{width}-{theme}-{locale}'
                    page.screenshot(path=str(OUT/(stem+'-top.png')))
                    footer=form.locator('.activity-form-actions')
                    buttons=footer.locator('button:visible,a:visible')
                    boxes=[box(el) for el in buttons.all()]
                    check(all(b and b['height']>=(43.5 if width<=920 else 31) for b in boxes),f'{stem}: footer touch target')
                    if width>=360 and len(boxes)==2:
                        check(abs(boxes[0]['y']-boxes[1]['y'])<2,f'{stem}: grouped footer shares row')
                    if width<=920:
                        for el in form.locator('.optional-field-chip:visible,.activity-row-action:visible,.derived-edit-button:visible').all():
                            geometry=box(el)
                            check(geometry['height']>=43.5,f'{stem}: auxiliary touch target {el.get_attribute("class")}')
                            check(geometry['width']<form.bounding_box()['width']*.9,f'{stem}: auxiliary action follows content')
                    now=form.locator('.time-now-button:visible')
                    if now.count():
                        b=box(now);check(b['width']<110 and b['height']>=43.5,f'{stem}: compact Now')
                    strip=form.locator('.activity-model-panel:visible .activity-metrics-strip').first
                    if strip.count():
                        check(len(strip.evaluate('el=>getComputedStyle(el).gridTemplateColumns').split())>=2 if width<=920 else True,f'{stem}: related metrics retain columns')
                        strip.scroll_into_view_if_needed(); page.screenshot(path=str(OUT/(stem+'-metrics.png')))
                    for detail in ['equipment','competition']:
                        toggle=form.locator('[data-toggle-log-detail="'+detail+'"]')
                        if toggle.count(): toggle.click()
                    details=form.locator('.activity-log-details')
                    if details.count(): details.scroll_into_view_if_needed();page.screenshot(path=str(OUT/(stem+'-details.png')))
                    footer.scroll_into_view_if_needed();page.screenshot(path=str(OUT/(stem+'-footer.png')))
                    if width<=430:
                        textarea=form.locator('textarea[name=observacoes]')
                        textarea.fill('Long notes for a mobile activity / Observações detalhadas')
                        textarea.focus();page.set_viewport_size({'width':width,'height':max(340,height-300)})
                        textarea.scroll_into_view_if_needed()
                        page.wait_for_timeout(40)
                        check(box(footer)['y']+box(footer)['height']<=page.viewport_size['height']+1,f'{stem}: footer in reduced viewport')
                        check(box(textarea)['y']+box(textarea)['height']<=box(footer)['y'],f'{stem}: input remains above footer')
                        page.set_viewport_size({'width':width,'height':height})
                    metrics.append({'mode':mode,'width':width,'theme':theme,'locale':locale,'footer':boxes})
        if 390 not in [w for w,h in WIDTHS]:
            context.close()
            continue
        # Dynamic real models, optional fields and segments at a representative narrow width.
        page.set_viewport_size({'width':390,'height':844})
        for slug in ['corrida','caminhada','ciclismo','musculacao','atletismo']:
            page.goto('http://localhost:8080/user/atividades.php?new=1',wait_until='domcontentloaded')
            sport=page.locator('form.activity-editor select[name=idmodalidade]')
            option=sport.locator('option[data-slug="'+slug+'"]')
            if not option.count() and slug=='atletismo': option=sport.locator('option[data-slug^="atletismo-"]').first
            if not option.count(): raise AssertionError('Required sport missing: '+slug)
            sport.select_option(option.get_attribute('value'),force=True)
            page.locator('.activity-model-panel[data-main-modality="'+option.get_attribute('value')+'"]:visible').wait_for()
            check(page.locator('.activity-model-panel:visible').count()==1,'One active sport model')
            optional=page.locator('.activity-model-panel:visible [data-show-optional-field]:visible').first
            if optional.count(): optional.click()
            segments=page.locator('.activity-model-panel:visible [data-enable-segments]:visible')
            if segments.count():
                segments.click()
                add=page.locator('.activity-model-panel:visible [data-add-unit]:visible')
                if add.count():
                    add.click();page.locator('.activity-model-panel:visible [data-remove-unit]:visible').last.scroll_into_view_if_needed()
                    check(box(add)['width']<page.viewport_size['width']*.9,'Compact dynamic add unit')
                    remove=page.locator('.activity-model-panel:visible [data-remove-unit]:visible').last
                    check(box(remove)['height']>=43.5 and box(remove)['width']<page.viewport_size['width']*.9,'Dynamic remove remains compact and touchable')
                    page.screenshot(path=str(OUT/(slug+'-units-'+locale+'.png')))
                    page.locator('.activity-model-panel:visible [data-remove-unit]:visible').last.click()
            check(page.evaluate('document.documentElement.scrollWidth<=innerWidth'),'Dynamic sport containment')
        page.goto('http://localhost:8080/user/atividades.php?new=1',wait_until='domcontentloaded')
        page.wait_for_selector('.activity-model-panel:visible')
        form=page.locator('form.activity-editor')
        sport=form.locator('select[name=idmodalidade]')
        running=sport.locator('option[data-slug="corrida"]')
        sport.select_option(running.get_attribute('value'),force=True)
        page.locator('.activity-model-panel[data-main-modality="'+running.get_attribute('value')+'"]:visible').wait_for()
        close_segments=form.locator('.activity-model-panel:visible [data-close-segments]:visible')
        if close_segments.count(): close_segments.click()
        form.locator('[data-field-slug="distancia"] input[type=number]').fill('5')
        for selector,value in [('[data-duration-hours]','0'),('[data-duration-minutes]','25'),('[data-duration-seconds]','0')]:
            form.locator('.activity-model-panel:visible '+selector+':visible:not(:disabled)').first.fill(value)
        form.locator('input[name=data]').fill('2026-12-01')
        form.locator('[data-toggle-log-detail="equipment"]').click()
        equipment_input=form.locator('input[name="equipamentos[]"][value="'+equipment+'"]')
        equipment_input.locator('..').click()
        check(equipment_input.is_checked(),'Equipment selected by tapping its label')
        form.locator('[data-toggle-log-detail="competition"]').click()
        form.locator('select[name=idcompeticao]').select_option(competition)
        form.locator('select[name=visibilidade]').select_option('amigos')
        form.locator('textarea[name=observacoes]').fill('Mobile browser: equipment, competition and metrics')
        page.wait_for_timeout(300)
        form.evaluate('el=>el.scrollTop=0')
        page.wait_for_timeout(40)
        check(form.evaluate('el=>el.scrollTop')==0,'Focused field does not trap manual scrolling')
        check(form.evaluate('f=>f.checkValidity()'),'Real populated activity is valid')
        with page.expect_response(lambda r:r.request.method=='POST' and '/user/atividades.php' in r.url) as saved:
            form.locator('.activity-form-actions button[type=submit]').click()
        check(saved.value.status==200 and saved.value.json().get('ok'),'Real mobile activity saved through the existing async form')
        check(php("$q=$pdo->prepare('SELECT count(*) FROM registros_atividade WHERE idusuario=? AND idcompeticao=?');$q->execute(['"+fixture.uid+"','"+competition+"']);echo $q->fetchColumn();")!='0','Real mobile activity save linked to competition')
        context.close()
    check(not errors,'No uncaught JS: '+str(errors))
    browser.close()
(OUT/('geometry-'+ '-'.join(str(w) for w,h in WIDTHS)+('-interactions' if os.getenv('STRIDEBR_DENSITY_INTERACTIONS_ONLY') else '')+'.json')).write_text(json.dumps(metrics,indent=2))
print(f'PASS: activity mobile density {count} geometry/interaction assertions; artifacts {OUT}')

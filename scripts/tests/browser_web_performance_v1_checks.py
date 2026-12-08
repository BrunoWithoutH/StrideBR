"""Authenticated visual/interaction regression for the profiled shared components."""
import argparse
import json
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_support import browser_executable
from browser_web_performance_v1 import PerfFixture, BASE

ap=argparse.ArgumentParser();ap.add_argument('--phase',choices=['before','after'],required=True);ap.add_argument('--output',type=Path,required=True);args=ap.parse_args();args.output.mkdir(parents=True,exist_ok=True)
count=0;formatter_counts=[]
def check(ok,label):
 global count
 count+=1
 assert ok,label
with PerfFixture() as fixture,sync_playwright() as p:
 b=p.chromium.launch(executable_path=browser_executable(),args=['--no-sandbox'])
 errors=[];failures=[]
 for locale in ['pt-BR','en']:
  c=b.new_context(service_workers='block');page=fixture.login(c)
  page.add_init_script("window.__numberFormats=0;Intl.NumberFormat=new Proxy(Intl.NumberFormat,{construct(t,a,n){window.__numberFormats++;return Reflect.construct(t,a,n)}})")
  page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('response',lambda r:failures.append((r.url.split('?')[0],r.status)) if r.url.startswith(BASE) and r.status>=500 else None)
  c.add_cookies([{'name':'stridebr_locale_mode','value':locale,'url':BASE}])
  for width,height in [(320,720),(390,844),(768,1024),(1366,768)]:
   page.set_viewport_size({'width':width,'height':height})
   for theme in ['light','dark']:
    if args.phase=='before' and (locale!='pt-BR' or theme!='light'):continue
    c.add_cookies([{'name':'stridebr_theme','value':theme,'url':BASE}])
    for surface,url in [('home','/home.php'),('history','/user/atividades.php'),('new','/user/atividades.php?new=1'),('edit','/user/editatividade.php?id='+fixture.activity+'&embed=1'),('schedule','/user/cronogramatreinos.php'),('exercises','/user/bibliotecaexercicios.php'),('builder','/user/exercicioscronograma.php?idtreino='+fixture.workout[0])]:
     response=page.goto(BASE+url,wait_until='domcontentloaded')
     check(response.status==200,f'{surface}: HTTP success')
     if surface in ['new','edit']:page.wait_for_selector('.activity-model-panel:visible')
     page.wait_for_timeout(250)
     check(page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),f'{surface}/{width}: containment')
     check(page.locator('html').get_attribute('data-theme')==theme,'Theme preserved')
     values=page.evaluate("()=>({locale:StrideBRI18n.locale,today:StrideBRI18n.t('common.today'),number:StrideBRI18n.number(1234.5,2)})")
     check(values['locale']==locale and values['today']==('Hoje' if locale=='pt-BR' else 'Today'),'Locale and UTF-8 dictionary preserved')
     check(values['number']==('1.234,50' if locale=='pt-BR' else '1,234.50'),'Regional number format preserved')
     if width==320 and theme=='light' and surface=='home':
      parity=page.evaluate("()=>[-0,0,2,999,1000,-2,1.25].every(v=>[0,1,2,3].every(d=>StrideBRI18n.number(v,d)===new Intl.NumberFormat(StrideBRI18n.locale==='en'?'en-US':'pt-BR',{minimumFractionDigits:d,maximumFractionDigits:d}).format(v)))")
      check(parity,'Number formatting, grouping, precision and negative zero match native locale contract')
      check(page.evaluate("StrideBRI18n.t('activity.notes')")==('Observações' if locale=='pt-BR' else 'Notes'),'UTF-8 accents survive dictionary decoding')
     stem=f'{surface}-{width}-{theme}-{locale}';page.screenshot(path=str(args.output/(stem+'.png')))
     if surface in ['new','edit']:
      if surface=='new':page.locator('html.activity-editor-open').wait_for(state='attached')
      else:check(not page.evaluate("document.documentElement.classList.contains('ui-modal-scroll-locked')"),'Embedded editor leaves parent scroll available')
      page.locator('#modalidade').select_option(page.locator('#modalidade option[data-slug=caminhada]').get_attribute('value'));page.wait_for_selector('.activity-model-panel:visible')
      field=page.locator('textarea[name=observacoes]');field.fill('Performance validation / Observações')
      for kind in ['competition','equipment']:
       toggle=page.locator('[data-toggle-log-detail="'+kind+'"]:visible')
       if toggle.count():toggle.first.click()
      page.locator('.activity-form-actions').scroll_into_view_if_needed();page.screenshot(path=str(args.output/(stem+'-actions.png')))
      if surface=='new':
       page.locator('button.activity-icon-button[data-close-activity-form]:visible').first.click()
       page.locator('html.activity-editor-open').wait_for(state='detached')
       check(not page.locator('html.ui-modal-scroll-locked').count(),'Closing registration leaves document unlocked')
     elif surface=='history':
      page.locator('[data-open-activity-detail]').first.click();page.wait_for_selector('[data-detail-content]:not([hidden])')
      page.locator('[data-detail-actions-menu]>summary').click();page.locator('[data-detail-export]>summary').click()
      page.locator('[data-detail-export-json]').click(trial=True)
      check(not page.locator('[data-detail-export-json]').is_hidden(),'Export accessible')
      page.keyboard.press('Escape');page.locator('[data-open-full-activity-details]').click();page.wait_for_selector('[data-activity-v3].is-detail')
      check(not page.evaluate("document.documentElement.classList.contains('ui-modal-scroll-locked')"),'Full detail does not lock page')
     elif surface=='schedule':
      page.locator('[data-view=month]').click();check(page.locator('[data-calendar-view=month]').is_visible(),'Month calendar')
      page.locator('[data-view=week]').click();page.locator('[data-preview-workout]:visible').first.click()
      page.locator('[data-edit-workout]:visible').first.click();page.wait_for_selector('[data-workout-editor]:not([hidden])')
      page.locator('html.ui-modal-scroll-locked').wait_for(state='attached')
      page.screenshot(path=str(args.output/(stem+'-builder.png')))
      page.locator('button.icon-button[data-close-workout]:visible').first.click()
     elif surface=='builder':
      check(page.locator('[data-wb-card]').count()==8,'Builder retains eight prescribed exercises')
      page.locator('[data-wb-toggle]').first.click()
      sets=page.locator('[data-wb-card] .wb-field-sets input:visible').first;sets.fill('4')
      check(sets.input_value()=='4','Prescription editing remains responsive')
     elif surface=='exercises':
      search=page.locator('input[type=search]:visible').first;search.fill('Performance exercise');search.press('Enter');page.wait_for_load_state('domcontentloaded')
      check(page.locator('body').inner_text().count('Performance exercise')>0,'Exercise search works')
     delta=page.evaluate("()=>{const n=window.__numberFormats;for(let i=0;i<100;i++)StrideBRI18n.number(i+.25,2);return window.__numberFormats-n}")
     formatter_counts.append(delta)
     if args.phase=='after':check(delta<=1,'Repeated numeric rendering reuses Intl formatter')
  c.close()
 b.close()
check(not errors,f'No uncaught JS: {errors}');check(not failures,f'No HTTP 5xx: {failures}')
(args.output/'validation.json').write_text(json.dumps({'assertions':count,'formatter_constructors':formatter_counts,'errors':errors,'failures':failures},indent=2))
print(f'PASS: Web Performance V1 visual/interaction {count} assertions; {args.output}')

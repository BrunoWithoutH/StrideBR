"""Local authenticated profiling; source changes must follow a separately saved baseline."""
import argparse
import json
import platform
import statistics
import subprocess
import time
from pathlib import Path
from playwright.sync_api import sync_playwright
from browser_support import browser_executable
from mobile_reliability_fixture import Fixture, ROOT, php

BASE='http://localhost:8080'
PROFILES={'desktop':(1366,768,1,0,0),'cpu':(390,844,4,0,0),'mobile':(390,844,4,150,200000)}
OBS=r'''(() => {
 const p=window.__perf={tasks:[],shifts:[],lcp:[],paint:[]};
 const selector=n=>n?`${n.tagName?.toLowerCase()}${n.id?'#'+n.id:''}${n.className&&typeof n.className==='string'?'.'+n.className.trim().split(/\s+/).slice(0,3).join('.'):''}`:'';
 for(const [type,collect] of Object.entries({longtask:e=>p.tasks.push({start:e.startTime,duration:e.duration}), 'layout-shift':e=>{if(!e.hadRecentInput)p.shifts.push({start:e.startTime,value:e.value,sources:e.sources.map(s=>({node:selector(s.node),previous:s.previousRect,current:s.currentRect}))})},'largest-contentful-paint':e=>p.lcp.push({start:e.startTime,size:e.size,node:selector(e.element)}),paint:e=>p.paint.push({name:e.name,start:e.startTime})})) {
  try{new PerformanceObserver(l=>l.getEntries().forEach(collect)).observe({type,buffered:true})}catch{}
 }
})()'''

class PerfFixture(Fixture):
 def __enter__(self):
  super().__enter__()
  try:
   seed = r"""
require 'src/function/atividade_modelo.php';
require 'src/function/cronograma.php';
$u='__USER__';
$models=$pdo->query("SELECT mm.idmodelo,m.slug FROM modelos_modalidade mm JOIN modalidades m USING(idmodalidade) WHERE mm.padrao AND mm.ativo AND m.slug IN ('corrida','caminhada','ciclismo') ORDER BY m.slug")->fetchAll();
for ($i=0;$i<60;$i++) {
    $m=$models[$i%count($models)]['idmodelo']; $values=[];
    foreach (atividadeBuscarCamposModelo($pdo,$m,true) as $field) {
        if ($field['slug']==='distancia') $values[$field['idcampo']]=5+($i%10);
        if ($field['slug']==='duracao') $values[$field['idcampo']]=sprintf('00:%02d:00',30+($i%10));
    }
    atividadeSalvarRegistro($pdo,$u,[
        'idmodelo'=>$m,'titulo'=>'Performance activity '.str_pad((string)$i,2,'0',STR_PAD_LEFT),
        'data_inicio'=>(new DateTimeImmutable('today'))->modify('-'.$i.' days')->format('Y-m-d').' 08:00',
        'status'=>'concluido','visibilidade'=>'privado','permitir_campos_vazios'=>true,
        'unidades'=>[['values'=>$values]],
    ]);
}
$schedule=cronogramaCriar($pdo,$u,'Performance schedule'); $exercises=[];
for ($i=0;$i<30;$i++) $exercises[]=cronogramaCriarExercicio($pdo,$u,'Performance exercise '.$i);
$workouts=[];
for ($i=0;$i<4;$i++) {
    $workout=cronogramaSalvarTreino($pdo,$u,[
        'idcronograma'=>$schedule,'titulo'=>'Performance workout '.$i,'dia_semana'=>$i+1,
        'hora_inicio'=>'18:00','hora_fim'=>'19:00','vigencia_inicio'=>'2026-01-01','idmodalidade'=>'m_musculacao',
    ]);
    $rows=[];
    foreach (array_slice($exercises,0,8) as $exercise) $rows[]=[
        'idexercicio'=>$exercise,'metodo_prescricao'=>'standard',
        'prescription'=>['version'=>1,'method'=>'standard','sets'=>3,'reps'=>['mode'=>'fixed','value'=>10],'rest_after_s'=>60],
    ];
    cronogramaSalvarExercicios($pdo,$workout,$u,$rows,[]); $workouts[]=$workout;
}
echo json_encode($workouts);
"""
   self.workout=json.loads(php(seed.replace('__USER__',self.uid)))
  except BaseException:
   super().__exit__();raise
  return self

def summarize(rows):
 out={}
 for key in sorted({(r['surface'],r['profile'],r['cache']) for r in rows}):
  group=[r for r in rows if (r['surface'],r['profile'],r['cache'])==key]
  metrics={}
  for name in group[0]['metrics']:
   values=[r['metrics'][name] for r in group if isinstance(r['metrics'].get(name),(int,float))]
   if values:metrics[name]={'median':statistics.median(values),'min':min(values),'max':max(values)}
  out['/'.join(key)]={'runs':len(group),'metrics':metrics}
 return out

def cpu_hotspots(profile):
 nodes={n['id']:n for n in profile['nodes']};counts={}
 for sample in profile.get('samples',[]):
  n=nodes[sample]['callFrame'];key=(n.get('url',''),n.get('functionName',''),n.get('lineNumber',0)+1)
  counts[key]=counts.get(key,0)+1
 return [{'url':k[0],'function':k[1],'line':k[2],'samples':v} for k,v in sorted(counts.items(),key=lambda x:-x[1])[:35]]

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--phase',required=True);ap.add_argument('--output',type=Path,required=True);ap.add_argument('--repeats',type=int,default=5);ap.add_argument('--profiles',default='desktop,mobile');ap.add_argument('--surfaces',default='home,history,new');ap.add_argument('--caches',default='cold,warm');args=ap.parse_args()
 args.output.mkdir(parents=True,exist_ok=True);rows=[]
 with PerfFixture() as fixture,sync_playwright() as p:
  browser=p.chromium.launch(executable_path=browser_executable(),args=['--no-sandbox'])
  meta={'phase':args.phase,'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'browser':browser.version,'platform':platform.platform(),'dataset':{'activities':61,'personal_exercises':30,'workouts':4,'exercises_per_workout':8},'profiles':PROFILES,'service_worker':'blocked for controlled profiling','settle_ms':2500,'capture':'navigation until ready + 2500ms; interactions measured separately','repeats':args.repeats,'metric_scope':'CDP duration counters reset by navigation; absolute per-document values','fixture_user':fixture.uid}
  routes={'home':'/home.php','history':'/user/atividades.php','new':'/user/atividades.php?new=1','edit':'/user/editatividade.php?id='+fixture.activity+'&embed=1','schedule':'/user/cronogramatreinos.php','agenda':'/user/agenda-mensal.php','exercises':'/user/bibliotecaexercicios.php','progress':'/user/progresso.php','pacer':'/user/pacer.php','gps':'/user/gravar-atividade.php','builder':'/user/exercicioscronograma.php?idtreino='+fixture.workout[0]}
  for profile in args.profiles.split(','):
   width,height,cpu,latency,download=PROFILES[profile]
   for surface in args.surfaces.split(','):
    for rep in range(args.repeats):
     context=browser.new_context(viewport={'width':width,'height':height},service_workers='block',locale='pt-BR')
     page=fixture.login(context);errors=[];http_errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
     page.on('response',lambda r:http_errors.append((r.url.split('?')[0],r.status)) if r.url.startswith(BASE) and r.status>=500 else None)
     cdp=context.new_cdp_session(page);cdp.send('Network.enable');cdp.send('Performance.enable');cdp.send('Emulation.setCPUThrottlingRate',{'rate':cpu})
     if download:cdp.send('Network.emulateNetworkConditions',{'offline':False,'latency':latency,'downloadThroughput':download,'uploadThroughput':100000})
     page.add_init_script(OBS)
     for cache in args.caches.split(','):
      if cache=='cold':cdp.send('Network.clearBrowserCache');cdp.send('Network.setCacheDisabled',{'cacheDisabled':False})
      stem=f'{surface}-{profile}-{cache}-{rep}'
      trace=rep==0 and cache=='cold'
      if trace:
       cdp.send('Profiler.enable');cdp.send('Profiler.start')
       cdp.send('Tracing.start',{'categories':'devtools.timeline,blink.user_timing,v8,disabled-by-default-devtools.timeline.stack','transferMode':'ReturnAsStream'})
      baseline={m['name']:m['value'] for m in cdp.send('Performance.getMetrics')['metrics']}
      response=page.goto(BASE+routes[surface],wait_until='domcontentloaded',timeout=60000)
      assert response and response.status==200,(surface,response.status if response else None)
      if surface in ['new','edit']:page.wait_for_selector('.activity-model-panel:visible',timeout=60000)
      page.wait_for_timeout(2500)
      timing={m['name']:m['value'] for m in cdp.send('Performance.getMetrics')['metrics']}
      raw=page.evaluate('''()=>({observed:window.__perf,nav:performance.getEntriesByType('navigation')[0].toJSON(),resources:performance.getEntriesByType('resource').map(e=>({url:e.name,initiator:e.initiatorType,transfer:e.transferSize,encoded:e.encodedBodySize,decoded:e.decodedBodySize,duration:e.duration})),nodes:document.getElementsByTagName('*').length})''')
      tasks=raw['observed']['tasks'];shifts=raw['observed']['shifts'];session=0;maximum=0;start=0;last=0
      for s in shifts:
       if s['start']-last>1000 or s['start']-start>5000:session=0;start=s['start']
       session+=s['value'];maximum=max(maximum,session);last=s['start']
      nav=raw['nav'];res=raw['resources'];lcp=raw['observed']['lcp'];paint=raw['observed']['paint'];scripts=[r for r in res if r['initiator']=='script']
      metrics={'ttfb_ms':nav['responseStart']-nav['requestStart'],'fcp_ms':next((e['start'] for e in paint if e['name']=='first-contentful-paint'),None),'lcp_ms':lcp[-1]['start'] if lcp else None,'cls':maximum,'tbt_capture_ms':sum(max(0,t['duration']-50) for t in tasks),'long_tasks':len(tasks),'max_long_task_ms':max([t['duration'] for t in tasks]+[0]),'script_ms':timing.get('ScriptDuration',0)*1000,'layout_ms':timing.get('LayoutDuration',0)*1000,'style_ms':timing.get('RecalcStyleDuration',0)*1000,'requests':len(res)+1,'transfer_bytes':nav['transferSize']+sum(r['transfer'] for r in res),'decoded_bytes':nav['decodedBodySize']+sum(r['decoded'] for r in res),'js_transfer_bytes':sum(r['transfer'] for r in scripts),'js_decoded_bytes':sum(r['decoded'] for r in scripts),'capture_ms':page.evaluate('performance.now()'),'dom_nodes':raw['nodes'],'paint_trace_ms':None}
      row={'surface':surface,'profile':profile,'cache':cache,'rep':rep,'metrics':metrics,'raw':raw,'server_timing':response.headers.get('server-timing',''),'interactions':[]}
      if trace:
       prof=cdp.send('Profiler.stop')['profile'];(args.output/(stem+'.cpuprofile')).write_text(json.dumps(prof));row['hotspots']=cpu_hotspots(prof)
       complete=[];cdp.once('Tracing.tracingComplete',lambda e:complete.append(e));cdp.send('Tracing.end')
       while not complete:page.wait_for_timeout(50)
       stream=complete[0]['stream']
       with (args.output/(stem+'.trace.json')).open('w') as f:
        while True:
         chunk=cdp.send('IO.read',{'handle':stream});f.write(chunk['data'])
         if chunk.get('eof'):break
       cdp.send('IO.close',{'handle':stream})
       events=json.loads((args.output/(stem+'.trace.json')).read_text()).get('traceEvents',[])
       metrics['paint_trace_ms']=sum(e.get('dur',0) for e in events if e.get('name')=='Paint' and e.get('ph')=='X')/1000
      if rep==0:page.screenshot(path=str(args.output/(stem+'.png')))
      def interact(label,action,ready=None):
       start=time.perf_counter();action()
       if ready:ready()
       page.evaluate('()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
       row['interactions'].append({'name':label,'wall_ms':(time.perf_counter()-start)*1000})
      if surface=='history':
       interact('preview',lambda:page.locator('[data-open-activity-detail]').first.click(),lambda:page.wait_for_selector('[data-detail-content]:not([hidden])'))
       interact('action_menu',lambda:page.locator('[data-detail-actions-menu] > summary').click())
       page.keyboard.press('Escape')
       interact('full_detail',lambda:page.locator('[data-open-full-activity-details]').click(),lambda:page.wait_for_selector('[data-activity-v3].is-detail'))
      elif surface in ['new','edit']:
       interact('change_sport',lambda:page.locator('#modalidade').select_option(label='Caminhada'))
      elif surface=='schedule':
       interact('calendar_month',lambda:page.locator('[data-view=month]').click(),lambda:page.wait_for_selector('[data-calendar-view=month]:visible'))
       page.locator('[data-view=week]').click()
       interact('workout_preview',lambda:page.locator('[data-preview-workout]:visible').first.click(),lambda:page.wait_for_selector('[data-edit-workout]:visible'))
       interact('workout_edit',lambda:page.locator('[data-edit-workout]:visible').first.click(),lambda:page.wait_for_selector('[data-workout-editor]:not([hidden])'))
      elif surface=='exercises':
       search=page.locator('input[type=search]:visible').first
       interact('exercise_search',lambda:(search.fill('Performance exercise'),search.press('Enter')),lambda:page.wait_for_load_state('domcontentloaded'))
      elif surface=='builder':
       interact('expand_exercise',lambda:page.locator('[data-wb-toggle]').first.click())
       field=page.locator('[data-wb-card] input[type=number]:visible').first
       interact('edit_prescription',lambda:field.fill('4'))
      elif surface=='home':
       interact('internal_navigation',lambda:page.locator('a[href="/user/atividades.php"]:visible').first.click(),lambda:page.wait_for_url('**/user/atividades.php',wait_until='domcontentloaded'))
      assert not errors,errors;assert not http_errors,http_errors
      rows.append(row);(args.output/'results.json').write_text(json.dumps({'meta':meta,'samples':rows,'summary':summarize(rows)},indent=2))
      print(stem,json.dumps(metrics),flush=True)
     context.close()
  browser.close()
 print('PASS profiling:',len(rows),'samples;',args.output)

if __name__=='__main__':main()

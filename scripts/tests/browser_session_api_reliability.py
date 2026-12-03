"""Real local HTTP/JSON session contracts using disposable users only."""
import json
import time
import uuid
import subprocess
from pathlib import Path
from browser_support import browser_executable
from mobile_reliability_fixture import Fixture, php, ROOT
from playwright.sync_api import sync_playwright

BASE='http://localhost:8080'
count=0

def check(ok,label):
    global count
    count+=1
    assert ok,label

def denied(response,code='auth_required',status=401):
    check(response.status==status,'Expected authentication/legal status')
    check('application/json' in response.headers.get('content-type',''),'JSON content type, including requests without Accept')
    body=response.json()
    check(body.get('ok') is False and body.get('code')==code and isinstance(body.get('error'),str),'Stable web error envelope')
    check('location' not in response.headers and 'no-store' in response.headers.get('cache-control',''),'No redirects/cache on JSON errors')

def session_edit(context,uid,code):
    sid=next(c['value'] for c in context.cookies() if c['name']=='PHPSESSID')
    result=subprocess.run(['docker','compose','exec','-T','--user','www-data','app','php','-r',"session_id('"+sid+"');session_start();if (($_SESSION['IdUsuario']??'')!=='"+uid+"') exit(2);"+code+";session_write_close();"],cwd=ROOT,capture_output=True,text=True)
    if result.returncode:raise RuntimeError('Cannot edit own fixture session: '+result.stderr)

with Fixture() as fixture,sync_playwright() as p:
    browser=p.chromium.launch(executable_path=browser_executable(),args=['--no-sandbox'])
    anonymous=browser.new_context()
    denied(anonymous.request.post(BASE+'/api/web-session.php',max_redirects=0),'method_not_allowed',405)
    for route in ['/api/web-session.php','/function/treino_sessao.php']:
        denied(anonymous.request.get(BASE+route,max_redirects=0))
    denied(anonymous.request.post(BASE+'/api/gps-salvar.php',data={},max_redirects=0))
    denied(anonymous.request.get(BASE+'/user/account.php',headers={'X-Requested-With':'XMLHttpRequest'},max_redirects=0))
    denied(anonymous.request.get(BASE+'/user/account.php',headers={'Accept':'application/json'},max_redirects=0))
    denied(anonymous.request.post(BASE+'/user/account.php',data='{}',headers={'Content-Type':'application/json'},max_redirects=0))
    for method,route in [('get','/user/account.php'),('post','/function/integration-action.php'),('post','/function/salvarcronograma.php')]:
        r=getattr(anonymous.request,method)(BASE+route,max_redirects=0)
        check(r.status==302 and r.headers.get('location','').startswith('/login.php?'),'HTML navigation/traditional form redirects to login')
    r=anonymous.request.post(BASE+'/function/integration-action.php',form={'return':'/user/settings.php'},max_redirects=0)
    check('redirect=%2Fuser%2Fsettings.php' in r.headers['location'],'Traditional POST returns to supplied safe page')
    r=anonymous.request.post(BASE+'/function/integration-action.php',form={'return':'https://evil.invalid'},max_redirects=0)
    check('redirect=%2Fhome.php' in r.headers['location'],'External return URL rejected')
    mobile=anonymous.request.get(BASE+'/api/v1/me',max_redirects=0)
    check(mobile.status==401 and isinstance(mobile.json().get('error'),dict),'Native API error envelope preserved')
    anonymous.close()
    apiFirst=browser.new_context()
    denied(apiFirst.request.get(BASE+'/function/treino_sessao.php',max_redirects=0))
    logged=fixture.login(apiFirst)
    check(logged.url.endswith('/home.php'),'API auth failure does not poison subsequent login return')
    apiFirst.close()
    for mode in ['persistent_revoked','inactive','version','session_revoked','legal']:
        c=browser.new_context();page=fixture.login(c,mode=='persistent_revoked')
        csrf=c.request.get(BASE+'/api/web-session.php').json()['csrf_token']
        if mode=='persistent_revoked':
            selector=next(x['value'].split('.')[0] for x in c.cookies() if x['name']=='stridebr_device_dev')
            php("$pdo->prepare('UPDATE web_dispositivos_persistentes SET revogado_em=NOW() WHERE selector=?')->execute(['"+selector+"']);")
        elif mode=='inactive':
            php("$pdo->prepare(\"UPDATE usuarios SET statususuario='Desativado' WHERE idusuario=?\")->execute(['"+fixture.uid+"']);")
        elif mode=='version':
            php("$pdo->prepare('UPDATE usuarios SET sessao_versao=sessao_versao+1 WHERE idusuario=?')->execute(['"+fixture.uid+"']);")
        elif mode=='session_revoked':
            sid=next(x['value'] for x in c.cookies() if x['name']=='PHPSESSID')
            import hashlib
            hashed=hashlib.sha256(sid.encode()).hexdigest()
            php("$pdo->prepare('UPDATE sessoes_usuario SET revogado_em=NOW() WHERE sessao_hash=?')->execute(['"+hashed+"']);")
        if mode=='legal':
            php("$pdo->prepare(\"UPDATE usuarios SET termos_versao='fixture-old',privacidade_versao='fixture-old' WHERE idusuario=?\")->execute(['"+fixture.uid+"']);")
        if mode!='persistent_revoked':session_edit(c,fixture.uid,"$_SESSION['SessionGuardCheckedAt']=0"+(";unset($_SESSION['LegalPending']);$_SESSION['StrideBRFeatureFlags']['legal.reaccept.required']=['value'=>true,'at'=>time()]" if mode=='legal' else ''))
        if mode=='legal':
            denied(c.request.get(BASE+'/api/web-session.php',max_redirects=0),'legal_required',403)
            denied(c.request.post(BASE+'/api/gps-salvar.php',form={'csrf_token':csrf},max_redirects=0),'legal_required',403)
            r=c.request.get(BASE+'/user/account.php',max_redirects=0)
            check(r.status==302 and r.headers['location']=='/accept-legal.php','HTML legal redirect')
            check(c.request.get(BASE+'/accept-legal.php').status==200,'Legal acceptance page remains accessible')
            page.goto(BASE+'/accept-legal.php',wait_until='domcontentloaded')
            page.locator('[name=aceite]').check()
            page.locator('.legal-accept-form button').click()
            page.wait_for_url('**/home.php',wait_until='domcontentloaded')
            check(c.request.get(BASE+'/api/web-session.php').status==200,'Accepted state resumes JSON endpoint')
        else:
            denied(c.request.get(BASE+'/api/web-session.php',max_redirects=0))
        if mode=='inactive':php("$pdo->prepare(\"UPDATE usuarios SET statususuario='Ativo' WHERE idusuario=?\")->execute(['"+fixture.uid+"']);")
        c.close()
    c=browser.new_context();fixture.login(c,True)
    probe=ROOT/'public'/('__session_probe_'+uuid.uuid4().hex+'.php')
    try:
        probe.write_text("<?php require_once __DIR__.'/../src/includes/app.php'; stridebr_require_login(); require_once __DIR__.'/../src/config/pg_config.php'; if (stridebr_user_id() !== '"+fixture.uid+"') exit; stridebr_json_response(200,['connections'=>$GLOBALS['stridebr_pdo_initializations'],'user'=>stridebr_user_id()]);")
        c.clear_cookies(name='PHPSESSID')
        result=c.request.get(BASE+'/'+probe.name).json()
        check(result['user']==fixture.uid and result['connections']==1,'Actual HTTP restoration initializes exactly one PDO')
    finally:probe.unlink(missing_ok=True)
    timings=[]
    for _ in range(15):
        start=time.perf_counter();check(c.request.get(BASE+'/api/web-session.php').status==200,'Consecutive valid requests');timings.append((time.perf_counter()-start)*1000)
    print(json.dumps({'sequential_http_requests':15,'median_ms':sorted(timings)[7],'max_ms':max(timings)}))
    c.close()
    with Fixture() as missing:
        c=browser.new_context();fixturePage=missing.login(c)
        session_edit(c,missing.uid,"$_SESSION['SessionGuardCheckedAt']=0")
        php("$pdo->prepare('DELETE FROM usuarios WHERE idusuario=?')->execute(['"+missing.uid+"']);")
        denied(c.request.get(BASE+'/api/web-session.php',max_redirects=0))
        c.close()
    browser.close()
print(f'PASS: Session/API Reliability {count} assertions')

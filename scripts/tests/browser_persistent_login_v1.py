from browser_support import browser_executable
from mobile_reliability_fixture import Fixture, php
from playwright.sync_api import sync_playwright
import subprocess
import sys
import time
import re
from email.utils import parsedate_to_datetime
from mobile_reliability_fixture import ROOT

BASE='http://localhost:8080'
count=0

def check(value,message):
    global count
    count+=1
    assert value,message

with Fixture() as fixture, sync_playwright() as p:
    browser=p.chromium.launch(executable_path=browser_executable(),headless=True,args=['--no-sandbox'])
    def device(context):
        return next((c for c in context.cookies() if c['name']=='stridebr_device_dev'), None)
    def lose_session(context):
        context.clear_cookies(name='PHPSESSID')
    def open_device():
        global issued_headers
        c=browser.new_context(); headers=[]
        c.on('response',lambda r:headers.append(r.header_value('set-cookie') or '') if r.url.endswith('/function/testlogin.php') else None)
        page=fixture.login(c,True)
        issued_headers='\n'.join(headers)
        check(device(c) is not None,'Remember cookie')
        return c,page
    def status(c): return c.request.get(BASE+'/api/web-session.php')
    normal=browser.new_context();fixture.login(normal)
    check(device(normal) is None,'Normal login remains session-only');normal.close()
    c,page=open_device()
    cookie=device(c)
    check(cookie['httpOnly'] and cookie['sameSite']=='Lax' and cookie['path']=='/' and cookie['expires']>0,'Cookie attributes')
    absolute=php("$q=$pdo->prepare('SELECT EXTRACT(EPOCH FROM absoluto_expira_em)::bigint FROM web_dispositivos_persistentes WHERE selector=?');$q->execute(['"+cookie['value'].split('.')[0]+"']);echo $q->fetchColumn();")
    check(time.time()<cookie['expires']<=int(absolute)+2,'Browser cookie deadline never exceeds server absolute deadline')
    expires=re.search(r'stridebr_device_dev=[^;]+; expires=([^;]+)',issued_headers,re.I)
    check(expires is not None and abs(parsedate_to_datetime(expires[1]).timestamp()-int(absolute))<2,'Server cookie requests the fixed absolute deadline')
    oldcsrf=status(c).json()['csrf_token']
    lose_session(c)
    restored=status(c)
    check(restored.status==200 and restored.json()['user_id']==fixture.uid,'Restore after loss of PHP session')
    fresh=restored.json()['csrf_token'];check(oldcsrf!=fresh,'Fresh CSRF after restoration')
    check(c.request.post(BASE+'/api/modalidade-favorita.php',form={'csrf_token':oldcsrf,'idmodalidade':'m_geral'}).status==403,'Old CSRF rejected')
    check(c.request.post(BASE+'/api/modalidade-favorita.php',form={'csrf_token':fresh,'idmodalidade':'m_geral'}).status!=403,'Fresh CSRF accepted')
    cookies=[device(c)];c.close()
    c=browser.new_context();c.add_cookies(cookies)
    check(status(c).status==200,'Browser close/reopen from persistent cookie only')
    page=c.new_page();page.goto(BASE+'/home.php',wait_until='domcontentloaded')
    lose_session(c)
    result=page.evaluate("async()=>await Promise.all(Array.from({length:6},()=>fetch('/api/web-session.php').then(async r=>({status:r.status,body:await r.json()}))))")
    check(all(r['status']==200 and r['body']['user_id']==fixture.uid for r in result),'Parallel requests/multiple tabs survive restoration')
    token=device(c)['value']; selector=token.split('.')[0]
    php("$pdo->prepare(\"UPDATE web_dispositivos_persistentes SET rotacionado_em=NOW()-INTERVAL '2 days' WHERE selector=?\")->execute(['"+selector+"']);")
    lose_session(c)
    rotated_results=page.evaluate("async()=>await Promise.all(Array.from({length:6},()=>fetch('/api/web-session.php').then(r=>r.status)))")
    check(all(status==200 for status in rotated_results),'Concurrent rotation requests survive independent PHP restoration')
    check(device(c)['value']!=token,'Token rotated')
    parallel=browser.new_context();oldcookie=dict(device(c));oldcookie['value']=token;parallel.add_cookies([oldcookie])
    response=status(parallel)
    check(response.status==200,'Concurrent previous token tolerated')
    check('stridebr_device_dev=' not in response.headers.get('set-cookie',''),'Previous response cannot overwrite rotated cookie')
    php("$pdo->prepare(\"UPDATE web_dispositivos_persistentes SET anterior_ate=NOW()-INTERVAL '1 second' WHERE selector=?\")->execute(['"+selector+"']);")
    lose_session(parallel)
    check(status(parallel).status==401,'Old token replay denied outside grace')
    check(status(c).status==401,'Replay revokes existing persistent sessions')
    parallel.close();c.close()
    for mode in ['logout','logout_others','blocked','password','revoked_session','idle','absolute','tampered']:
        c,page=open_device();cookie=device(c);selector=cookie['value'].split('.')[0]
        if mode=='logout':
            csrf=status(c).json()['csrf_token']
            c.request.post(BASE+'/function/logout.php',form={'csrf_token':csrf})
        elif mode=='logout_others':
            other,otherpage=open_device()
            csrf=status(other).json()['csrf_token']
            other.request.post(BASE+'/user/account.php',form={'csrf_token':csrf,'action':'logout_others'})
            check(status(other).status==200,'Logout others retains current device')
            other.close()
        elif mode=='blocked':
            php("$pdo->prepare(\"UPDATE usuarios SET statususuario='Desativado' WHERE idusuario=?\")->execute(['"+fixture.uid+"']);")
        elif mode=='password':
            csrf=status(c).json()['csrf_token']
            c.request.post(BASE+'/user/account.php',form={'csrf_token':csrf,'action':'change_password','senha_atual':'Mobile-fixture-2026!','nova_senha':'Mobile-fixture-new-2026!','confirmar_senha':'Mobile-fixture-new-2026!'})
        elif mode=='revoked_session':
            php("$q=$pdo->prepare('SELECT sessao_hash FROM web_dispositivos_persistentes WHERE selector=?');$q->execute(['"+selector+"']);stridebr_session_revoke($pdo,'"+fixture.uid+"',$q->fetchColumn());")
        elif mode in ['idle','absolute']:
            sql="UPDATE web_dispositivos_persistentes SET inativo_expira_em=NOW()-INTERVAL '1 second'"+(" , absoluto_expira_em=NOW()-INTERVAL '1 second'" if mode=='absolute' else '')+" WHERE selector=?"
            php("$pdo->prepare(\""+sql+"\")->execute(['"+selector+"']);")
        else:
            cookie['value']=selector+'.'+'0'*64;c.add_cookies([cookie])
        lose_session(c)
        c.add_cookies([cookie])
        check(status(c).status==401,mode+' prevents restoration')
        if mode=='password': php("$pdo->prepare('UPDATE usuarios SET senhausuario=? WHERE idusuario=?')->execute([stridebr_password_hash('Mobile-fixture-2026!'),'"+fixture.uid+"']);")
        if mode=='blocked': php("$pdo->prepare(\"UPDATE usuarios SET statususuario='Ativo' WHERE idusuario=?\")->execute(['"+fixture.uid+"']);")
        c.close()
    c,page=open_device()
    selector=device(c)['value'].split('.')[0]
    original=php("$q=$pdo->prepare('SELECT sessao_hash FROM web_dispositivos_persistentes WHERE selector=?');$q->execute(['"+selector+"']);echo $q->fetchColumn();")
    lose_session(c);check(status(c).status==200,'Second PHP session binds same device')
    php("stridebr_session_revoke($pdo,'"+fixture.uid+"','"+original+"');")
    lose_session(c);check(status(c).status==401,'Revoking earlier bound PHP session revokes its device')
    c.close()
    c,page=open_device()
    c.clear_cookies(name='stridebr_device_dev')
    check(c.request.get(BASE+'/api/web-session.php',headers={'Authorization':'Bearer forged'}).status==401,'Authorization header cannot bypass persistent web device validation')
    check(status(c).status==401,'Persistent PHP session also requires the device cookie')
    c.close()
    if '--restart' in sys.argv:
        c,page=open_device()
        oldcsrf=status(c).json()['csrf_token']
        subprocess.run(['docker','compose','up','-d','--no-deps','--force-recreate','app'],cwd=ROOT,check=True)
        for attempt in range(100):
            try:
                response=c.request.get(BASE+'/health.php',timeout=2000)
                if response.ok: break
            except Exception:
                pass
            time.sleep(0.2)
        restored=status(c)
        check(restored.status==200 and restored.json()['user_id']==fixture.uid,'Actual app recreation restores authorization from PostgreSQL')
        check(restored.json()['csrf_token']!=oldcsrf,'Actual app recreation replaces lost PHP session CSRF')
        c.close()
    browser.close()
print(f'PASS: persistent login HTTP/browser {count} assertions')

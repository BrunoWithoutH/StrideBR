from browser_support import browser_executable
"""Local Apache smoke with disposable non-admin users; never target production."""
import json
import os
import subprocess
import uuid
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
prefix = 'sbsec_' + uuid.uuid4().hex[:10]
def php(code):
    guard = "require 'src/includes/app.php'; require 'src/config/pg_config.php'; if (!stridebr_is_development() || getenv('STRIDEBR_DB_HOST') !== 'postgres') exit(2); "
    result = subprocess.run(['docker','compose','exec','-T','app','php','-r',guard+code], cwd=ROOT, capture_output=True, text=True, check=True)
    return result.stdout

ids = [prefix+'a', prefix+'b']
try:
    for uid in ids:
        php("$s=$pdo->prepare(\"INSERT INTO usuarios (idusuario,nomeusuario,nome_exibicao,emailusuario,senhausuario,username,statususuario,onboarding_concluido,termos_versao,privacidade_versao) VALUES (:id,'Security fixture','Security fixture',:email,:password,:id,'Ativo',TRUE,:terms,:privacy)\"); $s->execute(['id'=>'"+uid+"','email'=>'"+uid+"@alpha-test.invalid','password'=>stridebr_password_hash('Security-fixture-2026!'),'terms'=>stridebr_terms_version(),'privacy'=>stridebr_privacy_version()]);")
    activity = php("require 'src/function/atividade_modelo.php'; $model=$pdo->query(\"SELECT idmodelo FROM modelos_modalidade WHERE idmodalidade='m_geral' AND ativo=TRUE ORDER BY padrao DESC LIMIT 1\")->fetchColumn(); echo atividadeSalvarRegistro($pdo,'"+ids[0]+"',['idmodelo'=>$model,'titulo'=>'Security small preview','data_inicio'=>'2026-11-01 08:00','status'=>'concluido','visibilidade'=>'privado']);").strip()
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=browser_executable(), args=['--no-sandbox'])
        errors, failures = [], []
        console_errors = []
        for uid in ids:
            context = browser.new_context()
            page = context.new_page()
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.on('console', lambda message: console_errors.append(message.text) if 'Content Security Policy' in message.text or 'Mixed Content' in message.text else None)
            page.on('response', lambda response: failures.append((response.url.split('?')[0],response.status)) if response.url.startswith('http://localhost:8080') and (response.status >= 500 or (response.status in [401,403] and not response.url.split('?')[0].endswith(('/api/modalidade-favorita.php', '/api/atividade-detalhe.php')))) else None)
            page.goto('http://localhost:8080/login.php',wait_until='domcontentloaded')
            before = next(c['value'] for c in context.cookies() if c['name']=='PHPSESSID')
            page.locator('[name=UEmail]').fill(uid+'@alpha-test.invalid')
            page.locator('[name=USenha]').fill('Security-fixture-2026!')
            page.locator('button[name=submit]').click()
            page.wait_for_url('**/home.php',wait_until='domcontentloaded')
            cookie = next(c for c in context.cookies() if c['name']=='PHPSESSID')
            assert cookie['value'] != before and cookie['httpOnly'] and cookie['sameSite']=='Lax' and cookie['path']=='/'
            if uid == ids[1]:
                response = context.request.get('http://localhost:8080/api/atividade-detalhe.php?id='+activity)
                assert response.status in [403,404], response.status
                assert 'Security small preview' not in response.text()
                context.close()
                continue
            # Synchronizer token is required even with authenticated same-origin cookies.
            rejected = context.request.post('http://localhost:8080/api/modalidade-favorita.php', data={})
            assert rejected.status == 403, rejected.status
            for width,height in [(1366,768),(390,844)]:
                page.set_viewport_size({'width':width,'height':height})
                for theme in ['light','dark']:
                    context.add_cookies([{'name':'stridebr_theme','value':theme,'url':'http://localhost:8080'}])
                    for route in ['/','/home.php','/user/atividades.php','/user/cronogramatreinos.php','/user/agenda-mensal.php','/user/biblioteca.php','/user/progresso.php','/user/settings.php','/user/rotas.php','/user/equipamentos.php','/user/zonas.php']:
                        response = page.goto('http://localhost:8080'+route,wait_until='domcontentloaded')
                        assert response.status == 200, (route,response.status)
                        assert '/login.php' not in page.url
                        assert page.locator('html').get_attribute('data-theme') == theme
                        headers = response.headers
                        for header in ['content-security-policy','x-content-type-options','referrer-policy','permissions-policy','x-frame-options']:
                            assert header in headers, (route,header)
                        assert 'no-store' in headers.get('cache-control',''), route
                        if route == '/user/atividades.php':
                            assert 'camera=(self)' in headers['permissions-policy']
                            page.locator('[data-open-activity-detail="'+activity+'"]').first.click()
                            page.wait_for_selector('[data-detail-content]:not([hidden])')
                            page.locator('[data-detail-actions-menu] > summary').click()
                            page.locator('[data-detail-export] > summary').click()
                            page.locator('[data-detail-export-json]').click(trial=True)
                            assert page.locator('[data-detail-export-gpx]').is_hidden()
                            page.screenshot(path=f'/tmp/stridebr-live-menu-{width}-{theme}.png')
                            page.keyboard.press('Escape')
                            page.locator('[data-open-full-activity-details]').click()
                            page.wait_for_selector('[data-activity-v3].is-detail')
                            page.locator('[data-back-activity-workspace]').click()
                            for _ in range(3):
                                page.locator('[data-close-activity-detail]').first.click()
                                page.locator('[data-open-activity-detail="'+activity+'"]').first.click()
                                page.wait_for_selector('[data-detail-content]:not([hidden])')
                            assert '/login.php' not in page.url
            context.close()
        browser.close()
        assert not errors, errors
        assert not failures, failures
        assert not console_errors, console_errors
    print('PASS: local authenticated routes, cookies/fixation, CSRF rejection, two-user Activity HTTP IDOR, real preview menu, desktop/mobile themes; no uncaught errors or HTTP 5xx')
finally:
    for uid in ids:
        php("$pdo->prepare('DELETE FROM usuarios WHERE idusuario=:id')->execute(['id'=>'"+uid+"']);")

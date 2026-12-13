"""Run in local QA with the disposable fixture from fixture_ux_activities_round3.php."""

import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

from browser_activity_exchange_regressions import tcx
from browser_ux_navigation_round1 import ACTIVITIES, BASE, signin

EVIDENCE = Path('/srv/storage/usuarios/Bruno/Arquivos/StrideBR/StrideBRDocs/UX - Rodada 3') / 'percursos-qa'


def see(page, path):
    response = page.goto(BASE + path)
    assert response and response.ok


def response_for(page, path):
    return page.expect_response(lambda r: urlsplit(r.url).path == path and r.request.method == 'POST')


def json_ok(response):
    payload = response.json()
    assert response.ok and payload.get('ok'), (response.status, payload.get('error'))
    return payload


def detail(page, activity):
    response = page.request.get(f'{BASE}/api/atividade-detalhe.php?id={activity}')
    return json_ok(response)['atividade']


def title(form, name):
    form.locator('[data-edit-activity-title]').click()
    form.locator('[name=titulo]').fill(name)


def form_result(page, name, sport, day, workout=None):
    see(page, ACTIVITIES + '?new=1')
    form = page.locator('#activity-form')
    form.locator('#modalidade').select_option(sport, force=True)
    title(form, name)
    form.locator('[name=data]').fill(day)
    if sport == 'm_musculacao':
        form.locator('[data-strength-add-exercise]:visible').first.click()
        form.locator('[data-strength-exercise-name]').fill('Agachamento QA')
        form.locator('[data-strength-set] input[type=number]').nth(0).fill('30')
        form.locator('[data-strength-set] input[type=number]').nth(1).fill('8')
    else:
        distance = form.locator('[data-field-slug=distancia]:visible input[type=number]').first
        distance.fill('3.5')
    form.locator('[data-duration-minutes]:visible').first.fill('25')
    if workout:
        link = form.locator('[data-toggle-log-detail=workout]')
        if link.is_visible():
            link.click()
        form.locator('[data-workout-select]').select_option(workout, force=True)
    with response_for(page, ACTIVITIES) as saved:
        form.locator('button[type=submit]').click()
    receipt = json_ok(saved.value)
    notice = page.locator('[data-activity-save-notice]')
    expect(notice.locator('[data-saved-details]')).to_contain_text(name)
    expect(notice.locator('[data-view-saved-activity]')).to_be_focused()
    assert receipt['sport'] and receipt['date']
    return receipt['id']


def read_and_filter(page, fixture, recorded):
    page.locator('[data-view-saved-activity]').click()
    expect(page.locator('[data-activity-detail-view]')).to_be_visible()
    see(page, ACTIVITIES)
    row = page.locator(f'[data-history-row][data-activity-id="{recorded}"]')
    search = page.locator('[data-history-search]')
    search.fill('Corrida de ontem QA')
    expect(row).to_be_visible()
    page.locator('[data-history-sport]').select_option('corrida', force=True)
    menu = page.locator('[data-history-filter-menu]')
    menu.locator('summary').click()
    page.locator('[name=with_route]').select_option('1')
    expect(page.locator('[data-history-empty]')).to_be_visible()
    expect(page.locator('[data-history-filter-chips] button')).to_have_count(3)
    expect(page.locator('[data-history-empty-title]')).to_contain_text('corresponde')
    page.keyboard.press('Escape')
    page.locator('[data-remove-history-filter=with_route]').click()
    expect(row).to_be_visible()
    page.locator('[data-history-active-filters] [data-history-clear-all]').click()
    expect(page.locator('[data-history-active-filters]')).to_be_hidden()
    expect(page.locator(f'[data-activity-id="{fixture["route"]}"]')).to_be_visible()
    page.locator('[data-bulk-toggle]').click()
    expect(page.locator('[data-bulk-toolbar]')).to_be_visible()
    page.locator('[data-bulk-cancel]:visible').first.click()
    expect(page.locator('[data-bulk-toolbar]')).to_be_hidden()


def edit_and_preview(page, fixture):
    activity = fixture['route']
    original = detail(page, activity)
    path = f'/user/editatividade.php?id={activity}'
    see(page, path)
    form = page.locator('#activity-form')
    form.locator('[data-duration-minutes]:visible').first.fill('23')
    form.locator('[name=observacoes]').fill('Complemento fictício QA')
    form.locator('.activity-form-actions .activity-primary-action').click()
    page.wait_for_url('**/user/atividades.php*')
    changed = detail(page, activity)
    assert changed['observacoes'] == 'Complemento fictício QA'
    assert changed['rota']['geojson'] == original['rota']['geojson']
    assert changed['rota']['ocultar_inicio_m'] == original['rota']['ocultar_inicio_m']
    assert changed['rota']['ocultar_fim_m'] == original['rota']['ocultar_fim_m']
    see(page, path)
    expect(form.locator('[data-duration-minutes]:visible').first).to_have_value('23')
    form.locator('[name=observacoes]').fill('Desfazer QA')
    form.locator('.activity-form-actions a').last.click()
    assert detail(page, activity)['observacoes'] == 'Complemento fictício QA'
    row = page.locator(f'[data-activity-id="{fixture["route"]}"] .activity-row-main')
    see(page, ACTIVITIES)
    row.click()
    expect(page.locator('.activity-v3').first).to_be_visible()
    expect(page.locator('[data-detail-open-full]:visible')).to_be_visible()
    page.locator('[data-detail-open-full]:visible').click()
    expect(page.locator('[data-activity-detail-view]')).to_be_visible()


def share_and_export(page, fixture):
    actions = page.locator('[data-detail-full-actions]:visible')

    def open_formats(activity):
        see(page, f'{ACTIVITIES}?view=detail&activity={activity}')
        actions.locator('[data-detail-actions-menu] > summary').click()
        actions.locator('[data-detail-export] > summary').click()

    open_formats(fixture['manual'])
    expect(actions.locator('[data-detail-export-gpx]')).to_be_hidden()
    with page.expect_download() as downloaded:
        actions.locator('[data-detail-export-json]').click()
    assert downloaded.value.suggested_filename.endswith('.json')
    open_formats(fixture['route'])
    expect(actions.locator('[data-detail-export-gpx]')).to_be_visible()
    page.keyboard.press('Escape')
    actions.locator('[data-share-activity]').click()
    modal = page.locator('[data-share-modal]')
    expect(modal).to_be_visible()
    expect(modal.locator('[data-share-preview-format]')).to_be_visible()
    expect(modal.locator('.activity-share-review-note')).to_be_visible()
    expect(modal.locator('input[data-share-show=date]')).not_to_be_checked()
    page.screenshot(path=EVIDENCE / 'compartilhar.png', animations='disabled')


def import_activity(page):
    see(page, '/user/importar-exportar.php#importar')
    field = page.locator('[data-import-files]')
    field.set_input_files({'name': 'invalido.gpx', 'mimeType': 'application/gpx+xml', 'buffer': b'invalido'})
    expect(page.locator('.exchange-import-preview[data-status=error]')).to_be_visible()
    file = tcx('Atividade-qa-round3', 16)
    field.set_input_files(file)
    card = page.locator('.exchange-import-preview[data-status=pending]').first
    expect(card.locator('[name=visibilidade]')).to_have_value('privado')
    page.screenshot(path=EVIDENCE / 'importacao-previa.png', animations='disabled')
    with response_for(page, '/api/atividade-importacao-confirmar.php') as confirmed:
        card.locator('button[type=submit]').click()
    activity = json_ok(confirmed.value)['idregistro']
    expect(card).to_have_count(0)
    expect(page.locator('.exchange-import-success a')).to_be_visible()
    assert detail(page, activity)['origem'] == 'importacao'
    field.set_input_files(file)
    expect(page.locator('.exchange-duplicate input')).to_be_visible()
    expect(page.locator('.exchange-duplicate input')).not_to_be_checked()


def gps_offline(page, context, fixture):
    context.grant_permissions(['geolocation'])
    page.add_init_script("""Object.defineProperty(navigator,'geolocation',{value:{watchPosition(cb){window.emitGPS=cb;return 1},clearWatch(){}}});""")
    see(page, '/user/gravar-atividade.php')
    page.locator('[data-gps-start]').click()
    expect(page.locator('[data-gps-phase]')).to_have_attribute('data-phase', 'waiting')
    now = page.evaluate('Date.now()')
    for index in range(5):
        page.evaluate("""([i,t]) => window.emitGPS({coords:{latitude:-27.36,longitude:-53.39+i*.00035,
            accuracy:3,altitude:100,altitudeAccuracy:5,speed:3},timestamp:t+i*10000})""", [index,now])
    page.locator('[data-gps-pause]').click()
    expect(page.locator('[data-gps-phase]')).to_have_attribute('data-phase', 'paused')
    page.screenshot(path=EVIDENCE / 'gps-pausado.png', animations='disabled')
    context.set_offline(True)
    page.locator('[data-gps-finish]').click()
    page.locator('[data-gps-review-title]').fill('GPS Web QA')
    page.locator('[data-gps-review-duration]').fill('00:00:40')
    assert float(page.locator('[data-gps-review-distance]').input_value()) > 0
    save = page.locator('[data-gps-save-form]')
    save.evaluate('form => form.requestSubmit()')
    expect(page.locator('[data-gps-save-state]')).to_have_class('gps-save-state is-pending')
    page.screenshot(path=EVIDENCE / 'gps-envio-pendente.png', animations='disabled')

    def recording():
        return page.evaluate("""() => new Promise((resolve,reject) => {
            const open=indexedDB.open('stridebr-gps-web',1)
            open.onsuccess=()=>{const req=open.result.transaction('recordings').objectStore('recordings').get('active');req.onsuccess=()=>resolve(req.result);req.onerror=reject}
        })""")
    expect(page.locator('[data-gps-save-state]')).to_contain_text('conexão')
    points = len(recording()['points'])
    assert points >= 2 and recording()['pendingUpload']
    context.clear_cookies(name='PHPSESSID')
    context.set_offline(False)
    expect(page.locator('[data-gps-save-state]')).to_contain_text('segura')
    assert len(recording()['points']) == points
    auth = context.new_page()
    signin(auth, fixture['accounts']['user'])
    auth.close()
    submission = {}

    def capture_save(route):
        response = route.fetch()
        submission.update(payload=response.json(), status=response.status, body=route.request.post_data)
        route.fulfill(response=response)

    page.route('**/api/gps-salvar.php', capture_save, times=1)
    save.evaluate('form => form.requestSubmit()')
    page.wait_for_url('**/user/atividades.php?saved=*')
    assert submission['status'] == 200 and submission['payload']['ok'], submission['status']
    activity_id = submission['payload']['idregistro']
    data = detail(page, activity_id)
    assert data['gps_web']['client_source'] == 'web'
    replay = page.request.post(BASE + '/api/gps-salvar.php', data=submission['body'],
                               headers={'Content-Type':'application/x-www-form-urlencoded','Accept':'application/json'})
    repeated = json_ok(replay)
    assert repeated['reused'] and repeated['idregistro'] == activity_id


def main():
    assert urlsplit(BASE).hostname in ('127.0.0.1', 'localhost', '::1')
    fixture = json.loads(Path(sys.argv[1]).read_text())
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        context = browser.new_context(locale='pt-BR', timezone_id='America/Sao_Paulo', viewport={'width':1366,'height':768}, service_workers='block')
        context.route('**/*', lambda r: r.continue_() if r.request.url.startswith(BASE + '/') else r.abort())
        page = context.new_page()
        page.set_default_timeout(7500)
        signin(page, fixture['accounts']['user'])
        recorded = form_result(page, 'Corrida de ontem QA', 'm_corrida', '2026-12-10')
        assert detail(page, recorded)['origem'] == 'manual'
        android = detail(page, fixture['android'])
        assert android['origin_provider'] == 'stridebr_android'
        page.screenshot(path=EVIDENCE / 'confirmacao-manual.png', animations='disabled')
        read_and_filter(page, fixture, recorded)
        print('PASS corrida, vínculo, confirmação, filtros e seleção', flush=True)
        strength = form_result(page, 'Musculação QA', 'm_musculacao', '2026-12-10', fixture['workout'])
        saved_strength = detail(page, strength)
        assert saved_strength['forca'] and saved_strength['treino']['titulo'] == 'Musculação planejada QA'
        assert saved_strength['treino']['planned_date']
        planning_url = saved_strength['treino']['planning_url']
        assert parse_qs(urlsplit(planning_url).query) == {
            'id': [fixture['schedule']], 'view': ['agenda'], 'date': ['2026-12-10'],
        }
        page.locator('[data-view-saved-activity]').click()
        expect(page.locator('[data-activity-detail-view]')).to_be_visible()
        expect(page.locator('.activity-v3-context a:visible')).to_have_attribute('href', planning_url)
        edit_and_preview(page, fixture)
        share_and_export(page, fixture)
        print('PASS musculação, edição, prévia, detalhe, compartilhamento e exportação', flush=True)
        import_activity(page)
        print('PASS importação válida, inválida e duplicidade', flush=True)
        page.set_viewport_size({'width':390,'height':844})
        gps_offline(page, context, fixture)
        empty = browser.new_context(locale='pt-BR').new_page()
        signin(empty, fixture['accounts']['empty'])
        see(empty, ACTIVITIES)
        expect(empty.locator('[data-history-empty]')).to_be_visible()
        browser.close()
    print('PASS GPS offline, autenticação, idempotência e histórico vazio')


if __name__ == '__main__':
    main()

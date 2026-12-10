"""Run against a local StrideBR with the JSON from fixture_web_ux_daily.php."""
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get('STRIDEBR_BROWSER_URL', 'http://127.0.0.1:8080').rstrip('/')
ROUTES = '/user/rotas.php'
HISTORY = '/user/atividades.php'


def login(page, account):
    page.locator('[name=UEmail]').fill(account['email'])
    page.locator('[name=USenha]').fill('Alpha-test-password-123')
    page.locator('[name=remember]').uncheck()
    page.locator('button[name=submit]').click()


def picker(page):
    page.locator('.routes-head').get_by_role('link', name='Criar rota a partir de atividade').click()
    expect(page.get_by_role('heading', name='Escolha uma atividade com GPS')).to_be_visible()
    expect(page.get_by_role('link', name='Voltar', exact=True)).to_have_attribute('href', ROUTES)


def guest_and_empty_picker(page, account):
    page.goto(BASE + '/?lang=pt-BR')
    menu = page.locator('.main-nav details').filter(has=page.locator(f'a[href="{ROUTES}"]'))
    menu.locator('summary').hover()
    menu.locator(f'a[href="{ROUTES}"]').click()
    expect(page).to_have_url(re.compile(r'/login\.php\?'))
    assert parse_qs(urlsplit(page.url).query) == {'redirect': [ROUTES]}
    expect(page.locator('input[name=redirect]')).to_have_value(ROUTES)
    assert not re.search(r'sessão (inválida|expirou)', page.locator('main').inner_text(), re.I)
    login(page, account)
    expect(page).to_have_url(BASE + ROUTES)
    picker(page)
    empty = page.locator('[data-history-empty]')
    expect(empty.get_by_text('Nenhuma atividade com percurso encontrada')).to_be_visible()
    expect(empty.get_by_role('link', name='Gravar com GPS')).to_have_attribute('href', '/user/gravar-atividade.php')
    expect(empty.locator('a[href="/user/importar-exportar.php#importar"]')).to_be_visible()
    page.get_by_role('link', name='Voltar', exact=True).click()
    expect(page).to_have_url(BASE + ROUTES)


def check_route_and_elevation(page, activities):
    page.goto(BASE + ROUTES)
    picker(page)
    checks = {
        'terrain': ('Ganho +236 m · Perda −95 m', 'Estimativa do terreno (Open-Meteo/Copernicus)'),
        'recorded': ('Ganho +12 m · Perda −5 m', 'Altitudes do arquivo TCX'),
        'no_altitude': ('Sem dados de altitude no percurso',),
    }
    for kind, labels in checks.items():
        activity = activities[kind]
        page.locator(f'[data-history-row][data-activity-id="{activity["id"]}"] button.activity-row-main').click()
        expect(page.locator('[data-activity-detail-view]')).to_be_visible()
        expect(page.locator('[data-detail-title]')).to_have_text(activity['title'])
        route = page.locator('[data-activity-v3-route]')
        for label in labels:
            expect(route).to_contain_text(label)
        if kind == 'no_altitude':
            expect(page.locator('[data-activity-detail-view]').get_by_text('Elevação registrada', exact=True)).to_have_count(0)
            expect(route.locator('[data-elevation-profile]')).to_have_count(0)
        else:
            metric = page.locator('[data-detail-header-metrics] > span').filter(has_text='Elevação registrada')
            expect(metric).to_contain_text('12 m')
        if kind == 'recorded':
            with page.expect_response(lambda r: '/api/rota-salvar.php' in r.url) as saved_route:
                page.locator('[data-save-activity-route]').click()
            assert saved_route.value.ok, saved_route.value.text()
            page.get_by_role('link', name='Abrir rota', exact=True).click()
            expect(page.locator('.route-detail h2')).to_have_text(activity['title'])
            picker(page)
        else:
            page.locator('[data-back-activity-workspace]').click()
            expect(page.get_by_role('heading', name='Escolha uma atividade com GPS')).to_be_visible()
    with page.expect_response(lambda r: '/api/atividades-historico.php?' in r.url) as response:
        page.locator('[data-history-search]').fill('TCX UX recorded')
    assert parse_qs(urlsplit(response.value.url).query).get('route_picker') == ['1']
    expect(page.locator('[data-history-row]')).to_have_count(1)


def check_saved_notice(page, existing):
    page.goto(BASE + HISTORY + '?saved=' + existing['id'])
    notice = page.locator('[data-activity-save-notice]')
    expect(notice).to_be_hidden()
    assert notice.evaluate('el => el.getBoundingClientRect().height') == 0

    page.goto(BASE + HISTORY + '?new=1&lang=pt-BR')
    form = page.locator('form.activity-editor')
    sport = form.locator('select[name=idmodalidade]')
    running = sport.locator('option[data-slug="corrida"]').get_attribute('value')
    sport.select_option(running, force=True)
    panel = form.locator(f'.activity-model-panel[data-main-modality="{running}"]:visible')
    expect(panel).to_be_visible()
    panel.locator('[data-field-slug=distancia] input[type=number]').first.fill('5')
    panel.locator('[data-duration-minutes]:visible:not(:disabled)').first.fill('25')
    with page.expect_response(lambda r: r.request.method == 'POST' and '/user/atividades.php' in r.url) as saved:
        form.locator('.activity-form-actions button[type=submit]').click()
    assert saved.value.ok and saved.value.json()['ok']
    expect(notice).to_be_visible()
    expect(notice.get_by_text('Atividade salva', exact=True)).to_be_visible()
    notice.locator('[data-dismiss-activity-save]').click()
    expect(notice).to_be_hidden()
    page.reload()
    expect(notice).to_be_hidden()


def check_pacer(page):
    response = page.goto(BASE + '/user/pacer.php')
    assert response.ok and 'Preencha distância e tempo-alvo' not in response.text()
    expect(page.locator('[name=target_distance_km]')).to_have_value('10')
    goal = page.locator('[name=target_time]')
    expect(goal).to_have_value('52:00')
    summary = page.locator('.pacer-preview-summary')
    expect(summary).to_contain_text('5:12/km')
    goal.fill('50:00')
    expect(summary).to_contain_text('5:00/km')
    goal.fill('')
    expect(page.locator('[data-pacer-preview]')).to_contain_text('Preencha distância e tempo-alvo')


def main():
    assert urlsplit(BASE).hostname in ('127.0.0.1', 'localhost', '::1')
    fixture = json.loads(Path(sys.argv[1]).read_text())
    with sync_playwright() as p:
        browser = getattr(p, os.environ.get('STRIDEBR_BROWSER_ENGINE', 'chromium')).launch()
        guest = browser.new_page(viewport={'width': 1440, 'height': 950}, locale='pt-BR', service_workers='block')
        guest_and_empty_picker(guest, fixture['accounts']['empty'])
        guest.close()
        print('Entra pelo menu público, retorna a Rotas e recebe alternativa sem GPS: OK', flush=True)
        page = browser.new_page(viewport={'width': 1440, 'height': 950}, locale='pt-BR', service_workers='block')
        page.goto(BASE + '/login.php?lang=pt-BR')
        login(page, fixture['accounts']['with_routes'])
        page.wait_for_url('**/home.php')
        check_route_and_elevation(page, fixture['activities'])
        print('Seleção GPS, rota salva, duas fontes de elevação e TCX sem altitude: OK', flush=True)
        check_saved_notice(page, fixture['activities']['recorded'])
        print('Aviso visível somente após salvar, oculto após fechar e recarregar: OK', flush=True)
        check_pacer(page)
        print('Pacer mostra a prévia inicial e recalcula após edição: OK', flush=True)
        browser.close()


if __name__ == '__main__':
    main()

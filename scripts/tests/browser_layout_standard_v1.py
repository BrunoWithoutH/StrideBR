"""Measure rendered Core/Web geometry with a local fixture generated using --with-layout-content."""

import argparse
import json
import os
import re
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from browser_ux_navigation_round1 import BASE, signin

VIEWPORTS = (
    (320, 720), (360, 800), (375, 812), (390, 844), (430, 932),
    (768, 1024), (1024, 768), (1366, 768), (1600, 900), (1920, 1080),
)
STANDARD = {
    '/home.php': '.dashboard-today',
    '/user/atividades.php': '.activity-history-workspace',
    '/user/biblioteca.php?tab=treinos': '.library-tab-stage',
    '/user/biblioteca.php?tab=exercicios': '.library-tab-stage',
    '/user/treinador.php?context=athlete': None,
    '/user/treinador.php?context=coach': None,
    '/user/progresso.php': '[data-progress-dynamic]',
    '/user/progresso.php?sport=corrida': '[data-progress-dynamic]',
    '/user/rotas.php': '.routes-toolbar',
    '/user/pacer.php': None,
    '/user/settings.php': '.settings-form',
    '/user/account.php': '.account-settings-grid',
    '/user/edit-profile.php': '.settings-form',
    '/user/settings.php?view=connections': None,
    '/user/perfil.php': '.profile-banner',
    '/user/zonas.php': None,
    '/user/ferramentastreino.php': '.quick-tools-standalone-grid',
    '/user/equipamentos.php': None,
    '/user/gravar-atividade.php': '.gps-setup-grid',
    '/user/importar-exportar.php': None,
    '/user/amigos.php': None,
    '/user/metas.php': None,
    '/user/competicoes.php': None,
    '/user/notificacoes.php': None,
    '/calendario.php': None,
    '/feedback.php': '.feedback-grid',
}

GEOMETRY = """content => {
    const rect = el => {
        const {left, right, top, bottom, width} = el.getBoundingClientRect();
        return {left, right, top, bottom, width};
    };
    const frame = document.querySelector('main.layout-frame, main .layout-frame');
    const head = frame.querySelector('.activities-history-view:not([hidden]) .layout-heading, .activity-detail-page:not([hidden]) .activity-detail-panel > header')
        || frame.querySelector('.layout-heading, .profile-banner');
    const title = head?.querySelector('h1, #activity-detail-title');
    const dock = document.querySelector('.site-header ~ .floating-utility-dock');
    return {
        viewport: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth,
        frame: rect(frame), head: head && rect(head), title: title && rect(title),
        navs: [...frame.querySelectorAll('.layout-context, .activity-detail-page .activity-v3-tabs')].map(rect),
        content: content && rect(frame.querySelector(content)), dock: dock && rect(dock),
    };
}"""


def almost(actual, expected):
    assert abs(actual - expected) <= 1.5, (actual, expected)


def assert_geometry(page, path, content, expanded=False):
    data = page.evaluate(GEOMETRY, content)
    width = data['viewport']
    mobile = width <= 720
    gutter = 16 if mobile else 24 if width <= 1024 else 32
    wide_gutter = 16 if width <= 1024 else 24
    standard = min(1440, width - 2 * gutter)
    start = (width - standard) / 2
    frame = data['frame']
    almost(frame['width'], width - 2 * wide_gutter if expanded else standard)
    almost(frame['left'], wide_gutter if expanded else start)
    assert data['scroll'] <= width + 1, data
    if data['head']:
        almost(data['head']['left'], start)
        almost(data['head']['width'], standard)
        if data['dock'] and mobile:
            assert data['dock']['bottom'] <= data['head']['top'] + 1
    if path != '/user/perfil.php' and data['title']:
        almost(data['title']['left'], start)
        assert data['title']['right'] <= start + standard + 1
    for nav in data['navs']:
        almost(nav['left'], start)
        assert nav['right'] <= start + standard + 1, nav
    if data['content']:
        almost(data['content']['left'], wide_gutter if expanded else start)
        assert data['content']['right'] <= frame['right'] + 1
    if data['head'] and data['navs'] and 'view=detail' not in path:
        almost(data['navs'][0]['top'] - data['head']['bottom'], 12 if mobile else 16)


def open_page(page, path, locale):
    join = '&' if '?' in path else '?'
    response = page.goto(f'{BASE}{path}{join}lang={locale}', wait_until='domcontentloaded')
    assert response.ok and page.url.startswith(BASE + path.split('?')[0]), (response.status, path)
    expect(page.locator('main.layout-frame, main .layout-frame')).to_have_count(1)


def check_workspaces(page, fixture, locale):
    for path, component in [
        (f'/user/cronogramatreinos.php?id={fixture["schedule"]}&view=week', '.schedule-toolbar'),
        (f'/user/cronogramatreinos.php?id={fixture["schedule"]}&view=month', '.schedule-toolbar'),
        ('/user/agenda-mensal.php', '.monthly-toolbar'),
        (f'/user/rotas.php?id={fixture["route"]}', '.routes-layout'),
        (f'/user/comparar-atividades.php?a={fixture["activities"][0]}&b={fixture["activities"][1]}', '.compare-head'),
    ]:
        open_page(page, path, locale)
        for width, height in VIEWPORTS:
            page.set_viewport_size({'width': width, 'height': height})
            assert_geometry(page, path, component, expanded=True)
            if 'cronogramatreinos' in path and 'view=week' in path:
                calendar = page.locator('[data-calendar-view=week]')
                expect(calendar).to_be_visible()
                if width == 320:
                    assert calendar.evaluate('el => el.scrollWidth > el.clientWidth && getComputedStyle(el).overflowX === "auto"')
            if 'rotas.php' in path:
                expect(page.locator('.route-detail-map')).to_be_visible()

    path = f'/user/atividades.php?view=detail&activity={fixture["activities"][0]}'
    page.set_viewport_size({'width': 1600, 'height': 900})
    open_page(page, path, locale)
    expect(page.locator('.activity-detail-page #activity-detail-title')).to_contain_text('Atividade de QA')
    assert_geometry(page, path, '.activity-detail-page', expanded=True)


def check_interaction(page, fixture, locale):
    page.set_viewport_size({'width': 390, 'height': 844})
    open_page(page, '/user/atividades.php', locale)
    page.locator('.activities-toolbar [data-toggle-activity-form]').click()
    editor = page.locator('.activity-editor-shell')
    expect(editor).to_be_visible()
    expect(page.locator('.mobile-bottom-nav')).to_be_hidden()
    page.keyboard.press('Escape')
    expect(editor).to_be_hidden()
    expect(page.locator('.mobile-bottom-nav')).to_be_visible()

    open_page(page, '/user/account.php', locale)
    active = page.locator('.settings-tabs [aria-current=page]')
    expect(active).to_be_visible()
    assert active.evaluate("""el => {
        const a = el.getBoundingClientRect(), b = el.closest('nav').getBoundingClientRect();
        return a.left >= b.left && a.right <= b.right;
    }""")

    open_page(page, f'/user/cronogramatreinos.php?id={fixture["schedule"]}&view=week', locale)
    page.locator('[data-open-schedule-create]').first.click()
    expect(page.locator('[data-schedule-create]')).to_be_visible()
    expect(page.locator('.mobile-bottom-nav')).to_be_hidden()
    page.keyboard.press('Escape')
    expect(page.locator('[data-schedule-create]')).to_be_hidden()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture', type=Path)
    parser.add_argument('--locale', choices=['pt-BR', 'en'], action='append')
    args = parser.parse_args()
    fixture = json.loads(args.fixture.read_text())
    assert fixture['features'] and urlsplit(BASE).hostname in ('127.0.0.1', 'localhost', '::1')
    engine = os.getenv('STRIDEBR_BROWSER_ENGINE', 'firefox')
    failures = []
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(executable_path=os.getenv('STRIDEBR_BROWSER_EXECUTABLE'))
        context = browser.new_context(service_workers='block')
        context.route(re.compile(r'^(?!' + re.escape(BASE + '/') + r').+'), lambda route: route.abort())
        page = context.new_page()
        signin(page, fixture['accounts']['user'])
        for locale in args.locale or ('pt-BR', 'en'):
            for path, content in STANDARD.items():
                open_page(page, path, locale)
                for theme in ('light', 'dark'):
                    page.evaluate('(theme) => document.documentElement.dataset.theme = theme', theme)
                    for width, height in VIEWPORTS:
                        page.set_viewport_size({'width': width, 'height': height})
                        try:
                            assert_geometry(page, path, content)
                        except AssertionError as exc:
                            failures.append(f'{path} {locale} {theme} {width}: {exc}')
            print(f'Geometria comum {locale}: {len(failures)} falhas acumuladas', flush=True)
            if not failures:
                check_workspaces(page, fixture, locale)
                check_interaction(page, fixture, locale)
        browser.close()
    assert not failures, '\n' + '\n'.join(failures[:35])
    print(f'OK Layout Standard V1 ({engine}): geometria, calendários, mapa, comparação, modais e abas')


if __name__ == '__main__':
    main()

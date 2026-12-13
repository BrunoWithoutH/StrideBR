"""Run on a local app with a disposable database, a fixture, and the /u/ profile rewrite."""
import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import expect, sync_playwright

BASE = os.getenv('STRIDEBR_BROWSER_URL', 'http://127.0.0.1:8080').rstrip('/')
HOME = '/home.php'
SCHEDULE = '/user/cronogramatreinos.php'
AGENDA = '/user/agenda-mensal.php'
LIBRARY = '/user/biblioteca.php'
TRAINER = '/user/treinador.php'
ACTIVITIES = '/user/atividades.php'
SETTINGS = '/user/settings.php'
SECURITY = '/user/account.php'


def signin(page, account, locale='pt-BR', target=HOME, expected=None):
    page.goto(BASE + '/login.php?lang=' + locale + '&redirect=' + target)
    page.locator('[name=UEmail]').fill(account['email'])
    page.locator('[name=USenha]').fill(account['password'])
    page.locator('[name=remember]').uncheck()
    page.locator('button[name=submit]').click()
    expect(page).to_have_url(BASE + (expected or target))


def anchor(container, path):
    return container.locator(f'a[href="{path}"]')


def keyboard_open(menu):
    trigger = menu.locator(':scope > summary')
    trigger.focus()
    trigger.press('Enter')
    expect(trigger).to_have_attribute('aria-expanded', 'true')
    return trigger


def check_fit(page, selector):
    menu = page.locator(selector)
    expect(menu).to_be_visible()
    assert menu.evaluate('el => { const r = el.getBoundingClientRect(); return r.x >= -1 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1 }')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1')


def check_train_flow(page, fixture):
    nav = page.locator('.planning-subnav')
    page.goto(BASE + SCHEDULE + '?id=' + fixture['schedule'] + '&view=week')
    expect(anchor(nav, SCHEDULE)).to_have_attribute('aria-current', 'page')
    expect(page.locator('[data-view=week]')).to_have_attribute('aria-pressed', 'true')
    nav.locator('a[data-schedule-all-agenda]').click()
    expect(anchor(nav, AGENDA)).to_have_attribute('aria-current', 'page')
    anchor(nav, LIBRARY + '?tab=treinos').click()
    expect(anchor(nav, LIBRARY + '?tab=treinos')).to_have_attribute('aria-current', 'page')
    page.locator('.library-heading-actions [data-new-workout-library]').click()
    expect(page.locator('[data-workout-library-modal]')).to_be_visible()
    page.locator('.library-editor-header [data-close-workout-library]').click()
    expect(page.locator('[data-workout-library-modal]')).to_be_hidden()
    page.get_by_role('link', name='Agendar treino salvo', exact=True).click()
    picker = page.locator('[data-calendar-quick-create]')
    expect(picker).to_be_visible()
    card = picker.locator(f'[data-quick-source-card="{fixture["workout"]}"]')
    card.click()
    expect(picker.locator('[data-quick-source]')).to_have_value(fixture['workout'])
    expect(page.locator('.mobile-bottom-nav')).to_be_hidden()
    picker.locator('[data-quick-date]').fill((date.today() + timedelta(days=1)).isoformat())
    with page.expect_response(lambda r: '/api/cronograma-quick-create.php' in r.url and r.request.method == 'POST') as saved:
        picker.locator('[data-quick-submit]').click()
    assert saved.value.ok and saved.value.json()['ok']
    expect(picker).to_be_hidden()
    expect(page.locator('.mobile-bottom-nav')).to_be_visible()

    page.goto(BASE + TRAINER + '?context=coach')
    expect(anchor(page.locator('.trainer-context-nav'), TRAINER + '?context=coach')).to_have_attribute('aria-current', 'page')
    anchor(page.locator('.trainer-context-nav'), TRAINER + '?context=athlete').click()
    expect(anchor(page.locator('.trainer-context-nav'), TRAINER + '?context=athlete')).to_have_attribute('aria-current', 'page')
    expect(page.locator('.mobile-bottom-nav a.is-active')).to_have_attribute('href', SCHEDULE)


def check_desktop(page, fixture):
    create = page.locator('details.global-create-menu')
    heading = keyboard_open(create)
    expect(anchor(create, ACTIVITIES + '?new=1')).to_contain_text('Registrar')
    expect(anchor(create, SCHEDULE + '?new=workout')).to_contain_text('Planejar treino')
    check_fit(page, '.global-create-content')
    anchor(create, ACTIVITIES + '?new=1').focus()
    page.keyboard.press('Escape')
    expect(heading).to_be_focused()
    expect(heading).to_have_attribute('aria-expanded', 'false')
    keyboard_open(create)
    anchor(create, SCHEDULE + '?new=workout').click()
    expect(page.locator('[data-calendar-quick-create]')).to_be_visible()
    page.goto(BASE + HOME + '?lang=pt-BR')
    training = page.locator('.main-nav details').filter(has=anchor(page, SCHEDULE))
    trigger = keyboard_open(training)
    check_fit(page, '.main-nav details[open] .nav-dropdown')
    expect(anchor(training, AGENDA)).to_have_count(int(fixture['features']))
    expect(anchor(training, TRAINER)).to_have_count(int(fixture['features']))
    trigger.press('Escape')
    tools = page.locator('.main-nav details').filter(has=anchor(page, '/user/pacer.php'))
    keyboard_open(tools)
    anchor(tools, '/user/pacer.php').click()
    expect(anchor(tools, '/user/pacer.php')).to_have_attribute('aria-current', 'page')


def check_tablet(page):
    page.set_viewport_size({'width': 768, 'height': 1024})
    page.goto(BASE + HOME + '?lang=pt-BR')
    toggle = page.locator('[data-nav-toggle]')
    toggle.focus()
    page.keyboard.press('Enter')
    expect(toggle).to_have_attribute('aria-expanded', 'true')
    tools = page.locator('.main-nav details').filter(has=anchor(page, '/user/pacer.php'))
    trigger = keyboard_open(tools)
    trigger.press('Escape')
    expect(trigger).to_be_focused()
    trigger.press('Escape')
    expect(toggle).to_be_focused()
    expect(toggle).to_have_attribute('aria-expanded', 'false')


def check_mobile(page, fixture):
    menu = page.locator('details.mobile-global-menu')
    for width, height in [(320,720), (360,800), (375,812), (390,844), (430,932), (390,480)]:
        page.set_viewport_size({'width': width, 'height': height})
        page.goto(BASE + HOME + '?lang=en')
        for theme in ('light', 'dark'):
            page.evaluate('(theme) => document.documentElement.dataset.theme = theme', theme)
            nav = page.locator('.mobile-bottom-nav')
            expect(nav.get_by_role('link')).to_have_count(5)
            account = nav.get_by_role('link', name='Account', exact=True)
            expect(account).to_be_visible()
            assert account.bounding_box()['height'] >= 44
            trigger = keyboard_open(menu)
            check_fit(page, '.mobile-global-menu-content')
            page.keyboard.press('Tab')
            assert anchor(menu, '/user/gravar-atividade.php').evaluate('el => document.activeElement === el'), page.evaluate("document.activeElement.outerHTML.slice(0, 240)")
            expect(anchor(menu, SCHEDULE + '?new=workout')).to_contain_text('Plan a workout')
            expect(anchor(menu, '/user/pacer.php')).to_contain_text('Pacer')
            expect(anchor(menu, SECURITY)).to_have_count(1)
            expect(anchor(menu, TRAINER)).to_have_count(int(fixture['features']))
            anchor(menu, SECURITY).focus()
            page.keyboard.press('Escape')
            expect(trigger).to_be_focused()
            expect(trigger).to_have_attribute('aria-expanded', 'false')
    page.set_viewport_size({'width': 390, 'height': 844})
    profile_tab = page.locator('.mobile-profile-tab')
    profile_path = profile_tab.get_attribute('href')
    with page.expect_navigation(wait_until='domcontentloaded') as profile:
        profile_tab.click()
    assert profile.value.ok and urlsplit(page.url).path == profile_path, 'A aba Conta deve carregar o perfil próprio, inclusive pela rota /u/. Confira o rewrite do servidor de QA.'
    preferences = anchor(page.locator('.profile-primary-action'), SETTINGS)
    expect(preferences).to_have_accessible_name('Preferences')
    preferences.click()
    expect(page.locator('.mobile-profile-tab')).to_have_attribute('aria-current', 'location')
    expect(page.locator('#atividade-privacidade')).to_be_attached()
    anchor(page.locator('.settings-tabs'), SECURITY).click()
    expect(anchor(page.locator('.settings-tabs'), SECURITY)).to_have_attribute('aria-current', 'page')
    expect(page.locator('.mobile-profile-tab')).to_have_attribute('aria-current', 'location')


def main():
    assert urlsplit(BASE).hostname in ('127.0.0.1','localhost','::1')
    fixture = json.loads(Path(sys.argv[1]).read_text())
    with sync_playwright() as pw:
        browser = getattr(pw, os.getenv('STRIDEBR_BROWSER_ENGINE', 'chromium')).launch()
        context = browser.new_context(viewport={'width': 1366,'height':768}, service_workers='block')
        context.route('**/*', lambda r: r.continue_() if r.request.url.startswith(BASE + '/') else r.abort())
        page = context.new_page()
        response = page.request.get(BASE + ACTIVITIES + '?new=1', max_redirects=0)
        assert response.status == 302
        assert parse_qs(urlsplit(response.headers['location']).query) == {'redirect': [ACTIVITIES + '?new=1']}
        signin(page, fixture['accounts']['user'], expected=ACTIVITIES)
        expect(page.locator('[data-activity-form]')).to_be_visible()
        page.goto(BASE + HOME + '?lang=pt-BR')
        expect(anchor(page.locator('.desktop-account-menu'), '/admin/index.php')).to_have_count(0)
        check_desktop(page, fixture)
        check_tablet(page)
        check_mobile(page, fixture)
        if fixture['features']:
            page.goto(BASE + HOME + '?lang=pt-BR')
            check_train_flow(page, fixture)
        context.close()

        page = browser.new_page(service_workers='block')
        signin(page, fixture['accounts']['admin'], target=SECURITY)
        expect(anchor(page.locator('.desktop-account-menu'), '/admin/index.php')).to_have_count(1)
        browser.close()
    print(f'OK navegação desktop, mobile, foco, PT/EN, deep link, papéis e flags ({fixture["features"]})')


if __name__ == '__main__':
    main()

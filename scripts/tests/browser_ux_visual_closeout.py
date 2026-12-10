"""Run locally with the Round 1 fixture generated using --with-scheduled-workout."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from browser_ux_navigation_round1 import AGENDA, BASE, HOME, LIBRARY, SCHEDULE, TRAINER, anchor, signin


MOBILE_SIZES = [(320, 720), (360, 800), (390, 844), (430, 932)]


def visit(page, path, locale, theme):
    join = '&' if '?' in path else '?'
    response = page.goto(f'{BASE}{path}{join}lang={locale}', wait_until='domcontentloaded')
    assert response.ok
    assert page.url.startswith(BASE + path.split('?')[0])
    page.evaluate('(theme) => document.documentElement.dataset.theme = theme', theme)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), (path, page.viewport_size)


def fully_visible(link):
    assert link.evaluate("""el => {
        const scroll = el.closest('.planning-subnav, .mobile-global-menu-scroll');
        const viewport = scroll.getBoundingClientRect();
        const box = el.getBoundingClientRect();
        const left = viewport.left + scroll.clientLeft;
        const top = viewport.top + scroll.clientTop;
        return box.left >= left - 1 && box.right <= left + scroll.clientWidth + 1 &&
            box.top >= top - 1 && box.bottom <= top + scroll.clientHeight + 1;
    }""")


def check_dock(page, path, locale, theme):
    visit(page, path, locale, theme)
    dock = page.locator('.site-header ~ .floating-utility-dock')
    timer = dock.locator('[data-open-pinned-tool="timer"]')
    launcher = dock.locator('[data-quick-tools-open]')
    expect(timer).to_be_visible()
    expect(launcher).to_be_visible()
    assert dock.evaluate("""el => el.getBoundingClientRect().bottom <=
        document.querySelector('main h1').getBoundingClientRect().top + 1""")
    assert launcher.bounding_box()['height'] >= 44
    expect(page.locator('.mobile-bottom-nav a')).to_have_count(5)


def check_planning(page, path, locale, theme):
    visit(page, path, locale, theme)
    nav = page.locator('.planning-subnav')
    active = nav.locator('[aria-current="page"]')
    expect(active).to_have_count(1)
    fully_visible(active)
    if page.viewport_size['width'] <= 720:
        assert nav.evaluate("el => getComputedStyle(el).backgroundImage !== 'none'")
    first, last = nav.locator('a').first, nav.locator('a').last
    first.focus()
    fully_visible(first)
    for index in range(1, nav.locator('a').count()):
        page.keyboard.press('Tab')
        expect(nav.locator('a').nth(index)).to_be_focused()
        fully_visible(nav.locator('a').nth(index))
    expect(last).to_be_focused()
    page.keyboard.press('Shift+Tab')
    expect(nav.locator('a').nth(nav.locator('a').count() - 2)).to_be_focused()


def check_menu(page, locale, theme):
    visit(page, HOME, locale, theme)
    menu = page.locator('.mobile-global-menu')
    trigger = menu.locator('summary')
    trigger.press('Enter')
    content = menu.locator('.mobile-global-menu-content')
    scroll = menu.locator('.mobile-global-menu-scroll')
    sign_out = menu.locator('form button')
    expect(sign_out).to_have_text('Sair' if locale == 'pt-BR' else 'Sign out')
    assert content.evaluate('el => el.getBoundingClientRect().bottom <= innerHeight')
    assert sign_out.evaluate('el => el.getBoundingClientRect().bottom <= innerHeight')
    assert scroll.evaluate('el => el.scrollHeight > el.clientHeight')
    sections = ['Criar', 'Minha conta', 'Ferramentas', 'Pessoas', 'Recursos'] if locale == 'pt-BR' else [
        'Create', 'My account', 'Tools', 'People', 'Resources'
    ]
    expect(scroll.locator('.user-menu-label')).to_have_text(sections)
    links = scroll.locator('a')
    for index in range(links.count()):
        page.keyboard.press('Tab')
        expect(links.nth(index)).to_be_focused()
        fully_visible(links.nth(index))
    page.keyboard.press('Tab')
    expect(sign_out).to_be_focused()
    page.keyboard.press('Escape')
    expect(trigger).to_be_focused()
    expect(content).to_be_hidden()


def check_profile(page, locale, theme):
    visit(page, '/user/perfil.php', locale, theme)
    actions = page.locator('.profile-primary-action')
    edit = anchor(actions, '/user/edit-profile.php')
    preferences = anchor(actions, '/user/settings.php')
    copy = actions.locator('[data-copy-profile-link]')
    options = actions.locator('summary')
    for item in (edit, preferences, copy, options):
        assert item.bounding_box()['height'] >= 44
    assert edit.bounding_box()['y'] == preferences.bounding_box()['y']
    page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {
        configurable: true, value: {writeText: async url => { window.copiedProfile = url; }}
    })""")
    copy.click()
    assert page.evaluate('window.copiedProfile') == page.url
    options.press('Enter')
    security = anchor(actions, '/user/account.php')
    expect(security).to_be_visible()
    assert security.evaluate("""el => {
        const box = el.getBoundingClientRect();
        return el.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
    }""")
    security.focus()
    page.keyboard.press('Escape')
    expect(options).to_be_focused()
    expect(security).to_be_hidden()


def check_workout_and_timer(page, fixture):
    visit(page, HOME, 'pt-BR', 'light')
    dock = page.locator('.floating-utility-dock')
    launcher = dock.locator('[data-quick-tools-open]')
    tools = page.locator('[data-quick-tools-modal]')
    launcher.press('Enter')
    expect(tools.locator('.quick-tools-close')).to_be_focused()
    expect(page.locator('.mobile-bottom-nav')).to_be_hidden()
    tools.locator('[data-quick-timer-minutes]').fill('5')
    tools.locator('[data-quick-timer-start]').click()
    page.keyboard.press('Escape')
    expect(launcher).to_be_focused()
    expect(tools).to_be_hidden()

    page.evaluate('id => window.StrideBRWorkout.start(id)', fixture['scheduledWorkout'])
    workout = page.locator('[data-workout-session-modal]')
    expect(workout).to_be_visible()
    workout.locator('.workout-session-clock button').click()
    pill = page.locator('[data-active-workout-pill]')
    expect(pill).to_be_visible()
    assert dock.bounding_box()['y'] + dock.bounding_box()['height'] < pill.bounding_box()['y']
    dock.locator('[data-open-pinned-tool="timer"]').click()
    expect(tools.locator('[data-quick-timer-start]')).to_be_disabled()
    tools.locator('.quick-tools-close').click()
    pill.locator('[data-open-workout-session]').click()
    expect(workout).to_be_visible()
    workout.locator('.workout-session-clock button').click()
    visit(page, SCHEDULE, 'pt-BR', 'light')
    expect(pill).to_be_visible()
    launcher.click()
    expect(tools.locator('[data-quick-timer-start]')).to_be_disabled()


def check_touch(browser, fixture):
    context = browser.new_context(viewport={'width': 320, 'height': 720}, has_touch=True, service_workers='block')
    context.route('**/*', lambda r: r.continue_() if r.request.url.startswith(BASE + '/') else r.abort())
    page = context.new_page()
    signin(page, fixture['accounts']['user'])
    visit(page, SCHEDULE, 'pt-BR', 'light')
    nav = page.locator('.planning-subnav')
    box = nav.bounding_box()
    session = context.new_cdp_session(page)
    y = int(box['y'] + 14)
    start = int(box['x'] + box['width'] - 36)
    session.send('Input.dispatchTouchEvent', {'type': 'touchStart', 'touchPoints': [{'x': start, 'y': y}]})
    for x in range(start - 20, start - 201, -20):
        session.send('Input.dispatchTouchEvent', {'type': 'touchMove', 'touchPoints': [{'x': x, 'y': y}]})
    session.send('Input.dispatchTouchEvent', {'type': 'touchEnd', 'touchPoints': []})
    page.wait_for_function("document.querySelector('.planning-subnav').scrollLeft > 50")
    trainer = anchor(nav, TRAINER + '?context=athlete')
    fully_visible(trainer)
    trainer.tap()
    expect(trainer).to_have_attribute('aria-current', 'page')
    context.close()


if __name__ == '__main__':
    assert urlsplit(BASE).hostname in ('127.0.0.1', 'localhost', '::1')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fixture', type=Path)
    parser.add_argument('--locale', choices=['pt-BR', 'en'], action='append')
    args = parser.parse_args()
    fixture = json.loads(args.fixture.read_text())
    assert fixture['features']
    locales = args.locale or ('pt-BR', 'en')
    engine = os.getenv('STRIDEBR_BROWSER_ENGINE', 'chromium')
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(executable_path=os.getenv('STRIDEBR_BROWSER_EXECUTABLE'))
        context = browser.new_context(service_workers='block')
        context.route('**/*', lambda r: r.continue_() if r.request.url.startswith(BASE + '/') else r.abort())
        page = context.new_page()
        signin(page, fixture['accounts']['user'])
        for locale in locales:
            for theme in ('light', 'dark'):
                for width, height in MOBILE_SIZES:
                    page.set_viewport_size({'width': width, 'height': height})
                    for path in (HOME, SCHEDULE):
                        check_dock(page, path, locale, theme)
                for width, height in [(320, 720), (390, 844), (430, 932), (768, 1024), (1366, 768)]:
                    page.set_viewport_size({'width': width, 'height': height})
                    for path in (SCHEDULE, AGENDA, LIBRARY + '?tab=treinos', TRAINER):
                        check_planning(page, path, locale, theme)
                    visit(page, '/user/onboarding.php?step=5', locale, theme)
                    step = page.locator('[data-step="5"]')
                    expect(step).to_be_visible()
                    expect(step).to_contain_text('Menu → Criar' if locale == 'pt-BR' else 'Menu → Create')
                    expect(step).to_contain_text('botão +' if locale == 'pt-BR' else '+ button')
                for width, height in [(320, 720), (390, 844), (430, 932)]:
                    page.set_viewport_size({'width': width, 'height': height})
                    check_profile(page, locale, theme)
                for width, height in [(320, 420), (390, 420)]:
                    page.set_viewport_size({'width': width, 'height': height})
                    check_menu(page, locale, theme)
        page.set_viewport_size({'width': 390, 'height': 844})
        check_workout_and_timer(page, fixture)
        context.close()
        if engine == 'chromium':
            check_touch(browser, fixture)
        browser.close()
    print(f'OK fechamento visual ({engine}, {", ".join(locales)}, claro/escuro): dock, Timer, treino ativo, navegação, perfil, menu e onboarding')

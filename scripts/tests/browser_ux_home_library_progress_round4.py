"""Exercise Home, Library and Progress against the disposable Round 4 fixture."""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from playwright.sync_api import expect, sync_playwright

from browser_dec26_web_repairs import BASE, goto, screenshot, session
from browser_ux_navigation_round1 import signin

PROGRESS = '/user/progresso.php'
LIBRARY = '/user/biblioteca.php'
COMPARE = '/user/comparar-atividades.php'
VIEWPORTS = [(320, 720), (360, 800), (375, 812), (390, 844), (430, 932),
             (768, 1024), (1024, 768), (1366, 768), (1600, 900), (1920, 1080)]


def path(url, **params):
    return url + '?' + urlencode(params)


def capture(browser, fixture, locale, width, height, theme):
    context, page = session(browser, fixture['accounts']['athlete'], locale, {'width': width, 'height': height}, theme)
    suffix = f'{locale}-{width}'
    screenshot(page, f'home-planejado-{suffix}')
    page.locator('.dashboard-week-panel').scroll_into_view_if_needed()
    screenshot(page, f'home-semana-{suffix}')
    goto(page, path(LIBRARY, tab='treinos'))
    screenshot(page, f'biblioteca-treinos-{suffix}')
    page.locator('[data-workout-library-search]').fill('resultado inexistente QA')
    screenshot(page, f'biblioteca-busca-vazia-{suffix}')
    page.locator('[data-workout-library-search]').fill('')
    page.locator('[data-schedule-library-model]').last.click()
    expect(page.locator('[data-calendar-quick-create]')).to_be_visible()
    screenshot(page, f'biblioteca-agendar-{suffix}')
    goto(page, path(LIBRARY, tab='exercicios', source='personal'))
    screenshot(page, f'biblioteca-exercicios-{suffix}')
    filters = page.locator('.exercise-library-advanced summary')
    if filters.is_visible():
        filters.click()
    screenshot(page, f'biblioteca-filtros-{suffix}')
    review = page.locator('[data-open-name-review]')
    if review.is_visible():
        review.click()
        screenshot(page, f'biblioteca-revisao-{suffix}')
    for name, sport, section in [
        ('geral', 'all', ''), ('corrida', 'corrida', ''),
        ('corrida-grafico', 'corrida', '#progress-chart-title'),
        ('corrida-marcas', 'corrida', '#progress-benchmarks-title'),
        ('forca', 'musculacao', ''), ('ciclismo', 'ciclismo', ''),
        ('atletismo', 'atletismo', ''), ('sem-registros-no-periodo', 'natacao', ''),
    ]:
        goto(page, path(PROGRESS, sport=sport, period='4w', through=fixture['today']))
        if section and page.locator(section).is_visible():
            page.locator(section).scroll_into_view_if_needed()
        screenshot(page, f'progresso-{name}-{suffix}')
    goto(page, path(COMPARE, a=fixture['runA'], b=fixture['runB']))
    screenshot(page, f'comparar-{suffix}')
    if page.locator('[data-comparison-chart]').is_visible():
        page.locator('[data-comparison-chart]').scroll_into_view_if_needed()
        screenshot(page, f'comparar-curvas-{suffix}')
    context.close()
    if width == 390:
        for role in ('empty', 'rest', 'active', 'completed', 'assigned'):
            context, page = session(browser, fixture['accounts'][role], locale, {'width': width, 'height': height}, theme)
            screenshot(page, f'home-{role}-{suffix}')
            if role == 'empty':
                goto(page, path(LIBRARY, tab='treinos'))
                screenshot(page, f'biblioteca-vazia-{suffix}')
                goto(page, PROGRESS)
                screenshot(page, f'progresso-vazio-{suffix}')
            context.close()


def parameters(url):
    return {key: value[0] for key, value in parse_qs(urlsplit(url).query).items()}


def home_journey(browser, fixture, locale, viewport, theme):
    context, page = session(browser, fixture['accounts']['athlete'], locale, viewport, theme)
    today = page.locator('[data-dashboard-today]')
    expect(today).to_have_attribute('data-dashboard-today', 'planned')
    expect(today.locator('h2')).to_have_text('Intervalado de hoje QA')
    expect(today.get_by_text('Rodagem extra QA')).to_be_visible()
    expect(today.locator('.dashboard-today-actions .dashboard-button-primary')).to_have_count(1)
    assert parameters(today.locator('.dashboard-tomorrow-context').get_attribute('href'))['date'] == fixture['tomorrow']
    expect(page.locator('.dashboard-home-rail')).to_contain_text('Prova de verão QA')
    expect(page.locator('.dashboard-home-rail')).to_contain_text('Regularidade QA')
    expect(page.locator('[data-dashboard-rail-pacer]')).to_be_visible()
    week = page.locator('.dashboard-week-panel')
    trigger = week.locator('[data-week-popover-trigger]').first
    trigger.focus()
    popover = page.locator('[data-dashboard-week-popover]')
    expect(popover).to_be_visible()
    page.keyboard.press('Escape')
    expect(popover).to_be_hidden()
    expect(trigger).to_be_focused()
    week.locator('[data-week-prev]').click()
    page.wait_for_url('**/home.php?week=-1**')
    week.locator('[data-week-next]').click()
    expect(week.locator('.is-today')).to_be_visible()
    running = page.locator('.dashboard-activity-row').filter(has_text='Corrida no parque QA')
    cycling = page.locator('.dashboard-activity-row').filter(has_text='Pedal local QA')
    lifting = page.locator('.dashboard-activity-row').filter(has_text='Força realizada QA')
    expect(cycling).to_contain_text('km/h')
    expect(cycling).not_to_contain_text('/km')
    expect(lifting).not_to_contain_text('km')
    running.press('Enter')
    expect(page.locator('[data-detail-title]:visible')).to_have_text('Corrida no parque QA')
    goto(page, '/home.php')
    page.locator('.dashboard-period-action').click()
    expect(page.locator('[data-progress-period-select]')).to_have_value('4w')
    assert parameters(page.url)['through'] == fixture['today']
    context.close()

    for role, state, title in [
        ('empty', 'free', None), ('rest', 'rest', None), ('assigned','planned','Treino recebido QA'),
        ('active','active','Sessão QA active'), ('completed','completed','Sessão QA completed'),
    ]:
        context, page = session(browser, fixture['accounts'][role], locale, viewport, theme)
        today = page.locator('[data-dashboard-today]')
        expect(today).to_have_attribute('data-dashboard-today', state)
        if title:
            expect(today.locator('h2')).to_have_text(title)
        if role == 'empty':
            expect(today.locator('a[href$="atividades.php?new=1"]')).to_be_visible()
            expect(page.locator('.dashboard-home-rail .dashboard-panel')).to_have_count(0)
        elif role == 'rest':
            expect(today.locator('.dashboard-tomorrow-context')).to_contain_text('Rodagem de amanhã QA')
        elif role == 'assigned':
            expect(today.locator('[data-dashboard-start-scheduled]')).to_be_visible()
            expect(today).to_contain_text('coach' if locale == 'en' else 'treinador')
        elif role == 'active':
            today.locator('[data-open-workout-session]').press('Enter')
            expect(page.locator('[data-workout-session-modal]')).to_be_visible()
        elif role == 'completed':
            today.locator('a[href*="view=preview"]').press('Enter')
            expect(page.locator('[data-detail-title]:visible')).to_have_text(title)
        context.close()


def library_journey(browser, fixture, locale, viewport, theme, write):
    context, page = session(browser, fixture['accounts']['athlete'], locale, viewport, theme)
    goto(page, LIBRARY)
    search = page.locator('[data-workout-library-search]')
    card = page.locator('[data-workout-library-card]').filter(has_text='Força Reutilizável QA')
    for value in ['forca', 'FOR-8', 'peitoral triceps', 'strength training' if locale == 'en' else 'musculacao']:
        search.fill(value)
        expect(page.locator('[data-workout-library-card]:visible')).to_have_count(1)
        expect(card).to_be_visible()
    search.fill('sem resultado QA')
    empty = page.locator('[data-workout-no-results]')
    expect(empty).to_be_visible()
    empty.locator('button').press('Enter')
    expect(search).to_be_focused()
    expect(page.locator('[data-workout-library-card]:visible')).to_have_count(2)
    search.fill('FOR-8')
    card.locator('[data-edit-workout-library]').press('Enter')
    editor = page.locator('[data-workout-library-modal]')
    expect(editor).to_be_visible()
    page.keyboard.press('Escape')
    expect(editor).to_be_hidden()
    card.locator('a[href*="exerciciostreinomodelo.php"]').click()
    page.wait_for_url('**/exerciciostreinomodelo.php?**')
    assert parameters(parameters(page.url)['return_to'])['workout_q'] == 'FOR-8'
    page.locator('a[href*="biblioteca.php"]').filter(has_text=re.compile('Back|Voltar')).last.click()
    expect(search).to_have_value('FOR-8')
    card.locator('[data-schedule-library-model]').click()
    modal = page.locator('[data-calendar-quick-create]')
    expect(modal.locator('[data-quick-source]')).to_have_value(fixture['workout'])
    modal.locator('[data-quick-date]').fill(fixture['tomorrow'])
    if write:
        modal.locator('[data-quick-submit]').click()
        confirmation = page.locator('[data-quick-confirmation]')
        expect(confirmation).to_contain_text('Força Reutilizável QA')
        confirmation.locator('[data-quick-return-library]').click()
    else:
        modal.locator('header [data-close-quick-create]').click()
    expect(search).to_have_value('FOR-8')
    page.locator('[data-library-tab=exercicios]').click()
    form = page.locator('[data-exercise-library-filters]')
    form.locator('[name=q]').fill('Peitoral Lunar')
    form.locator('[name=source]').select_option('personal')
    form.locator('button[type=submit]').first.click()
    page.wait_for_url('**/biblioteca.php?**q=Peitoral+Lunar**', wait_until='load')
    result = page.locator('[data-exercise-detail]')
    expect(result).to_have_count(1)
    expect(result).to_contain_text('Supino QA pessoal')
    expect(page.locator('.exercise-library-filter-chip')).to_have_count(1)
    result.press('Enter')
    detail = page.locator('[data-exercise-detail-dialog]')
    expect(detail).to_be_visible()
    expect(detail).to_contain_text('Peitoral Lunar')
    page.keyboard.press('Escape')
    expect(detail).to_be_hidden()
    review = page.locator('[data-open-name-review]')
    review.click()
    expect(page.locator('[data-name-review-dialog]')).to_be_visible()
    expect(page.locator('[data-name-review-item]').first.locator('dd')).to_have_count(2)
    page.keyboard.press('Escape')
    expect(review).to_be_focused()
    form.locator('summary').press('Enter')
    form.locator('[name=tracking]').select_option('duration')
    form.locator('.exercise-library-advanced button').click()
    expect(page.locator('.workout-library-empty:visible')).to_be_visible()
    expect(page.locator('.exercise-library-filter-chip')).to_have_count(2)
    goto(page, path(LIBRARY, tab='exercicios', source='global', q='Supino'))
    expect(page.locator('[data-library-type=system]').first).to_be_visible()
    context.close()


def progress_journey(browser, fixture, locale, viewport, theme):
    context, page = session(browser, fixture['accounts']['athlete'], locale, viewport, theme)
    goto(page, path(PROGRESS, sport='all', period='4w', through=fixture['today']))
    expect(page.locator('#progress-period-reading-title')).to_be_visible()
    expect(page.locator('.progress-consistency-band li.is-active').first).to_be_visible()
    overview = page.locator('.progress-sport-list a[href*="sport=corrida"]').first
    overview.press('Enter')
    expect(page.locator('.progress-context-line')).to_contain_text('Running' if locale == 'en' else 'Corrida')
    assert parameters(page.url)['through'] == fixture['today']
    chart = page.locator('section[aria-labelledby=progress-chart-title]')
    expect(chart.locator('.progress-bar-hit.is-missing').first).to_be_visible()
    expect(chart.locator('.progress-bar-hit.is-missing .progress-bar')).to_have_count(0)
    chart.locator('.progress-chart-values summary').press('Enter')
    expect(chart.locator('.progress-chart-values dd').filter(has_text='No data recorded' if locale == 'en' else 'Sem registro').first).to_be_visible()
    point = chart.locator('[data-progress-tooltip]:not(.is-missing)').first
    point.focus()
    expect(page.locator('[data-progress-tooltip-popover]')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.locator('[data-progress-tooltip-popover]')).to_be_hidden()
    marks = page.locator('.progress-context-actions a[href="#progress-benchmarks-title"]')
    marks.press('Enter')
    expect(page.locator('#progress-benchmarks-title')).to_be_in_viewport()
    expect(page.locator('.progress-distance-tests')).to_contain_text('26:00')
    history = page.locator('.progress-context-actions a[href^="/user/atividades.php"]')
    assert parameters(history.get_attribute('href'))['to'] == fixture['today']
    history.click()
    expect(page.locator('[data-history-row]').filter(has_text='Corrida no parque QA')).to_be_visible()
    page.go_back(wait_until='domcontentloaded')
    compare = page.locator('.progress-context-actions a[href*="comparar-atividades"]')
    compare.press('Enter')
    expect(page.locator('.compare-form select[name=a]')).to_have_value(fixture['runA'])
    expect(page.locator('.compare-form select[name=b]')).to_have_value(fixture['runB'])
    expect(page.locator('.compare-table thead').first).to_be_visible()
    picker = page.locator('[data-comparison-metrics]')
    picker.get_by_role('button', name='Heart rate' if locale == 'en' else 'Frequência cardíaca').press('Enter')
    expect(page.locator('[data-comparison-chart] polyline.series-a')).to_have_count(2)
    expect(page.locator('[data-comparison-chart] .series-b')).to_have_count(0)
    expect(page.locator('[data-comparison-values]')).to_contain_text('No data recorded' if locale == 'en' else 'Sem registro')
    page.locator('.product-page-header a[href*="/user/progresso.php"]').click()
    page.wait_for_load_state('domcontentloaded')
    expect(page.locator('[data-progress-period-select]')).to_have_value('4w')
    assert parameters(page.url)['through'] == fixture['today']
    page.locator('[data-progress-period-select]').select_option('all')
    page.wait_for_url(lambda url: parameters(url).get('period') == 'all')
    expect(page.locator('[data-progress-period-select]')).to_have_value('all')
    expect(page.locator('.progress-period-reading')).to_have_count(0)
    assert parameters(page.url)['sport'] == 'corrida'
    goto(page, path(COMPARE, a=fixture['runA'], b=fixture['private']))
    expect(page.locator('[role=alert]')).to_contain_text('unavailable' if locale == 'en' else 'indisponível')
    expect(page.locator('.compare-head')).to_have_count(0)
    goto(page, path(PROGRESS, sport='musculacao', period='4w', through=fixture['today']))
    expect(page.locator('.progress-strength-exercise-list')).to_contain_text('Supino QA pessoal')
    goto(page, path(PROGRESS, sport='ciclismo', period='4w', through=fixture['today']))
    expect(page.locator('.progress-kpi-strip').first).to_contain_text('24')
    expect(page.locator('section[aria-labelledby=progress-chart-title]')).to_contain_text('Few data points' if locale == 'en' else 'Poucos pontos')
    goto(page, path(PROGRESS, sport='natacao', period='4w', through=fixture['today']))
    expect(page.locator('.progress-empty')).to_be_visible()
    expect(page.locator('.progress-summary-section')).to_have_count(0)
    goto(page, path(PROGRESS, sport='atletismo', period='4w', through=fixture['today']))
    expect(page.locator('#progress-athletics-marks-title')).to_be_visible()
    expect(page.locator('.progress-benchmarks-section')).to_contain_text('11.72' if locale == 'en' else '11,72')
    expect(page.locator('.progress-benchmarks-section')).to_contain_text('Season best (SB)' if locale == 'en' else 'Melhor marca da temporada (SB)')
    goto(page, path(PROGRESS, sport='caminhada', period='4w', through=fixture['today']))
    expect(page.locator('.progress-kpi-strip').first).to_contain_text('Walks' if locale == 'en' else 'Caminhadas')
    context.close()


def responsive(browser, fixture):
    context, page = session(browser, fixture['accounts']['athlete'], 'en', {'width':390,'height':844}, 'dark')
    for route in ['/home.php', path(LIBRARY,tab='treinos'), path(LIBRARY,tab='exercicios'),
                  path(PROGRESS,sport='corrida',period='4w'), path(COMPARE,a=fixture['runA'],b=fixture['runB'])]:
        goto(page, route)
        for width, height in VIEWPORTS:
            page.set_viewport_size({'width':width, 'height':height})
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), (route,width)
    context.close()
    context = browser.new_context(locale='pt-BR', viewport={'width':390,'height':844}, has_touch=True, is_mobile=True, service_workers='block')
    context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(BASE + '/') else route.abort())
    page = context.new_page()
    signin(page, fixture['accounts']['athlete'])
    page.wait_for_load_state('domcontentloaded')
    page.locator('[data-week-popover-trigger]').first.tap()
    expect(page.locator('[data-dashboard-week-popover]')).to_be_visible()
    goto(page, path(PROGRESS, sport='corrida', period='4w'))
    page.locator('[data-progress-tooltip]:not(.is-missing)').first.tap()
    expect(page.locator('[data-progress-tooltip-popover]')).to_be_visible()
    context.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('fixture', type=Path)
    parser.add_argument('--capture', action='store_true')
    parser.add_argument('--only', choices=['home','library','progress','responsive'])
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    assert urlsplit(BASE).hostname in ('127.0.0.1', 'localhost', '::1')
    fixture = json.loads(args.fixture.read_text())
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        if args.capture:
            for config in [('pt-BR', 1600, 900, 'light'), ('en', 390, 844, 'dark')]:
                capture(browser, fixture, *config)
            print('PASS screenshots do fixture QA')
        else:
            for locale, viewport, theme in [('pt-BR', {'width':1600,'height':900}, 'light'), ('en', {'width':390,'height':844}, 'dark')]:
                for name in ['home','library','progress']:
                    if args.only not in (None, name):
                        continue
                    if name == 'home':
                        home_journey(browser, fixture, locale, viewport, theme)
                    elif name == 'library':
                        library_journey(browser, fixture, locale, viewport, theme, args.write and locale == 'pt-BR')
                    else:
                        progress_journey(browser, fixture, locale, viewport, theme)
                    print(f'PASS {name} {locale} ({viewport["width"]} px, {theme})', flush=True)
            if args.only in (None, 'responsive'):
                responsive(browser, fixture)
                print('PASS 10 viewports × 5 superfícies', flush=True)
        browser.close()


if __name__ == '__main__':
    main()

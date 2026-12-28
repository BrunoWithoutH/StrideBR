"""Run against local QA with the JSON from fixture_dec26_web_repairs.php."""
import argparse
import json
import os
import re
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from playwright.sync_api import expect, sync_playwright

BASE = os.environ.get('STRIDEBR_BROWSER_URL', 'http://127.0.0.1:18126').rstrip('/')
ARTIFACTS = os.environ.get('STRIDEBR_BROWSER_ARTIFACTS')
ACTIVITIES = '/user/atividades.php'
PROGRESS = '/user/progresso.php'
COMPETITIONS = '/user/competicoes.php'
ZONES = '/user/zonas.php'


def goto(page, path):
    response = page.goto(BASE + path, wait_until='domcontentloaded')
    assert response and response.ok, (path, response.status if response else None)


def screenshot(page, name):
    if ARTIFACTS:
        folder = Path(ARTIFACTS)
        folder.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=folder / f'{name}.png', animations='disabled')


def session(browser, account, locale, viewport, theme, mode=None):
    context = browser.new_context(locale=locale, viewport=viewport, timezone_id='America/Sao_Paulo', service_workers='block')
    context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(BASE + '/') else route.abort())
    context.add_cookies([{'name': 'stridebr_theme', 'value': theme, 'url': BASE}])
    page = context.new_page()
    page.set_default_timeout(10000)
    goto(page, '/login.php?lang=' + (mode or locale))
    page.locator('[name=UEmail]').fill(account['email'])
    page.locator('[name=USenha]').fill(account['password'])
    page.locator('[name=submit]').click()
    page.wait_for_url('**/home.php')
    expect(page.locator('html')).to_have_attribute('lang', locale)
    return context, page


def progress(page, fixture, locale, keyboard):
    goto(page, PROGRESS)
    default_period = page.locator('[data-progress-period-select]').input_value()
    goto(page, '/home.php')
    home = page.locator('.dashboard-period-strip-stats strong')
    expect(home).to_have_count(4)
    values = [x.strip() for x in home.all_text_contents()]
    assert values[:3] == ['2', '9,0' if locale == 'pt-BR' else '9.0', '3'], values
    assert re.fullmatch(r'50\s*min', values[3]), values
    menu = page.locator('a[href="/user/progresso.php"]').first
    assert urlsplit(menu.get_attribute('href')).query == ''
    link = page.locator('.dashboard-period-action')
    assert parse_qs(urlsplit(link.get_attribute('href')).query) == {'period': ['4w'], 'sport': ['all'], 'through': [fixture['last']]}
    link.press('Enter') if keyboard else link.click()
    page.wait_for_url('**/user/progresso.php?**')
    expect(page.locator('[data-progress-period-select]')).to_have_value('4w')
    overview = page.locator('.progress-context-line')
    expect(overview).to_contain_text('Visão geral' if locale == 'pt-BR' else 'Overview')
    if locale == 'pt-BR':
        expect(overview).to_contain_text(fixture['startLabel'])
        expect(overview).to_contain_text(fixture['endLabel'])
    totals = page.locator('.progress-kpi-strip').first.locator('strong')
    expect(totals.nth(0)).to_have_text(values[0])
    expect(totals.nth(1)).to_have_text(values[2])
    expect(totals.nth(2)).to_contain_text('50')
    expect(page.locator('.progress-sport-values').filter(has_text='9,0 km' if locale == 'pt-BR' else '9.0 km')).to_be_visible()
    screenshot(page, f'01-progresso-{locale}')
    goto(page, PROGRESS)
    expect(page.locator('[data-progress-period-select]')).to_have_value(default_period)
    goto(page, '/home.php')
    link.click()
    expect(page.locator('[data-progress-period-select]')).to_have_value('4w')
    page.locator('[data-progress-period-select]').select_option('12w')
    expect(page.locator('[data-progress-period-select]')).to_have_value('12w')
    expect(page.locator('.progress-sport-values').filter(has_text=re.compile(r'4[59] km'))).to_be_visible()
    expect(totals.nth(1)).to_have_text(re.compile(r'^[34]$'))
    assert 'through' not in parse_qs(urlsplit(page.url).query)


def verify_preview(page, identifier, title):
    expect(page.locator('[data-detail-title]:visible')).to_have_text(title)
    expect(page.locator('[data-activity-detail-view]')).to_be_hidden()
    row = page.locator(f'[data-history-row][data-activity-id="{identifier}"]')
    expect(row.locator('button[data-open-activity-detail]')).to_have_attribute('aria-current', 'true')
    return row


def equipment(page, fixture, locale, keyboard, role):
    identifier = fixture[role + '_activity']
    name = 'Tênis arquivado' if role == 'archived' else 'Tênis ativo'
    title = f'QA Atividade do {name.lower()}'
    goto(page, '/user/equipamentos.php')
    row_selector = '.equipment-row.is-archived' if role == 'archived' else '.equipment-row:not(.is-archived)'
    equipment_link = page.locator(row_selector).locator(f'a[href="/user/equipamentos.php?view={fixture["equipment"][role]}"]')
    equipment_link.press('Enter') if keyboard else equipment_link.click()
    page.locator('[name=eq_q]').fill('QA Atividade')
    page.locator('.equipment-history-filters button[type=submit]').click()
    link = page.locator('.equipment-history-v2 a').filter(has_text=title)
    expect(link).to_be_visible()
    original = page.locator('.equipment-detail-metrics').inner_text()
    link.press('Enter') if keyboard else link.click()
    page.wait_for_url('**/user/atividades.php?**')
    row = verify_preview(page, identifier, title)
    assert parse_qs(urlsplit(page.url).query)['activity'] == [identifier]
    screenshot(page, f'02-equipamento-{role}-{locale}')
    if role == 'archived':
        expect(row).to_have_attribute('data-history-linked-row', '')
        if keyboard:
            page.keyboard.press('Escape')
            expect(page.locator('[data-activity-detail-drawer]')).to_be_hidden()
        page.locator('[data-history-load-more]').click()
        expect(row).to_be_visible()
        expect(row).not_to_have_attribute('data-history-linked-row', '')
        expect(row).to_have_count(1)
        if keyboard:
            row.locator('[data-open-activity-detail]').press('Enter')
        verify_preview(page, identifier, title)
    page.go_back(wait_until='domcontentloaded')
    expect(page.locator('.equipment-detail-metrics')).to_be_visible()
    assert page.locator('.equipment-detail-metrics').inner_text() == original
    assert parse_qs(urlsplit(page.url).query)['eq_q'] == ['QA Atividade']
    goto(page, ACTIVITIES + '?' + urlencode({'activity': identifier, 'q': 'QA sem correspondência'}))
    expect(verify_preview(page, identifier, title)).to_have_attribute('data-history-linked-row', '')
    page.keyboard.press('Escape')
    expect(page.locator('[data-activity-detail-drawer]')).to_be_hidden()
    expect(page.locator('[data-history-empty]')).to_be_visible()
    assert parse_qs(urlsplit(page.url).query) == {'q': ['QA sem correspondência']}
    for invalid in ('inexistente-qa', fixture['private_activity']):
        with page.expect_response(lambda response: '/api/atividade-detalhe.php?' in response.url) as result:
            goto(page, ACTIVITIES + '?' + urlencode({'activity': invalid}))
        assert result.value.status == 404
        expect(page.locator('[data-activity-list]')).not_to_contain_text('QA Registro privado de outro atleta')
        expect(page.locator('[data-history-linked-row]')).to_have_count(0)
        expect(page.locator('[data-activity-detail-view]')).to_be_hidden()
    goto(page, '/home.php')
    home = page.locator('.dashboard-activity-row').first
    href = home.get_attribute('href')
    selected = parse_qs(urlsplit(href).query)['highlight'][0]
    home.press('Enter') if keyboard else home.click()
    expect(page.locator(f'[data-history-row][data-activity-id="{selected}"]')).to_have_class(re.compile(r'\bis-highlighted\b'))


def workout(page, fixture, locale, keyboard):
    library = '/user/biblioteca.php?tab=treinos'
    goto(page, library)
    card = page.locator('[data-workout-library-card]').filter(has_text='Prescrições QA')
    editor_path = '/user/exerciciostreinomodelo.php?' + urlencode({'idtreino_modelo': fixture['workout'], 'return_to': library})
    editor = card.locator('a[href*="exerciciostreinomodelo.php"]')
    if editor.count():
        editor.click()
    else:
        goto(page, editor_path)
    cards = page.locator('[data-wb-list] [data-wb-card]')
    expect(cards).to_have_count(4)
    rest = 'de descanso' if locale == 'pt-BR' else 'rest'
    strength = f'3 × 10 reps · {"12,5" if locale == "pt-BR" else "12.5"} kg · 60 s {rest}'
    expect(cards.nth(0).locator('[data-wb-summary]')).to_have_text(strength)
    expect(cards.nth(1).locator('[data-wb-summary]')).to_have_text(f'1 min 30 s · {"1,5" if locale == "pt-BR" else "1.5"} km · 0 s {rest}')
    expect(cards.nth(2).locator('[data-wb-summary]')).to_have_text(f'2 {"blocos" if locale == "pt-BR" else "blocks"} · 3+2 · 20 kg · 10 s intra · 90 s {rest}')
    expect(cards.nth(3).locator('[data-wb-summary]')).to_contain_text(f'40×10 → 30×AMRAP · 120 s {rest}')
    assert cards.nth(2).locator('[data-wb-summary]').evaluate('el => el.scrollWidth <= el.clientWidth + 1')
    screenshot(page, f'03-biblioteca-{locale}')
    toggle = cards.nth(0).locator('[data-wb-toggle]')
    toggle.press('Enter') if keyboard else toggle.click()
    panel = cards.nth(0).locator('[data-wb-method-panel="standard"]')
    expect(panel.locator('input[name$="[load][value]"]')).to_have_value('12.5')
    expect(panel.locator('input[name$="[duration][value]"]')).to_have_value('')
    expect(panel.locator('[data-wb-distance-value]')).to_have_value('')
    expect(panel.locator('input[name$="[rest_after_s]"]')).to_have_value('60')
    page.locator('form[data-workout-builder] button[type=submit]:visible').last.click()
    page.wait_for_url('**/user/biblioteca.php?tab=treinos')
    goto(page, editor_path)
    expect(cards.nth(0).locator('[data-wb-summary]')).to_have_text(strength)
    expect(cards.nth(1).locator('[data-wb-summary]')).to_contain_text(f'0 s {rest}')
    expect(cards.nth(2).locator('[data-wb-summary]')).to_contain_text(f'90 s {rest}')
    expect(cards.nth(3).locator('[data-wb-summary]')).to_contain_text(f'40×10 → 30×AMRAP · 120 s {rest}')
    goto(page, library)
    card.locator('[data-schedule-library-model]').click()
    schedule = page.locator('[data-calendar-quick-create]')
    expect(schedule).to_be_visible()
    expect(schedule.locator('[data-quick-source]')).to_have_value(fixture['workout'])
    schedule.locator('header [data-close-quick-create]').click()
    expect(schedule).to_be_hidden()


def zone_fields(form, bounds):
    rows = form.locator('[data-zone-rows] [data-zone-row]')
    expect(rows).to_have_count(len(bounds) - 1)
    for index in range(len(bounds) - 1):
        for side, value in zip(('min', 'max'), bounds[index:index + 2]):
            rows.nth(index).locator(f'[data-zone-bound={side}]').fill(value)
    return rows


def zones(page, locale, keyboard):
    goto(page, ZONES)
    en = locale == 'en'
    help_button = page.locator('[data-zones-page-help]')
    help_button.press('Enter') if keyboard else help_button.click()
    dialog = page.locator('[data-zones-help-dialog]')
    expect(dialog).to_be_visible()
    page.keyboard.press('Escape')
    expect(dialog).to_be_hidden()
    expect(help_button).to_be_focused()
    form = page.locator('[data-zone-form]')
    add = form.locator('[data-zone-add]')
    add.press('Enter') if keyboard else add.click()
    rows = form.locator('[data-zone-rows] [data-zone-row]')
    expect(rows).to_have_count(6)
    expect(rows.last.locator('input[name$="[code]"]')).to_be_focused()
    expect(rows.last.locator('input[name$="[code]"]')).to_have_accessible_name('Zone code' if en else 'Código da zona')
    rows.last.locator('[data-zone-remove]').press('Enter')
    expect(rows).to_have_count(5)
    expect(rows.last.locator('[data-zone-remove]')).to_be_focused()
    form.locator('[name=sport]').select_option(label='Road running' if en else 'Corrida de rua')
    name = 'Faixas personalizadas QA ' + locale
    form.locator('[name=name]').fill(name)
    form.locator('[name=is_default]').check()
    add.click()
    zone_fields(form, ['', '110', '130', '150', '170', '185', ''])
    rows.first.locator('input[name$="[label]"]').fill('Zona pessoal')
    rows.nth(1).locator('[data-zone-bound=min]').fill('111')
    form.locator('button[type=submit]').click()
    expect(page.locator('.zones-error')).to_contain_text('no gaps or overlaps' if en else 'sem intervalos ou sobreposição')
    expect(rows.nth(1).locator('[data-zone-bound=min]')).to_have_value('111')
    rows.nth(1).locator('[data-zone-bound=min]').fill('110')
    form.locator('[name=name]').press('Enter')
    profile = page.locator('.zones-profile-card').filter(has_text=name)
    expect(profile).to_be_visible()
    expect(profile).to_contain_text('Road running' if en else 'Corrida de rua')
    profile.locator('a').click()
    profile_id = form.locator('[name=idprofile]').input_value()
    expect(rows.first.locator('input[name$="[label]"]')).to_have_value('Zona pessoal')
    expect(rows).to_have_count(6)
    expect(rows.last.locator('[data-zone-bound=min]')).to_have_value('185')
    rows.last.locator('[data-zone-remove]').click()
    rows.last.locator('[data-zone-bound=max]').fill('')
    form.locator('[name=name]').fill(name + ' editado')
    form.locator('button[type=submit]').click()
    profile.locator('a').click()
    expect(form.locator('[name=idprofile]')).to_have_value(profile_id)
    expect(form.locator('[name=name]')).to_have_value(name + ' editado')
    expect(rows).to_have_count(5)
    form.locator('[name=name]').fill('Rascunho descartado')
    form.get_by_role('link', name='Cancel' if en else 'Cancelar').click()
    expect(profile).to_contain_text(name + ' editado')

    form.locator('[name=profile_type]').select_option('pace')
    expect(form.locator('[data-zone-unit]')).to_have_text('mm:ss/km')
    pace = 'Perfil pace QA ' + locale
    form.locator('[name=name]').fill(pace)
    zone_fields(form, ['', '4:00', '5:00', '6:00', '7:00', ''])
    form.locator('button[type=submit]').click()
    pace_card = page.locator('.zones-profile-card').filter(has_text=pace)
    pace_card.locator('a').click()
    expect(form.locator('[name=profile_type]')).to_have_value('pace')
    expect(rows.nth(2).locator('[data-zone-bound=min]')).to_have_value('5:00')
    form.locator('[name=profile_type]').scroll_into_view_if_needed()
    screenshot(page, f'04-zonas-{locale}')
    page.once('dialog', lambda prompt: prompt.dismiss())
    pace_card.get_by_role('button', name='Delete' if en else 'Excluir').click()
    expect(pace_card).to_be_visible()


def competitions(page, locale, keyboard):
    en = locale == 'en'
    goto(page, '/home.php')
    page.locator('.dashboard-competition-rail a[href="/user/competicoes.php"]').click()
    page.locator('main a[href="/user/competicoes.php?new=1"]').first.click()
    form = page.locator('.competition-form')
    name_input = form.locator('[name=nome]')
    save = form.locator('button[type=submit]')
    save.click()
    expect(name_input).to_be_focused()
    name = 'Corrida das Luas QA ' + locale
    name_input.fill(name)
    form.locator('[name=status]').select_option('planejada')
    details = form.locator('details > summary')
    details.press('Enter') if keyboard else details.click()
    for phrase in (
        ('Participation', 'Official website', 'Result', 'Time', 'Distance', 'Overall position',
         'Category position', 'Category', 'Medal', 'Result notes') if en else
        ('Participação', 'Site oficial', 'Resultado', 'Tempo', 'Distância', 'Posição geral',
         'Posição na categoria', 'Categoria', 'Medalha', 'Observações do resultado')
    ):
        assert phrase in form.inner_text(), phrase
    participation = form.locator('[name=participacao_status]')
    for value in ('interessado', 'inscrito', 'participou', 'cancelou'):
        expect(participation.locator(f'option[value={value}]')).to_have_count(1)
    form.locator('[name=idmodalidade_principal]').select_option(label='Road running' if en else 'Corrida de rua')
    participation.evaluate("field => field.add(new Option('QA inválido', 'qa-invalid', true, true))")
    save.click()
    expect(page.get_by_role('alert')).to_contain_text('Invalid participation status' if en else 'Estado de participação inválido')
    expect(name_input).to_have_value(name)
    participation.select_option('inscrito')
    distance = form.locator('[name=resultado_distancia_m]')
    distance.fill('0')
    form.evaluate('form => { form.noValidate = true; form.requestSubmit() }')
    expect(page.get_by_role('alert')).to_contain_text('greater than zero' if en else 'maior que zero')
    expect(name_input).to_have_value(name)
    distance.fill('')
    save.click()
    page.wait_for_url('**/user/competicoes.php?id=*')
    original = page.url
    expect(page.locator('.competition-detail')).to_contain_text('Registered' if en else 'Inscrito')
    prep = page.locator('.competition-prep-actions a')
    expect(prep.nth(0)).to_have_text('Training' if en else 'Treinos')
    expect(prep.nth(1)).to_have_text('Pacer')
    expect(prep.nth(2)).to_have_attribute('href', '/user/metas.php')
    for link in prep.all():
        response = page.request.get(BASE + link.get_attribute('href'))
        assert response.ok
    page.locator('.competition-detail-actions a').click()
    form.locator('[name=status]').select_option('realizada')
    participation.select_option('participou')
    form.locator('[name=resultado_tempo]').fill('52:10')
    distance.fill('9250')
    form.locator('[name=resultado_posicao_geral]').fill('14')
    form.locator('[name=resultado_posicao_categoria]').fill('2')
    form.locator('[name=resultado_categoria]').fill('Categoria pessoal QA')
    form.locator('[name=resultado_medalha]').fill('Medalha pessoal QA')
    form.locator('[name=resultado_observacoes]').fill('Observação pessoal QA')
    form.locator('[name=url_oficial]').fill('https://example.invalid/competicao')
    save.press('Enter') if keyboard else save.click()
    page.wait_for_url(original)
    result = page.locator('.competition-result-summary')
    expect(result).to_contain_text('52:10')
    expect(result).to_contain_text('9.25 km' if en else '9,25 km')
    expect(result).to_contain_text('Observação pessoal QA')
    expect(page.locator('.competition-detail')).to_contain_text('Participated' if en else 'Participou')
    assert page.locator('.competitions-page-head .primary-button').evaluate('el => el.getBoundingClientRect().right <= innerWidth')
    screenshot(page, f'05-competicoes-{locale}')
    page.locator('.competition-detail-actions a').click()
    expect(distance).to_have_value(re.compile(r'^9250(?:\.0+)?$'))
    expect(form.locator('[name=resultado_tempo]')).to_have_value('52:10')
    expect(participation).to_have_value('participou')
    expect(form.locator('[name=resultado_categoria]')).to_have_value('Categoria pessoal QA')
    form.locator('[name=resultado_categoria]').fill('Cancelado QA')
    form.get_by_role('link', name='Cancel' if en else 'Cancelar').click()
    goto(page, urlsplit(original).path + '?' + urlsplit(original).query)
    expect(result).to_contain_text('Categoria pessoal QA')
    expect(result).not_to_contain_text('Cancelado QA')
    page.once('dialog', lambda prompt: prompt.dismiss())
    page.locator('.competition-delete button').click()
    expect(result).to_be_visible()


def locale_surfaces(page, locale):
    en = locale == 'en'
    goto(page, ZONES)
    expect(page.locator('[data-zone-add]')).to_have_text('Add zone' if en else 'Adicionar zona')
    expect(page.locator('[data-zone-form] [name=sport] option', has_text='Road running' if en else 'Corrida de rua')).to_have_count(1)
    goto(page, COMPETITIONS + '?new=1')
    expect(page.locator('.competition-form-more > summary')).to_have_text('Optional details' if en else 'Detalhes opcionais')
    expect(page.locator('[name=participacao_status] option[value=inscrito]')).to_have_text('Registered' if en else 'Inscrito')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('fixture', type=Path)
    parser.add_argument('--only', choices=['progress', 'equipment', 'workout', 'zones', 'competitions', 'locale'])
    parser.add_argument('--locale', choices=['pt-BR', 'en'])
    args = parser.parse_args()
    assert urlsplit(BASE).hostname in ('127.0.0.1', 'localhost', '::1')
    fixture = json.loads(args.fixture.read_text())
    with sync_playwright() as driver:
        browser = driver.chromium.launch()
        for locale, viewport, theme in (
            ('pt-BR', {'width': 1366, 'height': 768}, 'light'),
            ('en', {'width': 390, 'height': 844}, 'dark'),
        ):
            if args.locale and args.locale != locale:
                continue
            keyboard = viewport['width'] == 390
            if args.only in (None, 'progress'):
                context, page = session(browser, fixture['accounts']['progress'], locale, viewport, theme)
                progress(page, fixture, locale, keyboard)
                context.close()
                print(f'PASS Progress {locale}', flush=True)
            sections = (
                ('equipment', lambda page: equipment(page, fixture, locale, keyboard, 'archived' if keyboard else 'active')),
                ('workout', lambda page: workout(page, fixture, locale, keyboard)),
                ('zones', lambda page: zones(page, locale, keyboard)),
                ('competitions', lambda page: competitions(page, locale, keyboard)),
            )
            for section, run in sections:
                if args.only is not None and args.only != section:
                    continue
                mode = 'auto' if keyboard and section in ('zones', 'competitions') else locale
                context, page = session(browser, fixture['accounts']['athlete'], locale, viewport, theme, mode)
                run(page)
                if section == 'equipment' and not keyboard:
                    equipment(page, fixture, locale, keyboard, 'archived')
                context.close()
                print(f'PASS {section} {locale} ({mode}, {theme}, {viewport["width"]} px)', flush=True)
            if args.only in (None, 'locale'):
                mode = locale if keyboard else 'auto'
                context, page = session(browser, fixture['accounts']['athlete'], locale, viewport, theme, mode)
                locale_surfaces(page, locale)
                context.close()
                print(f'PASS locale {locale} ({mode})', flush=True)
        browser.close()


if __name__ == '__main__':
    main()

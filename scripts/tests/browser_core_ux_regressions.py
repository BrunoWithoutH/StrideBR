"""Run against the local stridebr_five_test app, passing the PHP fixture's JSON file."""

import csv
import io
import json
import os
import re
import sys
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from playwright.sync_api import expect, sync_playwright


BASE = os.environ.get('STRIDEBR_BROWSER_URL', 'http://localhost:8080').rstrip('/')
SCHEDULE = '/user/cronogramatreinos.php'
PROGRESS = '/user/progresso.php'


def download_bytes(page, selector):
    link = page.locator(selector)
    if not link.is_visible():
        link.locator('xpath=ancestor::details[1]').locator('summary').click()
    with page.expect_download() as receipt:
        link.click()
    return receipt.value.path().read_bytes()


def schedule_roundtrip(page, schedule):
    page.goto(BASE + SCHEDULE + '?' + urlencode({'id': schedule, 'lang': 'en'}))
    raw = download_bytes(page, 'a[href*="export=json"]')
    original = json.loads(raw)
    assert original['format'] == 'stridebr-schedule' and original['version'] == 2
    csv_before = download_bytes(page, 'a[href*="export=csv"]')
    close_menu = page.locator('.schedule-actions-content [data-close-schedule-actions]:visible')
    if close_menu.count():
        close_menu.click()
    page.locator('[data-open-schedule-create]').first.click()
    page.locator('[data-schedule-create-mode=import]').click()
    upload = page.locator('[data-schedule-import-file]')
    submit = page.locator('[data-schedule-import-submit]')
    upload.set_input_files({'name': 'invalid.stridebr.json', 'mimeType': 'application/json', 'buffer': b'{invalid'})
    expect(page.locator('[data-schedule-import-error]')).to_have_text('Could not read this StrideBR file.')
    expect(submit).to_be_disabled()
    unsupported = json.dumps({**original, 'version': 999}).encode()
    upload.set_input_files({'name': 'unsupported.stridebr.json', 'mimeType': 'application/json', 'buffer': unsupported})
    expect(page.locator('[data-schedule-import-error]')).to_have_text('Could not read this StrideBR file.')
    expect(submit).to_be_disabled()
    upload.set_input_files({'name': 'original.stridebr.json', 'mimeType': 'application/json', 'buffer': raw})
    expect(page.locator('[data-import-preview-name]')).to_have_text('Cronograma privado QA')
    expect(page.locator('[data-import-preview-workouts]')).to_have_text('1')
    expect(page.locator('[data-import-preview-exercises]')).to_have_text('1')
    expect(submit).to_be_enabled()
    submit.click()
    expect(page).to_have_url(re.compile(r'/user/cronogramatreinos\.php\?id=(?!' + re.escape(schedule) + r'(?:&|$))[^&]+$'))

    copied = json.loads(download_bytes(page, 'a[href*="export=json"]'))
    source, restored = original['treinos'][0], copied['treinos'][0]
    for key in ('titulo', 'dia_semana', 'hora_inicio', 'hora_fim', 'vigencia_inicio', 'vigencia_fim'):
        assert restored[key] == source[key], (key, source[key], restored[key])
    for key in ('nome_snapshot', 'series', 'repeticoes', 'carga', 'descanso'):
        assert restored['exercicios'][0][key] == source['exercicios'][0][key], key
    exercise = restored['exercicios'][0]
    assert int(exercise['series']) == 3 and str(exercise['repeticoes']) == '10'
    assert '12.5' in str(exercise['carga']).replace(',', '.') and '60' in str(exercise['descanso'])
    csv_after = download_bytes(page, 'a[href*="export=csv"]')
    for content in (csv_before, csv_after):
        assert content.startswith(b'\xef\xbb\xbf')
        rows = list(csv.reader(io.StringIO(content.decode('utf-8-sig')), delimiter=';'))
        assert len(rows) == 2 and rows[1][1:3] == ['08:30', '09:15']
    assert csv_before == csv_after


def seasons_and_pace(page):
    page.goto(BASE + PROGRESS + '?lang=pt-BR&sport=corrida&period=all')
    kpis = page.locator('.progress-summary-section .progress-kpi-strip > div')
    expect(kpis.filter(has_text='Ritmo médio').locator('strong')).to_have_text('6:40/km')
    expect(kpis.filter(has_text='Tempo').locator('strong')).to_have_text('40 min')
    expect(kpis.filter(has_text='Corridas').locator('strong')).to_have_text('2')
    page.goto(BASE + PROGRESS + '?sport=corrida&period=4w')
    expect(kpis.filter(has_text='Ritmo médio').locator('strong')).to_have_text('—')
    expect(kpis.filter(has_text='Tempo').locator('strong')).to_have_text('20 min')
    expect(kpis.filter(has_text='Corridas').locator('strong')).to_have_text('1')

    section = page.locator('.progress-season-strip')
    dialog = page.locator('[data-progress-season-dialog]')
    for name, start, end in [('Temporada fechada QA', '2025-12-01', '2025-12-31'),
                             ('Temporada ativa QA', date.today().isoformat(), '')]:
        section.locator('a[href*=new_season]').click()
        expect(dialog).to_be_visible()
        dialog.locator('[name=nome]').fill(name)
        dialog.locator('[name=data_inicio]').fill(start)
        if end:
            dialog.locator('[name=data_fim]').fill('2025-11-30')
            dialog.locator('button[type=submit]').click()
            expect(dialog.get_by_role('alert')).to_contain_text('A data final deve ser igual ou posterior')
            expect(dialog.locator('[name=nome]')).to_have_value(name)
            dialog.locator('[name=data_fim]').fill(end)
        dialog.locator('button[type=submit]').click()
        expect(dialog).to_have_count(0)
        expect(page.get_by_text('Temporada criada.', exact=True)).to_be_visible()
        expect(section.locator('option').filter(has_text=name)).to_have_count(1)
        query = parse_qs(urlsplit(page.url).query)
        assert query['sport'] == ['corrida'] and query['period'] == ['4w']

    page.locator('a[href*="new_benchmark=distance_time"]').click()
    mark = page.locator('[data-progress-benchmark-dialog]')
    mark.locator('[name=distance_km]').fill('3')
    mark.locator('[name=time_value]').fill('20:00')
    mark.locator('button[type=submit]').click()
    expect(page.get_by_text('Registro salvo.', exact=True)).to_be_visible()


def workout_finish(page):
    page.goto(BASE + '/home.php')
    page.get_by_role('button', name='Continuar treino', exact=True).click()
    progress = page.locator('[data-session-progress]')
    summary = page.locator('[data-workout-finish-summary]')
    finish = page.locator('[data-finish-workout-session]')
    page.locator('[data-toggle-session-set]').nth(0).click()
    expect(progress).to_contain_text('1/3')
    finish.click()
    expect(summary).to_contain_text('0/1')
    expect(summary).to_contain_text('1/3')
    page.locator('.workout-finish-actions [data-close-workout-finish]').click()
    page.locator('[data-toggle-session-set]').nth(1).click()
    expect(progress).to_contain_text('2/3')

    held = []

    def hold_last_toggle(route):
        if route.request.method == 'POST' and 'toggle_set' in (route.request.post_data or ''):
            held.append((route, route.fetch()))
        else:
            route.continue_()

    endpoint = '**/function/treino_sessao.php'
    page.route(endpoint, hold_last_toggle)
    page.locator('[data-toggle-session-set]').nth(2).click()
    finish.click()
    expect(page.locator('[data-workout-finish-sheet]')).to_be_hidden()
    assert len(held) == 1
    route, response = held.pop()
    route.fulfill(response=response)
    page.unroute(endpoint, hold_last_toggle)
    expect(summary).to_contain_text('1/1')
    expect(summary).to_contain_text('3/3')
    with page.expect_response(lambda res: '/function/treino_sessao.php' in res.url and res.request.method == 'POST') as saved:
        page.locator('[data-confirm-workout-finish]').click()
    result = saved.value.json()
    assert result.get('ok'), result.get('message')
    assert result['summary']['exercicios_concluidos'] == 1 and result['summary']['series_concluidas'] == 3
    expect(page.locator('[data-workout-complete-sets]')).to_have_text('3/3')
    page.goto(BASE + '/user/atividades.php')
    expect(page.locator('[data-history-row][data-activity-id="' + result['activity_id'] + '"]')).to_contain_text('Força QA')


def builder_labels(page, model):
    route = '/user/exerciciostreinomodelo.php?idtreino_modelo=' + model
    for lang, labels in [('en', ('Dumbbells', 'Load and repetitions', 'Standard')),
                         ('pt-BR', ('Halteres', 'Carga e repetições', 'Tradicional'))]:
        page.goto(BASE + route + '&lang=' + lang)
        button = page.locator('[data-wb-add-exercise]:visible').last
        if button.count() == 0:
            page.locator('.wb-add-menu summary').click()
        page.locator('[data-wb-add-exercise]:visible').last.click()
        page.locator('[data-wb-picker-search]').fill('Goblet')
        option = page.locator('.wb-picker-result').filter(has_text=re.compile('Goblet', re.I)).first
        expect(option.locator('span')).to_have_text(' · '.join(labels[:2]))
        if lang == 'en':
            option.click()
            page.locator('[data-wb-picker-close]').click()
            card = page.locator('[data-wb-card]')
            expect(card.locator('[data-wb-method-output]')).to_have_text(labels[2])
            card.locator('[data-wb-method-panel=standard] .wb-field-sets input').fill('3')
            card.locator('[data-wb-method-panel=standard] [data-wb-rep-panel=fixed] input').fill('10')
            page.locator('.workout-builder-toolbar button[type=submit]').click()
            expect(page).to_have_url(re.compile('/user/cronogramatreinos.php'))
            page.goto(BASE + route + '&lang=en')
        else:
            page.locator('[data-wb-picker-close]').click()
        expect(page.locator('[data-wb-card] [data-wb-method-output]')).to_have_text(labels[2])


def main():
    assert urlsplit(BASE).hostname in {'localhost', '127.0.0.1', '::1'}
    fixture = json.loads(Path(sys.argv[1]).read_text())
    with sync_playwright() as playwright:
        engine = getattr(playwright, os.environ.get('STRIDEBR_BROWSER_ENGINE', 'chromium'))
        browser = engine.launch()
        page = browser.new_page(viewport={'width': 1440, 'height': 1000}, locale='pt-BR',
                                timezone_id='America/Sao_Paulo', service_workers='block')
        page.set_default_timeout(12000)
        page.goto(BASE + '/login.php?lang=pt-BR')
        page.locator('[name=UEmail]').fill(fixture['email'])
        page.locator('[name=USenha]').fill('Alpha-test-password-123')
        page.locator('[name=remember]').uncheck()
        page.locator('button[name=submit]').click()
        page.wait_for_url('**/home.php')
        schedule_roundtrip(page, fixture['schedule'])
        print('Cronograma: JSON v2 intacto, arquivo inválido rejeitado e CSV preservado.')
        seasons_and_pace(page)
        print('Progresso: temporadas, erro corrigível, filtros, marcas e ritmo médio.')
        workout_finish(page)
        print('Treino: resumo parcial e completo com última série em trânsito, confirmação e Histórico.')
        builder_labels(page, fixture['model'])
        print('Biblioteca: seletor e cartão após salvar e reabrir em EN e PT-BR.')
        browser.close()


if __name__ == '__main__':
    main()

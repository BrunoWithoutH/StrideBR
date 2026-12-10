"""Run against a local app using stridebr_exchange_test after running the PHP fixture.

Pass the email printed by fixture_activity_exchange_regressions.php as the only argument.
Set STRIDEBR_BROWSER_URL and STRIDEBR_BROWSER_ENGINE to override localhost:8080 and Chromium.
"""

import os
import re
import sys
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlencode, urlsplit
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright


BASE = os.environ.get('STRIDEBR_BROWSER_URL', 'http://localhost:8080').rstrip('/')
HISTORY = '/user/atividades.php'
EXCHANGE = '/user/importar-exportar.php'
TCX_NS = {'tcx': 'http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2'}


def tcx(name, hour, heart_rate=True):
    start = datetime(2026, 9, 1, hour, tzinfo=timezone.utc)
    iso = start.isoformat()
    points = []
    bpm = [136, 136, 136, 138, 140, 140, 140, 142, 144, 144, 144, 146, 148]
    for index in range(13):
        time = (start + timedelta(seconds=index * 100)).isoformat()
        latitude = -23 + index * 0.0022483
        heart = f'<HeartRateBpm><Value>{bpm[index]}</Value></HeartRateBpm>' if heart_rate else ''
        points.append(f'<Trackpoint><Time>{time}</Time><Position><LatitudeDegrees>{latitude:.7f}</LatitudeDegrees>'
                      f'<LongitudeDegrees>-46</LongitudeDegrees></Position><AltitudeMeters>{100 + 2 * index}</AltitudeMeters>'
                      f'<DistanceMeters>{250 * index}</DistanceMeters>'
                      f'{heart}</Trackpoint>')
    xml = (f'<TrainingCenterDatabase xmlns="{TCX_NS["tcx"]}"><Activities><Activity Sport="Running">'
           f'<Id>{iso}</Id><Lap StartTime="{iso}"><TotalTimeSeconds>1200</TotalTimeSeconds>'
           f'<DistanceMeters>3000</DistanceMeters><Track>{"".join(points)}</Track></Lap>'
           '</Activity></Activities></TrainingCenterDatabase>')
    return {'name': name + '.tcx', 'mimeType': 'application/xml', 'buffer': xml.encode()}


def prepare_import(page, name):
    card = page.locator('.exchange-import-preview').filter(has_text=name + '.tcx')
    card.locator('[name=titulo]').fill(name)
    expect(card.locator('[name=visibilidade]')).to_have_value('privado')
    return card


def export_row(page, name):
    return page.locator('.exchange-export-row').filter(has=page.get_by_text(name, exact=True))


def activity_id(page, name):
    href = export_row(page, name).get_by_role('link', name='Exportar TCX', exact=True).get_attribute('href')
    return parse_qs(urlsplit(href).query)['id'][0]


def close_exchange_and_click_history(page, row):
    close = page.locator('.activity-tool-panel-header [data-close-activity-tool]')
    button = row.locator('.activity-row-main')
    button.scroll_into_view_if_needed()
    box = button.bounding_box()
    assert box is not None
    point = {'x': box['x'] + box['width'] / 2, 'y': box['y'] + box['height'] / 2}
    page.evaluate("""point => {
        document.addEventListener('click', function checkClose(event) {
            if (!event.target.closest('.activity-tool-panel-header [data-close-activity-tool]')) return
            document.removeEventListener('click', checkClose)
            const target = document.elementFromPoint(point.x, point.y)
            window.afterExchangeClose = {
                row: target?.closest('[data-history-row]')?.dataset.activityId,
                blockedByExchange: Boolean(target?.closest('[data-activity-tool-overlay]'))
            }
        })
    }""", point)
    close.click()
    # A raw mouse click exercises hit testing during the closing animation.
    # Locator.click() would wait for overlays to stop intercepting pointer events.
    page.mouse.click(point['x'], point['y'])
    hit = page.evaluate('window.afterExchangeClose')
    assert hit == {'row': row.get_attribute('data-activity-id'), 'blockedByExchange': False}, hit


def check_zones(page, identifier, heart_rate=True):
    page.goto(BASE + HISTORY + '?' + urlencode({'activity': identifier, 'view': 'detail'}))
    splits = page.locator('[data-activity-v3-tab=splits]')
    splits.click()
    rows = page.locator('[data-split-table] tbody tr')
    expect(rows).to_have_count(3)
    for row, bpm in zip(rows.all(), [137, 141, 145]):
        expect(row).to_contain_text('6:40')
        if heart_rate:
            expect(row).to_contain_text(f'{bpm} bpm')

    with page.expect_response(lambda response: '/api/atividade-analysis.php?' in response.url) as analysis:
        page.locator('[data-activity-v3-tab=zones]').click()
    data = analysis.value.json()['data']
    pace = data['pace_zones']
    assert pace['status'] == 'available' and pace['observed_time_s'] == 1200
    assert [zone['time_s'] for zone in pace['zones']] == [0, 0, 1200, 0, 0]
    assert pace['zones'][2]['percentage'] == 100
    pace_panel = page.locator('.activity-v3-zone-block').filter(has_text='Ritmo QA')
    expect(pace_panel).to_contain_text('20:00')
    expect(pace_panel).to_contain_text('100,0%')

    heart = data['heart_rate_zones']
    heart_panel = page.locator('.activity-v3-zone-block').filter(has_text='FC QA')
    if heart_rate:
        assert heart['status'] == 'available' and heart['observed_time_s'] == 1200
        assert [zone['time_s'] for zone in heart['zones']] == [0, 400, 800, 0, 0]
        expect(heart_panel).to_contain_text('6:40')
        expect(heart_panel).to_contain_text('13:20')
    else:
        assert data['heart_rate'] is None and heart['status'] == 'insufficient_data'
        expect(heart_panel).to_contain_text('Amostras insuficientes')
        expect(heart_panel.locator('.activity-v3-zones')).to_have_count(0)


def check_locale(page, locale, activity, identifier):
    en = locale == 'en'
    period = 'Last 7 days' if en else 'Últimos 7 dias'
    elevation = 'Elevation gain' if en else 'Ganho de elevação'
    export = 'Export' if en else 'Exportar'
    zone_title = 'Zones' if en else 'Zonas'
    pace_zones = 'Pace zones' if en else 'Zonas de ritmo'

    page.goto(BASE + HISTORY + '?' + urlencode({'lang': locale, 'activity': identifier, 'view': 'detail'}))
    expect(page.locator('[data-summary-period]')).to_have_text(period)
    tab = page.get_by_role('tab', name=zone_title, exact=True)
    tab.click()
    expect(page.locator('.activity-v3-zone-block').filter(has_text='Ritmo QA')).to_contain_text(pace_zones)
    expect(page.locator('[data-detail-title]')).to_have_text(activity)
    page.locator('[data-back-activity-workspace]').click()
    with page.expect_response(lambda response: '/api/atividades-historico.php?' in response.url):
        page.locator('[data-history-search]').fill(activity)
    expect(page.locator('[data-activity-history]')).not_to_have_attribute('aria-busy', 'true')
    expect(page.locator('[data-summary-period]')).to_have_text(period)

    page.locator('[data-activity-tool=exchange]').first.click()
    row = export_row(page, activity)
    for format_name in ('TCX', 'JSON', 'GPX'):
        expect(row.get_by_role('link', name=f'{export} {format_name}', exact=True)).to_be_visible()
    page.locator('[data-import-files]').set_input_files(tcx('Elevation QA', 17))
    preview = page.locator('.exchange-preview-metrics')
    expect(preview.get_by_text(elevation, exact=True)).to_be_visible()

    page.goto(BASE + '/user/zonas.php')
    expect(page.get_by_role('heading', name=zone_title, exact=True)).to_be_visible()
    expect(page).to_have_title(zone_title + ' | StrideBR')
    expect(page.get_by_text('Ritmo QA', exact=True)).to_be_visible()


def main():
    assert urlsplit(BASE).hostname in {'localhost', '127.0.0.1', '::1'}, 'Use um servidor local.'
    with sync_playwright() as playwright:
        engine = getattr(playwright, os.environ.get('STRIDEBR_BROWSER_ENGINE', 'chromium'))
        browser = engine.launch(headless=True)
        page = browser.new_page(viewport={'width': 1440, 'height': 1000}, locale='pt-BR', timezone_id='America/Sao_Paulo',
                                extra_http_headers={'Accept-Language': 'pt-BR'}, service_workers='block')
        page.goto(BASE + '/login.php?lang=pt-BR')
        page.locator('[name=UEmail]').fill(sys.argv[1])
        page.locator('[name=USenha]').fill('Alpha-test-password-123')
        page.locator('[name=remember]').uncheck()
        page.locator('button[name=submit]').click()
        page.wait_for_url('**/home.php')

        page.goto(BASE + EXCHANGE + '?lang=pt-BR')
        original_url = page.url
        single = 'Corrida QA individual'
        page.locator('[data-import-files]').set_input_files(tcx(single, 11))
        card = prepare_import(page, single)
        card.locator('.exchange-import-button').click()
        expect(card.locator('.exchange-import-success')).to_be_visible()
        expect(export_row(page, single)).to_have_count(1)
        assert page.url == original_url
        single_id = activity_id(page, single)
        json_url = export_row(page, single).get_by_role('link', name='Exportar JSON', exact=True).get_attribute('href')
        assert page.request.get(BASE + json_url).json()['activity']['visibilidade'] == 'privado'

        with page.expect_download() as download:
            export_row(page, single).get_by_role('link', name='Exportar TCX', exact=True).click()
        downloaded = download.value.path().read_bytes()
        root = ElementTree.fromstring(downloaded)
        assert len(root.findall('.//tcx:Trackpoint', TCX_NS)) == 13
        page.locator('[data-import-files]').set_input_files({'name': 'exportado.tcx', 'mimeType': 'application/xml', 'buffer': downloaded})
        duplicate = page.locator('.exchange-import-preview').filter(has_text='exportado.tcx')
        expect(duplicate.locator('.exchange-duplicate')).to_contain_text(single)
        duplicate.locator('.exchange-import-button').click()
        expect(duplicate.locator('.exchange-inline-error')).to_contain_text('Já existe uma atividade muito parecida')
        expect(export_row(page, single)).to_have_count(1)

        page.goto(BASE + HISTORY + '?' + urlencode({'q': 'Corrida QA', 'sport': 'corrida'}))
        tool = page.locator('[data-activity-tool=exchange]').first
        page.evaluate('window.historyImportDocument = true')
        tool.click()
        expect(export_row(page, single)).to_have_count(1)
        one = 'Corrida QA nova no Histórico'
        page.locator('[data-import-files]').set_input_files(tcx(one, 12))
        preview = prepare_import(page, one)
        preview.locator('.exchange-import-button').click()
        expect(preview.locator('.exchange-import-success')).to_be_visible()
        expect(export_row(page, one)).to_have_count(1)
        page.locator('.activity-tool-panel-header [data-close-activity-tool]').click()
        expect(page.locator('[data-activity-tool-overlay]')).to_be_hidden()
        one_row = page.locator('[data-history-row]').filter(has_text=one)
        one_button = one_row.get_by_role('button', name=re.compile(re.escape(one)))
        one_button.click()
        expect(page.locator('[data-detail-content] [data-activity-v3]')).to_be_visible()
        expect(page.locator('[data-detail-title]')).to_have_text(one)
        page.locator('[data-close-activity-detail]').click()
        one_button.focus()
        page.keyboard.press('Enter')
        expect(page.locator('[data-detail-title]')).to_have_text(one)
        expect(page.locator('[data-detail-content] [data-activity-v3]')).to_be_visible()
        assert page.evaluate('window.historyImportDocument === true')
        tool.click()
        expect(page).to_have_url(re.compile(r'[?&]tool=exchange(?:&|$)'))
        batch_query = parse_qs(urlsplit(page.url).query)
        batch = ['Corrida QA lote sem FC', 'Corrida QA lote com FC']
        page.locator('[data-import-files]').set_input_files([tcx(batch[0], 13, heart_rate=False), tcx(batch[1], 15)])
        cards = [prepare_import(page, name) for name in batch]
        page.locator('[data-import-select-all]').click()
        page.locator('[data-import-selected]').click()
        for name, card in zip(batch, cards):
            expect(card.locator('.exchange-import-success')).to_be_visible()
            expect(export_row(page, name)).to_have_count(1)
        assert urlsplit(page.url).path == HISTORY
        assert parse_qs(urlsplit(page.url).query) == batch_query
        no_heart_id = activity_id(page, batch[0])
        immediate_row = export_row(page, batch[0])
        with page.expect_download() as download:
            immediate_row.get_by_role('link', name='Exportar TCX', exact=True).click()
        assert len(ElementTree.fromstring(download.value.path().read_bytes()).findall('.//tcx:Trackpoint', TCX_NS)) == 13
        new_rows = [page.locator('[data-activity-list] [data-history-row]').filter(has_text=name) for name in batch]
        close_exchange_and_click_history(page, new_rows[0])
        expect(page.locator('[data-detail-title]')).to_have_text(batch[0])
        expect(page.locator('[data-detail-content] [data-activity-v3]')).to_be_visible()
        assert page.evaluate('window.historyImportDocument === true')
        expect(page.locator('[data-activity-tool-overlay]')).to_be_hidden()
        expect(page.locator('[data-history-search]')).to_have_value('Corrida QA')
        expect(page.locator('[data-history-sport]')).to_have_value('corrida')
        for row, name in zip(new_rows, batch):
            button = row.get_by_role('button', name=re.compile(re.escape(name)))
            expect(button).to_be_visible()
            button.press('Enter')
            expect(row).to_have_class(re.compile(r'\bis-active-detail\b'))
            expect(page.locator('[data-detail-title]')).to_have_text(name)
            expect(page.locator('[data-detail-content] [data-activity-v3]')).to_be_visible()
        old = page.locator(f'[data-history-row][data-activity-id="{single_id}"]')
        old.get_by_role('button', name=re.compile(re.escape(single))).click()
        expect(page.locator('[data-detail-title]')).to_have_text(single)
        expect(page.locator('[data-detail-content] [data-activity-v3]')).to_be_visible()

        # Refresh the visible results while opening a newly imported row. A late
        # history response must not reset the selection or abort its details.
        page.locator('[data-close-activity-detail]').click()
        history_pattern = '**/api/atividades-historico.php?*'
        pending = []
        page.route(history_pattern, lambda route: pending.append(route))
        with page.expect_request(lambda request: '/api/atividades-historico.php?' in request.url):
            page.locator('[data-history-search]').fill('Corrida QA lote')
        expect(page.locator('[data-activity-history]')).to_have_attribute('aria-busy', 'true')
        new_rows[0].get_by_role('button', name=re.compile(re.escape(batch[0]))).click()
        expect(page.locator('[data-detail-content] [data-activity-v3]')).to_be_visible()
        assert len(pending) == 1
        with page.expect_response(lambda response: '/api/atividades-historico.php?' in response.url):
            pending.pop().continue_()
        expect(page.locator('[data-activity-history]')).not_to_have_attribute('aria-busy', 'true')
        expect(page.locator('[data-detail-content] [data-activity-v3]')).to_be_visible()
        expect(new_rows[0]).to_have_class(re.compile(r'\bis-active-detail\b'))
        page.unroute(history_pattern)
        with page.expect_response(lambda response: '/api/atividades-historico.php?' in response.url):
            page.locator('[data-history-search]').fill('Corrida QA')
        expect(old).to_be_visible()
        tool.click()
        expect(page.locator('.exchange-export-row')).to_have_count(4)
        print('Histórico sem recarga: clique, teclado, atividade anterior e seleção durante atualização: OK')
        print('Importação individual e em lote, filtros preservados, exportação imediata e aviso de duplicata: OK')

        check_zones(page, single_id)
        check_zones(page, no_heart_id, heart_rate=False)
        print('TCX 3 km em 20 min: parciais, Z3 de ritmo, zonas de FC e estado sem FC: OK')
        for locale in ('pt-BR', 'en'):
            check_locale(page, locale, single, single_id)
        print('PT-BR e EN: Histórico inicial e dinâmico, formatos de exportação, elevação e Zonas: OK')
        browser.close()


if __name__ == '__main__':
    main()

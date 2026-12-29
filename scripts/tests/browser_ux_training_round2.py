"""Exercise training planning in local QA using fixture_ux_navigation_round1.php --with-training-round2."""

import argparse
import json
import os
import re
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
from zoneinfo import ZoneInfo

from playwright.sync_api import expect, sync_playwright

from browser_ux_navigation_round1 import AGENDA, BASE, HOME, LIBRARY, SCHEDULE, TRAINER, signin

OCCURRENCES = '/api/cronograma-ocorrencias.php'
QUICK_CREATE = '/api/cronograma-quick-create.php'
SESSION = '/function/treino_sessao.php'
VIEWPORTS = (
    (320, 720), (360, 800), (375, 812), (390, 844), (430, 932),
    (768, 1024), (1024, 768), (1366, 768), (1600, 900), (1920, 1080),
)
EVIDENCE = Path('/srv/storage/usuarios/Bruno/Arquivos/StrideBR/StrideBRDocs/UX - Rodada 2')


def page_path(path, **params):
    return BASE + path + (f'?{urlencode(params)}' if params else '')


def expect_post(page, path, action=None):
    def matches(response):
        request = response.request
        if urlsplit(response.url).path != path or request.method != 'POST':
            return False
        if action is None:
            return True
        body = request.post_data or ''
        content_type = request.headers.get('content-type', '')
        if content_type.startswith('multipart/form-data'):
            field = re.search(r'name="action"\r?\n\r?\n([^\r\n]+)', body)
            return field is not None and field.group(1) == action
        return parse_qs(body).get('action') == [action]

    return page.expect_response(matches)


def json_ok(response):
    data = response.json()
    assert response.ok and data.get('ok'), response.status
    return data


def occurrences(page, schedule, start, end=None):
    response = page.request.get(page_path(OCCURRENCES, start=start, end=end or start, schedule=schedule))
    return json_ok(response)['ocorrencias']


def single_occurrence(page, schedule, day, workout):
    matches = [item for item in occurrences(page, schedule, day) if item['idtreino'] == workout]
    assert len(matches) == 1, (day, len(matches))
    return matches[0]


def open_month(page, schedule, day):
    page.goto(page_path(SCHEDULE, id=schedule, view='month', month=day[:7]))
    expect(page.locator('[data-calendar-view=month]')).to_be_visible()


def month_workout(page, workout, day):
    return page.locator(
        f'[data-calendar-view=month] [data-occurrence-workout="{workout}"][data-occurrence-date="{day}"]'
        ':not(.is-plan-ghost)'
    )


def open_preview(page, workout, day):
    month_workout(page, workout, day).locator('[data-preview-workout]').click()
    modal = page.locator('[data-workout-preview-modal]')
    expect(modal.locator('[data-workout-preview-content][data-preview-mode]')).to_be_visible()
    return modal


def schedule_workout(page, day, title=None, repeat_until=None, replay=False):
    form = page.locator('[data-calendar-quick-create]')
    expect(form).to_be_visible()
    if title:
        form.locator('[data-quick-workout-title]').fill(title)
    form.locator('[data-quick-date]').fill(day)
    if repeat_until:
        form.locator('[data-quick-repeat]').select_option('weekly')
        form.locator('[data-quick-until-input]').fill(repeat_until)
    with expect_post(page, QUICK_CREATE, 'create_schedule') as saved:
        form.locator('[data-quick-submit]').click()
    data = json_ok(saved.value)
    expect(form).to_be_hidden()
    expect(page.locator('[data-quick-confirmation]')).to_be_visible()
    if replay:
        duplicate = page.request.post(
            BASE + QUICK_CREATE, data=saved.value.request.post_data,
            headers={'Accept': 'application/json', 'Content-Type': 'application/x-www-form-urlencoded'},
        )
        assert duplicate.status == 409
    return data['idtreino']


def verify_schedule_selection(page, fixture, tomorrow):
    original = fixture['schedule']
    other = fixture['otherSchedule']
    page.goto(page_path(LIBRARY, tab='treinos'))
    page.get_by_role('link', name='Agendar treino salvo', exact=True).click()
    modal = page.locator('[data-calendar-quick-create]')
    expect(modal.locator('[data-quick-source-row]')).to_be_visible()
    modal.locator(f'[data-quick-source-card="{fixture["workout"]}"]').click()
    expect(modal.locator('[data-quick-source]')).to_have_value(fixture['workout'])
    modal.locator('[data-quick-schedule]').select_option(other)
    saved = schedule_workout(page, tomorrow, replay=True)
    confirmation = page.locator('[data-quick-confirmation]')
    for value in (fixture['workoutName'], fixture['otherScheduleName'], '18:00'):
        expect(confirmation).to_contain_text(value)
    assert not single_occurrence(page, other, tomorrow, saved)['concluido']
    confirmation.locator('[data-quick-view-plan]').click()
    expect(month_workout(page, saved, tomorrow)).to_be_visible()

    page.goto(page_path(LIBRARY, tab='treinos'))
    schedule_link = page.get_by_role('link', name='Agendar Intervalos QA', exact=True)
    assert parse_qs(urlsplit(schedule_link.get_attribute('href')).query)['model'] == [fixture['enduranceModel']]
    schedule_link.click()
    expect(modal.locator('[data-quick-source]')).to_have_value(fixture['enduranceModel'])
    expect(modal.locator('[data-quick-source-row]')).to_be_hidden()
    expect(modal.locator('[data-quick-selected-workout]')).to_have_text('Intervalos QA')
    modal.locator('[data-quick-schedule]').select_option(original)
    endurance = schedule_workout(page, tomorrow)
    expect(page.locator('[data-quick-confirmation]')).to_contain_text(fixture['scheduleName'])
    page.locator('[data-quick-view-plan]').click()
    preview = open_preview(page, endurance, tomorrow)
    expect(preview).to_contain_text('Intervalo QA')
    expect(preview).to_contain_text('5 min')
    expect(preview).to_contain_text('1 km')
    expect(preview.locator('[data-preview-result]')).to_have_count(0)
    return saved


def verify_recurrence(page, fixture, now):
    schedule = fixture['schedule']
    start, second, final = ((now.date() + timedelta(days=offset)).isoformat() for offset in (1, 8, 15))
    page.goto(page_path(SCHEDULE, id=schedule, view='week'))
    add = page.locator('[data-new-workout]')
    add.click()
    quick = page.locator('[data-calendar-quick-create]')
    quick.locator('[data-quick-workout-title]').fill('QA cancelado')
    page.keyboard.press('Escape')
    expect(quick).to_be_hidden()
    expect(add).to_be_focused()
    assert all(item['titulo'] != 'QA cancelado' for item in occurrences(page, schedule, start, final))

    add.click()
    series = schedule_workout(page, start, 'Série semanal QA', final)
    assert [item['data_original'] for item in occurrences(page, schedule, start, final) if item['idtreino'] == series] == [start, second, final]

    open_month(page, schedule, start)
    preview = open_preview(page, series, start)
    preview.locator('[data-edit-workout]').click()
    editor = page.locator('[data-workout-editor]')
    editor.locator('[name=titulo]').fill('Treino ajustado QA')
    editor.locator('button[type=submit]').click()
    scope = page.locator('[data-workout-save-scope]')
    expect(scope.locator('[data-workout-scope-context]')).to_be_visible()
    with expect_post(page, OCCURRENCES, 'edit_workout') as edited:
        scope.locator('[data-workout-scope-choice=this]').click()
    json_ok(edited.value)
    expect(scope).to_be_hidden()
    assert single_occurrence(page, schedule, start, series)['titulo'] == 'Treino ajustado QA'
    assert single_occurrence(page, schedule, second, series)['titulo'] == 'Série semanal QA'

    open_month(page, schedule, second)
    preview = open_preview(page, series, second)
    preview.locator('[data-edit-workout]').click()
    editor.locator('[name=titulo]').fill('Fase seguinte QA')
    editor.locator('button[type=submit]').click()
    with expect_post(page, OCCURRENCES, 'edit_workout') as edited:
        scope.locator('[data-workout-scope-choice=future]').click()
    future = json_ok(edited.value)['result']['idtreino']
    expect(scope).to_be_hidden()
    assert single_occurrence(page, schedule, start, series)['titulo'] == 'Treino ajustado QA'
    assert single_occurrence(page, schedule, final, future)['titulo'] == 'Fase seguinte QA'

    open_month(page, schedule, second)
    move = month_workout(page, future, second).locator('[data-move-occurrence]')
    move.click()
    shifted = (now.date() + timedelta(days=9)).isoformat()
    dialog = page.locator('[data-occurrence-modal]')
    expect(dialog.locator('[data-occurrence-date-context]')).to_be_visible()
    dialog.locator('[data-occurrence-new-date]').fill(shifted)
    with expect_post(page, OCCURRENCES, 'move') as moved:
        dialog.locator('button[type=submit]').click()
    json_ok(moved.value)
    expect(dialog).to_be_hidden()
    moved_item = single_occurrence(page, schedule, shifted, future)
    assert moved_item['data_original'] == second and not moved_item['data_realizada']
    assert single_occurrence(page, schedule, final, future)['data_original'] == final


def verify_execution(page, fixture, workout, now, tomorrow, evidence=None):
    schedule = fixture['otherSchedule']
    item = single_occurrence(page, schedule, tomorrow, workout)
    assert not item['concluido'] and not item['data_realizada'] and not item['idregistro']
    open_month(page, schedule, tomorrow)
    preview = open_preview(page, workout, tomorrow)
    with expect_post(page, SESSION, 'start') as started:
        preview.locator('[data-start-workout]').click()
    assert json_ok(started.value)['session']['data_ocorrencia_origem'] == tomorrow

    session = page.locator('[data-workout-session-modal]')
    expect(session).to_be_visible()
    session.locator('.workout-session-clock [data-close-workout-session]').click()
    preview = open_preview(page, workout, tomorrow)
    expect(preview.locator('[data-start-workout]')).to_have_text('Continuar treino')
    preview.locator('[data-start-workout]').click()
    expect(session).to_be_visible()
    if evidence:
        evidence.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=evidence / 'sessao-ativa-390.png')
    load = session.locator('[data-session-set-load]').first
    expect(load).to_be_visible()
    with expect_post(page, SESSION, 'update_set') as updated:
        load.fill('35')
        load.press('Tab')
    json_ok(updated.value)
    session.locator('[data-toggle-session-set]').first.click()
    session.locator('[data-finish-workout-session]').click()
    real_start = now - timedelta(minutes=12)
    real_end = now - timedelta(minutes=1)
    page.locator('[data-finish-start]').fill(real_start.strftime('%Y-%m-%dT%H:%M'))
    page.locator('[data-finish-end]').fill(real_end.strftime('%Y-%m-%dT%H:%M'))
    if evidence:
        page.screenshot(path=evidence / 'finalizacao-390.png')
    with expect_post(page, SESSION, 'finish') as response:
        page.locator('[data-confirm-workout-finish]').click()
    activity = json_ok(response.value)['activity_id']
    assert activity
    complete = page.locator('[data-workout-complete-modal]')
    expect(complete).to_contain_text(fixture['otherScheduleName'])
    expect(complete.locator('[data-workout-complete-activity]')).to_be_focused()
    if evidence:
        page.screenshot(path=evidence / 'resultado-390.png')
    complete.locator('[data-workout-complete-activity]').click()
    expect(page).to_have_url(re.compile(r'/user/atividades\.php\?[^#]*activity=' + re.escape(activity)))
    expect(page.locator('[data-activity-detail-view], .activity-detail-panel').first).to_be_visible()
    rows = occurrences(page, schedule, real_start.date().isoformat(), tomorrow)
    completed = next(item for item in rows if item['idregistro'] == activity)
    assert completed['data_planejada'] == tomorrow
    assert completed['data_realizada'] == real_start.date().isoformat()
    open_month(page, schedule, completed['data_realizada'])
    preview = open_preview(page, workout, completed['data_realizada'])
    expect(preview.locator('[data-preview-result]')).to_be_visible()
    expect(preview.locator('[data-start-workout]')).to_have_count(0)
    preview.locator('[data-edit-workout]').click()
    editor = page.locator('[data-workout-editor]')
    editor.locator('.workout-editor-complements > summary').click()
    editor.locator('[name=descricao]').fill('Ajuste posterior de QA')
    with expect_post(page, OCCURRENCES, 'edit_workout') as edited:
        editor.locator('button[type=submit]').click()
    json_ok(edited.value)
    rows = occurrences(page, schedule, real_start.date().isoformat(), tomorrow)
    completed_after_edit = next(item for item in rows if item['idregistro'] == activity)
    assert completed_after_edit['data_planejada'] == tomorrow
    assert completed_after_edit['data_realizada'] == completed['data_realizada']


def verify_entry_points(page, fixture, tomorrow):
    page.goto(page_path(HOME))
    create_menu = page.locator('details.global-create-menu')
    create_menu.locator('summary').click()
    create_menu.locator(f'a[href="{SCHEDULE}?new=workout"]').click()
    schedule = page.locator('[data-quick-schedule]').input_value()
    workout = schedule_workout(page, tomorrow, 'Treino de amanhã QA')
    occurrence = single_occurrence(page, schedule, tomorrow, workout)
    assert occurrence['titulo'] == 'Treino de amanhã QA' and not occurrence['data_realizada']

    page.goto(page_path(LIBRARY, tab='treinos'))
    create_model = page.locator('.library-heading-actions [data-new-workout-library]')
    create_model.click()
    library = page.locator('[data-workout-library-modal]')
    expect(library).to_be_visible()
    page.keyboard.press('Escape')
    expect(library).to_be_hidden()
    expect(create_model).to_be_focused()
    create_model.click()
    library.locator('[name=titulo]').fill('Reutilizável Round 2 QA')
    library.locator('[data-library-save-continue]').click()
    expect(page).to_have_url(re.compile(r'/user/exerciciostreinomodelo\.php\?'))
    expect(page.locator('[data-workout-builder]')).to_be_visible()
    page.goto(page_path(LIBRARY, tab='treinos'))
    expect(page.locator('[data-workout-library-card]').filter(has_text='Reutilizável Round 2 QA')).to_be_visible()

    page.goto(page_path(SCHEDULE, id=fixture['schedule']))
    for view in ('week', 'month', 'agenda'):
        page.locator(f'[data-view="{view}"]').click()
        expect(page.locator(f'[data-calendar-view="{view}"]')).to_be_visible()


def verify_empty(page, fixture):
    signin(page, fixture['accounts']['empty'])
    page.goto(BASE + SCHEDULE)
    expect(page.locator('[data-schedule-toolbar]')).to_have_count(0)
    page.goto(page_path(LIBRARY, tab='treinos'))
    expect(page.locator('.workout-library-empty')).to_be_visible()
    page.goto(page_path(SCHEDULE, new='workout'))
    blank = page.locator('[data-schedule-create-form="blank"]')
    expect(blank).to_be_visible()
    blank.locator('[name=nome]').fill('Cronograma vazio QA')
    blank.locator('button[type=submit]').click()
    quick = page.locator('[data-calendar-quick-create]')
    expect(quick).to_be_visible()
    page.keyboard.press('Escape')
    expect(quick).to_be_hidden()
    expect(page.locator('[data-schedule-selector] option:checked')).to_have_text('Cronograma vazio QA')
    assert page.locator('[data-week-card]').count() == 0


def verify_agenda(page, fixture, today):
    page.goto(page_path(AGENDA, cronograma=fixture['schedule']))
    expect(page.get_by_role('heading', level=1)).to_have_text('Agenda mensal')
    expect(page.locator('.monthly-filter select')).to_have_value(fixture['schedule'])
    page.locator(f'[data-monthly-add-date="{today}"]').click()
    expect(page.locator('[data-monthly-add] [name=data_treino]')).to_have_value(today)
    page.keyboard.press('Escape')
    expect(page.locator(f'[data-monthly-add-date="{today}"]')).to_be_focused()
    page.locator('.monthly-nav [data-month-nav]').nth(1).click()
    expect(page.get_by_role('heading', level=1)).to_have_text('Agenda mensal')
    expect(page.locator('.monthly-filter select')).to_have_value(fixture['schedule'])
    page.goto(BASE + AGENDA)
    expect(page.locator('.monthly-event.is-trainer').filter(has_text=fixture['prescriptionName'])).to_be_visible()


def verify_coach(page, fixture):
    signin(page, fixture['accounts']['coach'])
    page.goto(page_path(AGENDA, atleta=fixture['athlete']))
    expect(page.locator('.monthly-event.is-trainer').filter(has_text=fixture['prescriptionName'])).to_be_visible()
    expect(page.locator('[data-monthly-add], [data-monthly-add-date], [data-start-scheduled-workout]')).to_have_count(0)


def verify_flags_off(page, fixture):
    signin(page, fixture['accounts']['user'])
    nav = page.locator('.planning-subnav')
    page.goto(BASE + SCHEDULE)
    expect(nav.locator(f'a[href^="{AGENDA}"], a[href^="{TRAINER}"]')).to_have_count(0)
    assert page.request.get(BASE + AGENDA).status == 404
    assert page.request.get(page_path(SESSION, action='current')).status == 503
    expect(page.locator('[data-workout-session-modal]')).to_be_hidden()
    if 'scheduledWorkout' in fixture:
        today = datetime.now(ZoneInfo('America/Sao_Paulo')).date()
        monday = (today + timedelta(days=(7 - today.weekday()) % 7)).isoformat()
        open_month(page, fixture['schedule'], monday)
        preview = open_preview(page, fixture['scheduledWorkout'], monday)
        expect(preview.locator('[data-start-workout], [data-quick-register-workout]')).to_have_count(0)


def capture(page, fixture, mode):
    output = EVIDENCE / mode
    output.mkdir(parents=True, exist_ok=True)
    for path, params, name in (
        (SCHEDULE, {'id': fixture['schedule'], 'view': 'week'}, 'cronogramas-semana'),
        (SCHEDULE, {'id': fixture['schedule'], 'view': 'month'}, 'cronogramas-mes'),
        (SCHEDULE, {'id': fixture['schedule'], 'view': 'agenda'}, 'cronogramas-lista'),
        (AGENDA, {}, 'agenda'),
        (LIBRARY, {'tab': 'treinos'}, 'biblioteca'),
    ):
        for locale in ('pt-BR', 'en'):
            page.goto(page_path(path, lang=locale, **params))
            for width, height in VIEWPORTS:
                page.set_viewport_size({'width': width, 'height': height})
                for theme in ('light', 'dark'):
                    page.evaluate('(theme) => document.documentElement.dataset.theme = theme', theme)
                    assert page.evaluate('document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1')
                    if (width, height) in ((390, 844), (1600, 900)):
                        page.screenshot(path=output / f'{name}-{locale}-{theme}-{width}.png')


def qa_context(browser):
    context = browser.new_context(
        viewport={'width': 1600, 'height': 900}, locale='pt-BR', timezone_id='America/Sao_Paulo', service_workers='block',
    )
    context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(BASE + '/') else route.abort())
    return context


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('fixture', type=Path)
    parser.add_argument('--capture', choices=('antes', 'depois'))
    parser.add_argument('--capture-execution', action='store_true')
    args = parser.parse_args()
    assert urlsplit(BASE).hostname in ('127.0.0.1', 'localhost', '::1')
    fixture = json.loads(args.fixture.read_text())
    if not args.capture:
        assert 'empty' in fixture['accounts'], 'Generate the disposable fixture with --with-training-round2.'
    now = datetime.now(ZoneInfo('America/Sao_Paulo'))
    tomorrow = (now.date() + timedelta(days=1)).isoformat()
    with sync_playwright() as pw:
        browser = getattr(pw, os.getenv('STRIDEBR_BROWSER_ENGINE', 'chromium')).launch()
        context = qa_context(browser)
        page = context.new_page()
        if not fixture['features']:
            verify_flags_off(page, fixture)
        else:
            signin(page, fixture['accounts']['user'])
            if args.capture:
                capture(page, fixture, args.capture)
            else:
                verify_entry_points(page, fixture, tomorrow)
                verify_agenda(page, fixture, now.date().isoformat())
                page.set_viewport_size({'width': 390, 'height': 844})
                workout = verify_schedule_selection(page, fixture, tomorrow)
                evidence = EVIDENCE / 'execucao-qa' if args.capture_execution else None
                verify_execution(page, fixture, workout, now, tomorrow, evidence)
                verify_recurrence(page, fixture, now)
                for verify_account in (verify_empty, verify_coach):
                    isolated = qa_context(browser)
                    try:
                        verify_account(isolated.new_page(), fixture)
                    finally:
                        isolated.close()
        browser.close()
    print('✓ browser UX Training Round 2')


if __name__ == '__main__':
    main()

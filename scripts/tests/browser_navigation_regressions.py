"""Run against a local app using the migrated stridebr_navigation_test database.

Pass the JSON produced by fixture_navigation_regressions.php as the only argument.
Set STRIDEBR_BROWSER_URL if the local app uses a port other than 8080.
"""

import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from playwright.sync_api import expect, sync_playwright


BASE = os.environ.get('STRIDEBR_BROWSER_URL', 'http://localhost:8080').rstrip('/')
TRAINER = '/user/treinador.php'


def login(page, account, password):
    page.goto(BASE + '/login.php?lang=pt-BR')
    page.locator('[name=UEmail]').fill(account['email'])
    page.locator('[name=USenha]').fill(password)
    page.locator('[name=remember]').uncheck()
    page.locator('button[name=submit]').click()
    page.wait_for_url('**/home.php')


def check_profile(page, account):
    path = '/u/' + account['username'] if account['username'] else '/user/perfil.php'
    page.locator('.desktop-account-menu > summary').click()
    link = page.get_by_role('link', name='Ver meu perfil', exact=True)
    expect(link).to_have_attribute('href', path)
    with page.expect_response(lambda r: urlsplit(r.url).path == path and r.request.is_navigation_request()) as profile:
        link.click()
    assert profile.value.status == 200
    expect(page.get_by_role('heading', name=account['name'], exact=True)).to_be_visible()
    expect(page.locator('.profile-primary-action a[href="/user/edit-profile.php"]')).to_be_visible()
    if account['username']:
        expect(page.locator('.profile-handle')).to_have_text('@' + account['username'])
    else:
        assert 'no-store' in profile.value.headers['cache-control']
        expect(page.locator('.profile-handle, [data-copy-profile-link]')).to_have_count(0)

    page.set_viewport_size({'width': 390, 'height': 844})
    mobile_link = page.locator('.mobile-profile-tab')
    expect(mobile_link).to_have_attribute('href', path)
    with page.expect_response(lambda r: urlsplit(r.url).path == path and r.request.is_navigation_request()) as profile:
        mobile_link.click()
    assert profile.value.status == 200
    expect(page.get_by_role('heading', name=account['name'], exact=True)).to_be_visible()
    page.set_viewport_size({'width': 1440, 'height': 1000})


def check_coach_and_workout(coach, athlete, coach_account, athlete_account, title):
    coach.goto(BASE + TRAINER)
    coach.get_by_role('link', name='Como treinador', exact=True).click()
    coach.get_by_role('button', name='Ativar modo treinador', exact=True).click()
    expect(coach.locator('#coach-overview-title')).to_be_visible()
    expect(coach.locator('.ui-toast[data-type=success]').get_by_text('Modo treinador ativado', exact=False)).to_be_visible()
    assert parse_qs(urlsplit(coach.url).query) == {'context': ['coach'], 'view': ['overview']}

    athlete.goto(BASE + TRAINER + '?' + urlencode({'context': 'athlete', 'trainer_q': coach_account['username']}))
    athlete.locator('form:has(input[name=action][value=request_trainer]) button').click()
    expect(athlete.get_by_text('Solicitação enviada ao treinador.', exact=True)).to_be_visible()

    pending_url = BASE + TRAINER + '?context=coach&view=athletes&filter=pending'
    coach.goto(pending_url)
    row = coach.get_by_role('row', name=athlete_account['name'], exact=False)
    accept = row.get_by_role('button', name='Aceitar atleta', exact=True)
    accept_form = accept.locator('xpath=ancestor::form')
    stale_form = accept_form.evaluate("form => Object.fromEntries(new FormData(form))")
    del stale_form['_idempotency_key']
    accept.click()
    expect(coach.locator('#coach-athletes-title')).to_be_visible()
    expect(coach.get_by_text('Vínculo aceito.', exact=True)).to_be_visible()
    assert parse_qs(urlsplit(coach.url).query) == {
        'context': ['coach'], 'view': ['athletes'], 'accepted': [stale_form['idvinculo']],
    }
    expect(row.locator('.coach-athlete-actions a')).to_be_visible()
    expect(coach.locator('.coach-athlete-table tbody tr').first).to_contain_text(athlete_account['name'])
    expect(accept).to_have_count(0)
    page_links = coach.locator('.coach-pagination')
    page_links.get_by_role('link', name='2', exact=True).click()
    expect(page_links.locator('[aria-current=page]')).to_have_text('2')
    expect(row).to_have_count(0)
    expect(coach.locator('.coach-athlete-table tbody tr')).to_have_count(1)
    page_links.get_by_role('link', name='1', exact=True).click()
    expect(row).to_be_visible()

    stale = coach.request.post(pending_url, form=stale_form, max_redirects=0)
    assert stale.status == 200 and stale.url == pending_url
    assert 'id="coach-athletes-title"' in stale.text()
    assert 'Convite não encontrado.' in stale.text()
    print('P3: ativação, aceite, confirmação e contexto preservado em caso de erro')

    row.get_by_role('link', name=athlete_account['name'], exact=True).click()
    coach.locator('[data-open-prescription]').first.click()
    form = coach.locator('.trainer-prescription-form')
    expect(form).to_be_visible()
    workout_date = form.locator('[name=data_treino]').input_value()
    result = coach.request.post(coach.url, form={
        'csrf_token': form.locator('[name=csrf_token]').input_value(),
        'action': 'create_prescription',
        'submit_mode': 'publish',
        'idatleta': form.locator('[name=idatleta]').input_value(),
        'titulo': title,
        'data_treino': workout_date,
        'rows[0][nome]': 'Agachamento',
        'rows[0][series]': '1',
        'rows[0][repeticoes]': '10',
    })
    assert result.ok and 'Treino publicado no calendário do atleta.' in result.text()

    agenda_url = BASE + '/user/agenda-mensal.php?month=' + workout_date[:7]
    assert athlete.goto(agenda_url).ok
    event = athlete.locator('.monthly-event.is-trainer').filter(has_text=title)
    expect(event).to_be_visible()
    event.locator('summary').click()
    event.locator('[data-start-scheduled-workout]').click()
    expect(athlete.locator('.session-exercise').get_by_text('Agachamento', exact=True)).to_be_visible()
    with athlete.expect_response(lambda r: '/function/treino_sessao.php' in r.url and r.request.method == 'POST') as marked:
        athlete.locator('[data-mark-all-workout]').click()
    assert marked.value.json()['ok']
    athlete.locator('[data-finish-workout-session]').click()
    finish_start = athlete.locator('[data-finish-start]')
    finish_end = athlete.locator('[data-finish-end]')
    end = datetime.fromisoformat(finish_end.input_value())
    finish_start.fill((end - timedelta(minutes=2)).isoformat(timespec='minutes'))
    with athlete.expect_response(lambda r: '/function/treino_sessao.php' in r.url and r.request.method == 'POST') as finished:
        athlete.locator('[data-confirm-workout-finish]').click()
    activity_id = finished.value.json()['activity_id']
    assert activity_id
    expect(athlete.locator('[data-workout-complete-modal]')).to_be_visible()
    athlete.goto(agenda_url)
    completed = athlete.locator('.monthly-event.is-trainer.is-completed').filter(has_text=title)
    expect(completed).to_be_visible()
    assert athlete.goto(BASE + '/user/atividades.php?' + urlencode({'q': title})).ok
    entry = athlete.locator(f'#historico [data-activity-id="{activity_id}"]')
    expect(entry).to_be_visible()
    expect(entry).to_have_attribute('data-activity-title', title)


def main():
    assert urlsplit(BASE).hostname in {'localhost', '127.0.0.1', '::1'}, 'Use um servidor local.'
    fixture = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8'))
    accounts = fixture['accounts']
    with sync_playwright() as playwright:
        engine = getattr(playwright, os.environ.get('STRIDEBR_BROWSER_ENGINE', 'chromium'))
        browser = engine.launch(headless=True)
        options = dict(viewport={'width': 1440, 'height': 1000}, locale='pt-BR',
                       timezone_id='America/Sao_Paulo', service_workers='block',
                       extra_http_headers={'Accept-Language': 'pt-BR'})
        coach = browser.new_page(**options)
        athlete = browser.new_page(**options)
        assert coach.request.get(BASE + '/user/perfil.php').status == 404
        login(coach, accounts['coach'], fixture['password'])
        login(athlete, accounts['athlete'], fixture['password'])
        check_profile(athlete, accounts['athlete'])
        check_profile(coach, accounts['coach'])
        assert athlete.request.get(BASE + '/u/' + accounts['coach']['username']).status == 404
        print('P2: desktop e celular, perfil próprio com e sem @, acesso de terceiros preservado')
        check_coach_and_workout(coach, athlete, accounts['coach'], accounts['athlete'], fixture['workout'])
        print('Treino prescrito publicado, concluído na Agenda e registrado no Histórico')
        browser.close()


if __name__ == '__main__':
    main()

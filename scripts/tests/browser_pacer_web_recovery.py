"""Exercise Pacer recovery against the local Round 4 QA fixture."""
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

from browser_dec26_web_repairs import BASE, goto, screenshot, session

PACER = '/user/pacer.php'
TEXT = {
    'pt-BR': {
        'gap': 'Segmento 2 — Comece em zero e ligue os segmentos sem lacunas ou sobreposição.',
        'hr': 'Informe uma frequência cardíaca máxima maior que a mínima.',
        'server': 'Não foi possível salvar a estratégia.',
        'session': 'Sua sessão precisa ser renovada.',
        'network': 'Não foi possível confirmar o salvamento.',
        'duplicate': 'O envio já foi recebido.',
        'saved': 'Estratégia de pace salva.',
    },
    'en': {
        'gap': 'Segment 2 — Start at zero and join segments without gaps or overlaps.',
        'hr': 'Enter a maximum heart rate greater than the minimum.',
        'server': 'Could not save the strategy.',
        'session': 'Your session needs to be renewed.',
        'network': 'Saving could not be confirmed.',
        'duplicate': 'This submission was already received.',
        'saved': 'Pacing strategy saved.',
    },
}


def snapshot(form):
    return form.evaluate("""form => Object.fromEntries([...new FormData(form)].filter(([key]) =>
        !['csrf_token', '_idempotency_key', 'action'].includes(key)))""")


def post_to_pacer(response):
    return response.request.method == 'POST' and urlsplit(response.url).path == PACER


def submit(page, form, status, native=False):
    with page.expect_response(post_to_pacer) as result:
        if native:
            form.evaluate('form => HTMLFormElement.prototype.submit.call(form)')
        else:
            form.locator('button[type=submit]').click()
    assert result.value.status == status, result.value.status


def fill_custom(form, name):
    form.locator('[name=name]').fill(name)
    form.locator('[name=sport]').select_option('m_corrida')
    form.locator('[name=target_distance_km]').fill('10')
    form.locator('[name=target_time]').fill('54:20')
    form.locator('[name=strategy]').select_option('custom')
    form.locator('[name=goal_mode][value=best_effort]').check()
    form.locator('.pacer-advanced summary').click()
    form.locator('[name=clock_mode]').select_option('moving')
    form.locator('[name=tolerance_s_per_km]').fill('23')
    form.locator('[data-add-pacer-segment]').click()
    values = [
        {'start_km': '0', 'end_km': '5', 'pace': '5:33', 'tolerance': '12', 'hr_floor': '125', 'hr_ceiling': '148'},
        {'start_km': '6', 'end_km': '10', 'pace': '5:19', 'tolerance': '14', 'hr_floor': '130', 'hr_ceiling': '152'},
    ]
    for index, segment in enumerate(values):
        for field, value in segment.items():
            form.locator(f'[name="segments[{index}][{field}]"]').fill(value)


def assert_error(error, message):
    expect(error).to_contain_text(message)
    expect(error).to_have_attribute('role', 'alert')
    expect(error).to_be_focused()
    contrast = error.evaluate("""element => {
        const luminance = color => color.match(/[0-9]+/g).slice(0, 3).map(channel => {
            const value = Number(channel) / 255;
            return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
        }).reduce((sum, value, index) => sum + value * [0.2126, 0.7152, 0.0722][index], 0);
        const style = getComputedStyle(element);
        const values = [luminance(style.color), luminance(style.backgroundColor)];
        return (Math.max(...values) + 0.05) / (Math.min(...values) + 0.05);
    }""")
    assert contrast >= 4.5, contrast


def run(page, locale, baseline, database_failure):
    messages = TEXT[locale]
    name = f'QA Pacer {locale} {uuid4().hex[:7]}'
    goto(page, PACER + '?new=1')
    form = page.locator('[data-pacer-form]')
    fill_custom(form, name)
    preview = form.locator('.pacer-preview-error')
    draft = snapshot(form)
    if baseline:
        expect(preview).to_be_visible()
        submit(page, form, 200, native=True)
        expect(page.locator('.pacer-error[role=alert]')).to_contain_text('sem gaps ou sobreposição.')
        expect(form.locator('[name=strategy]')).not_to_have_value('custom')
        assert snapshot(form) != draft
        screenshot(page, f'pacer-{locale}-rejeicao')
        print(f'BASELINE {locale}: rejeição em português e perda do rascunho', flush=True)
        return

    expect(preview).to_contain_text(messages['gap'])
    submit(page, form, 422)
    error = page.locator('[data-pacer-save-error]')
    assert_error(error, messages['gap'])
    assert snapshot(form) == draft
    segment_start = form.locator('[name="segments[1][start_km]"]')
    expect(segment_start).to_have_attribute('aria-invalid', 'true')
    expect(segment_start).to_have_attribute('aria-describedby', 'pacer-save-error')
    screenshot(page, f'pacer-{locale}-rejeicao')
    segment_start.fill('5')
    expect(error).to_be_hidden()

    if database_failure:
        form.locator('[name=name]').fill('QA Pacer - forced write failure ' + name)
        failed_draft = snapshot(form)
        submit(page, form, 500)
        assert_error(error, messages['server'])
        expect(error).not_to_contain_text('QA test write error')
        assert snapshot(form) == failed_draft
        screenshot(page, f'pacer-{locale}-falha-servidor')
        form.locator('[name=name]').fill(name)

    draft = snapshot(form)
    def stop_post(route):
        if route.request.method == 'POST':
            route.abort('failed')
        else:
            route.fallback()

    page.route('**/user/pacer.php?new=1', stop_post)
    form.locator('button[type=submit]').click()
    assert_error(error, messages['network'])
    assert snapshot(form) == draft
    screenshot(page, f'pacer-{locale}-falha-conexao')
    page.unroute('**/user/pacer.php?new=1', stop_post)

    form.locator('[name=csrf_token]').evaluate("field => field.value = 'invalid-qa-token'")
    submit(page, form, 403)
    assert_error(error, messages['session'])
    assert snapshot(form) == draft
    with page.expect_response('**/api/web-session.php') as renewed:
        submit(page, form, 200)
    assert renewed.value.ok
    page.wait_for_url('**/user/pacer.php?edit=*')
    first_edit = page.url
    expect(page.locator('.pacer-card.is-active')).to_contain_text(name)
    expect(page.get_by_text(messages['saved'], exact=True).first).to_be_visible()
    expect(form.locator('[name=strategy]')).to_have_value('custom')
    expect(form.locator('[name="segments[1][start_km]"]')).to_have_value('5')
    expect(form.locator('[name="segments[1][hr_ceiling]"]')).to_have_value('152')
    screenshot(page, f'pacer-{locale}-salvo')

    form.locator('[name=strategy]').select_option('negative_split')
    form.locator('.pacer-advanced summary').click()
    form.locator('[name=progression_percent]').fill('16.5')
    form.locator('[name=segment_distance_m]').fill('1600')
    form.locator('[name=heart_rate_floor_bpm]').fill('140')
    form.locator('[name=heart_rate_ceiling_bpm]').fill('140')
    form.locator('[name=name]').fill(name + ' edited')
    edit_draft = snapshot(form)
    assert edit_draft['generated_options_changed'] == '1'
    submit(page, form, 422, native=True)
    assert_error(error, messages['hr'])
    assert snapshot(form) == edit_draft
    expect(form.locator('.pacer-advanced')).to_have_attribute('open', '')
    expect(form.locator('[name=heart_rate_ceiling_bpm]')).to_have_attribute('aria-invalid', 'true')
    screenshot(page, f'pacer-{locale}-edicao-rejeitada')

    form.locator('[name=heart_rate_ceiling_bpm]').fill('163')
    submit(page, form, 200)
    expect(page.get_by_text(messages['saved'], exact=True).first).to_be_visible()
    assert page.url == first_edit
    expect(form.locator('[name=strategy]')).to_have_value('negative_split')
    expect(form.locator('[name=progression_percent]')).to_have_value('16.5')
    expect(form.locator('[name=segment_distance_m]')).to_have_value('1600')
    print(f'PASS {locale}: prévia, criação, 422 com foco, 403, rede, edição nativa e reenvio', flush=True)


def duplicate_after_lost_response(page, locale):
    goto(page, PACER + '?new=1')
    form = page.locator('[data-pacer-form]')
    error = page.locator('[data-pacer-save-error]')
    name = f'QA Pacer lost response {locale} {uuid4().hex[:7]}'
    form.locator('[name=name]').fill(name)

    def lose_response(route):
        if route.request.method != 'POST':
            route.fallback()
            return
        response = route.fetch(max_redirects=0)
        assert response.ok and response.json()['ok']
        route.abort('failed')

    page.route('**/user/pacer.php?new=1', lose_response)
    form.locator('button[type=submit]').click()
    assert_error(error, TEXT[locale]['network'])
    page.unroute('**/user/pacer.php?new=1', lose_response)
    submit(page, form, 409)
    assert_error(error, TEXT[locale]['duplicate'])
    expect(form.locator('[name=name]')).to_have_value(name)
    goto(page, PACER)
    expect(page.locator('.pacer-card').filter(has_text=name)).to_have_count(1)
    print(f'PASS {locale}: resposta perdida após commit sem duplicação', flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('fixture', type=Path)
    parser.add_argument('--baseline', action='store_true')
    parser.add_argument('--database-failure', action='store_true')
    parser.add_argument('--engine', choices=('chromium', 'firefox'), default='chromium')
    args = parser.parse_args()
    assert urlsplit(BASE).hostname in ('127.0.0.1', 'localhost', '::1')
    fixtures = json.loads(args.fixture.read_text())
    with sync_playwright() as playwright:
        binary = os.getenv('STRIDEBR_FIREFOX_BIN') if args.engine == 'firefox' else None
        browser = getattr(playwright, args.engine).launch(**({'executable_path': binary} if binary else {}))
        for locale, width, height, theme, actor in [
            ('pt-BR', 1366, 900, 'light', 'athlete'),
            ('en', 390, 844, 'dark', 'empty'),
        ]:
            context, page = session(browser, fixtures['accounts'][actor], locale, {'width': width, 'height': height}, theme)
            run(page, locale, args.baseline, args.database_failure)
            if not args.baseline:
                duplicate_after_lost_response(page, locale)
            context.close()
        browser.close()


if __name__ == '__main__':
    main()

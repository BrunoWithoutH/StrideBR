#!/usr/bin/env python3
"""Run against disposable data seeded by fixture_routes_library_review.php."""

import os

from playwright.sync_api import expect, sync_playwright

from browser_support import browser_executable

BASE_URL = os.environ['STRIDEBR_TEST_URL'].rstrip('/')


def open_page(page, path):
    response = page.goto(BASE_URL + path)
    assert response is not None and response.status == 200, path


def sign_in(browser, account, locale):
    context = browser.new_context(locale=locale)
    context.route('**/*', lambda route: route.continue_()
                  if route.request.url.startswith(BASE_URL + '/') else route.abort())
    context.add_cookies([{'name': 'stridebr_locale_mode', 'value': locale, 'url': BASE_URL}])
    page = context.new_page()
    open_page(page, '/login.php')
    page.locator('[name=UEmail]').fill(account + '@example.invalid')
    page.locator('[name=USenha]').fill('Routes-Fixture-Test-42!')
    page.locator('.auth-modern-form button[type=submit]').click()
    page.wait_for_url('**/home.php')
    return page


with sync_playwright() as playwright:
    browser = playwright.chromium.launch(executable_path=browser_executable(), args=['--no-sandbox'])
    empty = sign_in(browser, 'review_empty', 'pt-BR')
    open_page(empty, '/user/rotas.php')
    expect(empty.locator('.routes-zero-state')).to_be_visible()
    expect(empty.locator('.routes-zero-state a.primary-button')).to_be_visible()
    expect(empty.locator('.route-card')).to_have_count(0)
    empty.context.close()

    for locale, counts in [
        ('pt-BR', ['0 exercícios', '1 exercício', '2 exercícios']),
        ('en', ['0 exercises', '1 exercise', '2 exercises']),
    ]:
        page = sign_in(browser, 'review_route', locale)
        open_page(page, '/user/rotas.php')
        card = page.locator('.route-card').filter(has_text='Private route fixture')
        expect(card).to_be_visible()
        card.get_by_role('link', name='Private route fixture').click()
        expect(page.locator('.route-detail-head h2')).to_have_text('Private route fixture')
        expect(page.locator('select[name=idpacerplan] option').last).to_have_text('QA Active Pacer')

        open_page(page, '/user/biblioteca.php?tab=exercicios&source=personal&q=QA+Review+Catalog')
        summary = page.locator('.exercise-library-summary')
        expect(summary).to_have_text(counts[2])
        expect(page.locator('.exercise-library-row')).to_have_count(2)
        filters = page.locator('[data-exercise-library-filters]')
        for equipment, count in [('halteres', 1), ('barra', 1), ('peso-corporal', 0)]:
            filters.locator('select[name=equipment]').select_option(equipment)
            filters.locator('button[type=submit]').click()
            expect(summary).to_have_text(counts[count])
            expect(page.locator('.exercise-library-row')).to_have_count(count)
        page.context.close()

    print('Rotas vazia, privada e com Pacer ativo. Biblioteca com 0, 1 e 2 resultados em PT-BR e EN.')

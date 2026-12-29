"""Run global UX checks on a loopback QA server with the Round 4 disposable fixture."""
import argparse
import json
import os
from pathlib import Path
import re
from urllib.parse import urlencode, urlsplit

from playwright.sync_api import expect, sync_playwright

from browser_dec26_web_repairs import BASE, goto, session

WIDTHS = (320, 360, 375, 390, 430, 768, 1024, 1280, 1366, 1600)


def routes(fixture):
    activity = fixture['runA']
    schedule = fixture['schedule']
    return {
        'home': '/home.php',
        'history': '/user/atividades.php',
        'preview': '/user/atividades.php?' + urlencode({'activity': activity, 'view': 'preview'}),
        'detail': '/user/atividades.php?' + urlencode({'activity': activity, 'view': 'detail'}),
        'activity-form': '/user/atividades.php?new=1',
        'gps': '/user/gravar-atividade.php',
        'schedules': '/user/cronogramatreinos.php?' + urlencode({'id': schedule, 'view':'week'}),
        'agenda': '/user/agenda-mensal.php',
        'workout-builder': '/user/exerciciostreinomodelo.php?idtreino_modelo=' + fixture['workout'],
        'workouts': '/user/biblioteca.php?tab=treinos',
        'exercises': '/user/biblioteca.php?tab=exercicios',
        'progress': '/user/progresso.php?period=4w&sport=corrida&through=' + fixture['today'],
        'compare': '/user/comparar-atividades.php?' + urlencode({'a':activity, 'b':fixture['runB']}),
        'coach': '/user/treinador.php',
        'people': '/user/amigos.php',
        'pacer': '/user/pacer.php?new=1',
        'routes': '/user/rotas.php',
        'zones': '/user/zonas.php',
        'profile': '/user/perfil.php',
        'preferences': '/user/settings.php',
        'security': '/user/account.php',
        'connections': '/user/settings.php?view=connections',
        'equipment': '/user/equipamentos.php',
        'goals': '/user/metas.php',
        'competitions': '/user/competicoes.php?new=1',
    }


def findings(page, axe_path):
    if axe_path is None:
        return None
    page.evaluate(axe_path.read_text())
    return page.evaluate("""async () => {
        const tags = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];
        const report = await axe.run({runOnly: {type: 'tag', values: tags}, resultTypes: ['violations']});
        return report.violations.map(v => ({
            id:v.id, impact:v.impact, nodes:v.nodes.map(n => ({target:n.target, summary:n.failureSummary}))
        }));
    }""")


def audit(browser, fixture, output, axe_path, engine, profile, surfaces, tag):
    report = []
    public = {'public': '/index.php', 'login': '/login.php', 'signup': '/signup.php'}
    variants = [('pt-BR', 'light', 1600, 900), ('en', 'dark', 390, 844)]
    if profile:
        variants = [v for v in variants if v[0] == profile]
    for locale, theme, width, height in variants:
        context, page = session(browser, fixture['accounts']['athlete'], locale, {'width':width, 'height':height}, theme)
        for group in (routes(fixture), public):
            if group is public:
                context.close()
                context = browser.new_context(locale=locale, viewport={'width':width,'height':height}, service_workers='block')
                context.route('**/*', lambda r: r.continue_() if r.request.url.startswith(BASE + '/') else r.abort())
                context.add_cookies([{'name':'stridebr_theme','value':theme,'url':BASE}, {'name':'stridebr_locale_mode','value':locale,'url':BASE}])
                page = context.new_page()
            for name, path in group.items():
                if surfaces and name not in surfaces:
                    continue
                page.set_viewport_size({'width':width, 'height':height})
                response = page.goto(BASE + path, wait_until='domcontentloaded')
                if not response or not response.ok:
                    report.append({'page':name,'locale':locale,'status':response.status if response else None})
                    continue
                if name in ('preview', 'detail'):
                    expect(page.locator('[data-detail-title]:visible')).to_have_text('Corrida no parque QA')
                    expect(page.locator('[data-detail-content]')).to_be_visible()
                if name == 'pacer':
                    expect(page.locator('[data-pacer-chart-inspector]')).to_be_visible()
                page.screenshot(path=output/f'{engine}-{name}-{locale}-{width}.png', animations='disabled')
                issues = findings(page, axe_path) if engine == 'chromium' else None
                overflow = []
                for size in WIDTHS:
                    page.set_viewport_size({'width':size,'height':844 if size <= 430 else 900})
                    result = page.evaluate("""() => {
                        const difference = document.documentElement.scrollWidth - innerWidth;
                        if (difference <= 1) return null;
                        const controls = [...document.querySelectorAll('main *')].filter(e => {
                            const b = e.getBoundingClientRect();
                            return b.width > innerWidth + 2;
                        }).slice(0,5).map(e => e.classList.value || e.localName);
                        return {difference, controls};
                    }""")
                    if result:
                        overflow.append({'width':size, **result})
                report.append({'page':name,'locale':locale,'theme':theme,'status':response.status,
                               'path':urlsplit(page.url).path,'lang':page.locator('html').get_attribute('lang'),
                               'overflow':overflow,'axe':issues})
        context.close()
    suffix = tag or ('selected' if surfaces else profile or 'all')
    (output/f'audit-{engine}-audit-{suffix}.json').write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(f'{engine}: {len(report)} rotas/variantes, {sum(len(r.get("overflow", [])) for r in report)} combinações com overflow', flush=True)


def journeys(browser, fixture, output, engine, profile):
    for locale, theme, width, height in [('pt-BR', 'light', 1600, 900), ('en', 'dark', 390, 844)]:
        if profile and locale != profile:
            continue
        context, page = session(browser, fixture['accounts']['athlete'], locale, {'width': width, 'height': height}, theme)
        paths = routes(fixture)
        goto(page, paths['home'])
        page.keyboard.press('Tab')
        skip = page.locator('[data-skip-to-content]')
        expect(skip).to_be_focused()
        expect(skip).to_have_text('Skip to main content' if locale == 'en' else 'Ir para o conteúdo principal')
        page.keyboard.press('Enter')
        expect(page.locator('main')).to_be_focused()

        quick = page.locator('.quick-tools-launcher')
        quick.press('Enter')
        tools = page.locator('.quick-tools-panel')
        expect(tools.get_by_role('button', name=re.compile('Close|Fechar'))).to_be_focused()
        page.keyboard.press('Shift+Tab')
        assert tools.evaluate('e => e.contains(document.activeElement)')
        page.keyboard.press('Tab')
        expect(tools.locator('.quick-tools-close')).to_be_focused()
        tools.locator('[data-quick-tool-tab=stopwatch]').press('Enter')
        expect(tools.locator('[data-quick-tool-tab=stopwatch]')).to_have_attribute('aria-pressed', 'true')
        page.keyboard.press('Escape')
        expect(tools).to_be_hidden()
        expect(quick).to_be_focused()
        page.wait_for_function("() => !document.documentElement.classList.contains('ui-modal-scroll-locked')")

        goto(page, paths['history'])
        toggle = page.locator('[data-bulk-toggle]')
        toggle.press('Enter')
        select = page.locator('[data-bulk-select-visible]')
        expect(select).to_be_focused()
        edit = page.locator('[data-bulk-edit]')
        expect(edit).to_be_disabled()
        select.press('Enter')
        expect(edit).to_be_enabled()
        edit.press('Enter')
        dialog = page.locator('[data-bulk-dialog]')
        expect(dialog).to_be_visible()
        expect(dialog.locator('[data-bulk-dialog-close]').first).to_be_focused()
        page.wait_for_function("() => document.documentElement.classList.contains('ui-modal-scroll-locked')")
        submit = dialog.locator('button[type=submit]')
        expect(submit).to_be_disabled()
        visibility = dialog.locator('[name=visibilidade]')
        visibility.select_option(index=1)
        expect(submit).to_be_enabled()
        page.screenshot(path=output/f'{engine}-bulk-dialog-{locale}-{width}.png', animations='disabled')
        page.keyboard.press('Escape')
        expect(dialog).to_be_hidden()
        expect(edit).to_be_focused()
        expect(page.locator('[data-bulk-row-select]:checked').first).to_be_checked()
        edit.press('Enter')
        expect(submit).to_be_disabled()
        page.keyboard.press('Escape')
        expect(edit).to_be_focused()
        page.keyboard.press('Escape')
        expect(toggle).to_be_focused()
        expect(page.locator('[data-bulk-toolbar]')).to_be_hidden()

        row = page.locator(f'[data-open-activity-detail="{fixture["runA"]}"]')
        row.press('Enter')
        panel = page.locator('[data-activity-detail-panel]')
        expect(panel.locator('[data-detail-title]')).to_have_text('Corrida no parque QA')
        expect(panel).to_have_attribute('role', 'dialog' if width < 901 else 'region')
        if width < 901:
            expect(panel.locator('[data-close-activity-detail]')).to_be_focused()
            page.wait_for_function("() => document.documentElement.classList.contains('ui-modal-scroll-locked')")
            page.keyboard.press('Shift+Tab')
            assert panel.evaluate('e => e.contains(document.activeElement)')
        else:
            page.wait_for_function("() => !document.documentElement.classList.contains('ui-modal-scroll-locked')")
        panel.locator('[data-open-full-activity-details]').press('Enter')
        expect(panel).to_have_attribute('role', 'region')
        page.wait_for_function("() => !document.documentElement.classList.contains('ui-modal-scroll-locked')")
        expect(page.locator('[data-activity-detail-view]')).to_be_visible()

        goto(page, paths['history'])
        row.press('Enter')
        expect(panel).to_be_visible()
        panel.locator('[data-close-activity-detail]').press('Enter')
        expect(panel).to_be_hidden()
        expect(row).to_be_focused()

        focus = page.locator('[data-bulk-toggle]')
        focus.focus()
        page.evaluate("""() => {
            window.qaConfirm = StrideBRUI.confirm('QA', {title: 'QA dialog', danger: true});
        }""")
        confirm = page.get_by_role('dialog', name='QA dialog')
        expect(confirm.locator('.ui-confirm-cancel')).to_be_focused()
        page.keyboard.press('Escape')
        expect(confirm).to_be_hidden()
        expect(focus).to_be_focused()
        assert page.evaluate('window.qaConfirm') is False

        goto(page, paths['progress'])
        coverage = page.locator('.progress-kpi-coverage')
        expect(coverage).to_have_count(3)
        values = ['Recorded in 2 of 3 activities', 'Recorded in 3 of 3 activities', 'Distance and time in 2 of 3 activities'] if locale == 'en' else [
            'Registrado em 2 de 3 atividades', 'Registrado em 3 de 3 atividades', 'Distância e tempo em 2 de 3 atividades']
        expect(coverage).to_have_text(values)
        expect(page.locator('.progress-kpi-strip strong').nth(2)).to_have_text(re.compile(r'5:24\s*/km'))

        goto(page, paths['pacer'])
        slider = page.locator('[data-pacer-chart-distance]')
        expect(slider).to_be_visible()
        expect(page.locator('html')).to_have_attribute('lang', locale)
        before = slider.get_attribute('aria-valuetext')
        slider.press('ArrowRight')
        expect(slider).not_to_have_attribute('aria-valuetext', before)
        expect(page.locator('.pacer-preview-table th[scope=col]')).to_have_count(4)
        help_button = page.locator('[data-pacer-help-open]')
        help_button.press('Enter')
        help_dialog = page.locator('[data-pacer-help-dialog]')
        expect(help_dialog).to_be_visible()
        expect(help_dialog.locator('[data-pacer-help-close]')).to_be_focused()
        page.set_viewport_size({'width': 768, 'height': 360})
        assert help_dialog.evaluate('e => e.getBoundingClientRect().bottom <= innerHeight + 1')
        page.keyboard.press('Escape')
        expect(help_button).to_be_focused()
        if width < 901:
            page.set_viewport_size({'width': width, 'height': height})
            context.add_init_script("Object.defineProperty(navigator, 'standalone', {value: true})")
            page.emulate_media(reduced_motion='reduce')
            goto(page, paths['home'])
            expect(page.locator('html')).to_have_class(re.compile(r'\bis-standalone\b'))
            expect(page.locator('.mobile-bottom-nav .mobile-nav-item:visible')).to_have_count(5)
            quick = page.locator('.quick-tools-launcher')
            quick.press('Enter')
            expect(tools).to_be_visible()
            assert tools.evaluate('element => getComputedStyle(element).animationName') == 'none'
            page.keyboard.press('Escape')
            expect(quick).to_be_focused()
        context.close()
        print(f'PASS {engine}: teclado, seleção, prévia, confirmação, Progresso e Pacer ({locale}, {width}px)', flush=True)


def contextual_evidence(browser, fixture, output, engine):
    context, page = session(browser, fixture['accounts']['empty'], 'pt-BR', {'width': 320, 'height': 720}, 'dark')
    for name, path in {'home': '/home.php', 'history': '/user/atividades.php', 'library': '/user/biblioteca.php',
                       'progress': '/user/progresso.php', 'routes': '/user/rotas.php', 'pacer': '/user/pacer.php'}.items():
        goto(page, path)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth + 1'), name
        page.screenshot(path=output/f'{engine}-empty-{name}-pt-BR-320.png', animations='disabled')
    context.close()
    print(f'PASS {engine}: seis superfícies sem dados, 320px', flush=True)

    for locale, theme, width, height in [('pt-BR', 'light', 1600, 900), ('en', 'dark', 390, 844)]:
        context, page = session(browser, fixture['accounts']['athlete'], locale, {'width': width, 'height': height}, theme)
        goto(page, '/user/atividades.php')
        page.locator('[data-bulk-toggle]').click()
        page.locator('[data-bulk-select-visible]').click()
        page.locator('[data-bulk-edit]').click()
        dialog = page.locator('[data-bulk-dialog]')
        expect(dialog).to_be_visible()
        dialog.locator('[name=visibilidade]').select_option(index=1)
        page.screenshot(path=output/f'{engine}-bulk-dialog-{locale}-{width}.png', animations='disabled')
        context.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('fixture', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--engine', choices=['chromium','firefox'], default='chromium')
    parser.add_argument('--mode', choices=['audit','journeys','evidence'], default='audit')
    parser.add_argument('--locale', choices=['pt-BR','en'])
    parser.add_argument('--surface', action='append', help='Capture only the named surfaces.')
    parser.add_argument('--tag', choices=['detail-ready', 'compare-ready'])
    parser.add_argument('--axe', type=Path)
    args = parser.parse_args()
    assert urlsplit(BASE).hostname in ('localhost','127.0.0.1','::1')
    fixture = json.loads(args.fixture.read_text())
    args.output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as driver:
        binary = os.getenv('STRIDEBR_FIREFOX_BIN')
        opts = {'executable_path':binary} if args.engine == 'firefox' and binary else {}
        browser = getattr(driver,args.engine).launch(**opts)
        if args.mode == 'journeys':
            journeys(browser, fixture, args.output, args.engine, args.locale)
        elif args.mode == 'evidence':
            contextual_evidence(browser, fixture, args.output, args.engine)
        else:
            audit(browser, fixture, args.output, args.axe, args.engine, args.locale, args.surface, args.tag)
        browser.close()


if __name__ == '__main__':
    main()

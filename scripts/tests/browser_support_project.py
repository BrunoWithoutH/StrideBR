"""Run with Playwright, STRIDEBR_PHP_BIN (optional), and a migrated disposable DB.

Pass the email of a verified alphaTestUser on that database as the only argument.
Use an empty STRIDEBR_ENV_FILE to keep the local app configuration isolated.
"""

import binascii
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[2]
SUPPORT = '/pages/about/support-project.php'
KEY = 'apoio@example.invalid'
CHECKOUT = 'https://checkout.example.invalid/stridebr'
DISABLED = 'O apoio financeiro está indisponível no momento.'


def field(tag, value):
    return f'{tag}{len(value):02}{value}'


def pix_payload(key=KEY, amount='', reference='***', method='11'):
    account = field('00', 'br.gov.bcb.pix') + field('01', key)
    payload = (
        '000201' + field('01', method) + field('26', account)
        + '520400005303986' + amount + '5802BR'
        + field('59', 'STRIDEBR TESTE') + field('60', 'CIDADE TESTE')
        + field('62', field('05', reference)) + '6304'
    )
    return payload + f'{binascii.crc_hqx(payload.encode("ascii"), 0xffff):04X}'


@contextmanager
def app(values):
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    base = f'http://127.0.0.1:{port}'
    with tempfile.TemporaryDirectory(prefix='stridebr-support-') as directory:
        env_file = Path(directory, 'empty.env')
        env_file.touch()
        env = {
            **os.environ,
            'STRIDEBR_ENV_FILE': str(env_file),
            'STRIDEBR_APP_ENV': 'development',
            'STRIDEBR_APP_URL': base,
            'STRIDEBR_ADS_ENABLED': '0',
            'STRIDEBR_DONATION_ENABLED': '1',
            'STRIDEBR_DONATION_PIX_KEY': '',
            'STRIDEBR_DONATION_PIX_PAYLOAD': '',
            'STRIDEBR_DONATION_PIX_NAME': '',
            'STRIDEBR_DONATION_URL': '',
            **values,
        }
        with tempfile.TemporaryFile() as logs:
            php = os.environ.get('STRIDEBR_PHP_BIN', 'php')
            server = subprocess.Popen(
                [php, '-d', f'session.save_path={directory}', '-S', f'127.0.0.1:{port}', '-t', 'public'],
                cwd=ROOT, env=env, stdout=logs, stderr=logs,
            )
            try:
                for _ in range(60):
                    try:
                        with urlopen(base + SUPPORT, timeout=2):
                            break
                    except URLError:
                        if server.poll() is not None:
                            break
                        time.sleep(.05)
                else:
                    raise AssertionError('PHP não respondeu')
                assert server.poll() is None, 'PHP encerrou antes do teste'
                yield base
            except Exception:
                logs.seek(0)
                print(logs.read().decode(errors='replace')[-4000:], file=sys.stderr)
                raise
            finally:
                if server.poll() is None:
                    server.terminate()
                server.wait(timeout=5)


def login(page, base, email):
    page.goto(base + '/login.php?lang=pt-BR')
    page.locator('[name=UEmail]').fill(email)
    page.locator('[name=USenha]').fill('Alpha-test-password-123')
    page.locator('[name=remember]').uncheck()
    page.locator('button[name=submit]').click()
    page.wait_for_url('**/home.php')


def check_footer(page, base, path, enabled):
    assert page.goto(base + path).ok
    link = page.locator(f'a[href="{SUPPORT}"]')
    expect(link).to_have_count(int(enabled))
    if enabled:
        expect(link).to_have_text('Apoie o StrideBR')
        expect(link.locator('xpath=..').locator('h4')).to_have_text('Projeto')
        link.click()
        expect(page).to_have_url(base + SUPPORT)


def check_methods(page, pix, checkout, payload):
    expect(page.locator('.support-project-method h2')).to_have_text(
        (['Pix direto'] if pix else []) + (['Mercado Pago'] if checkout else [])
    )
    expect(page.get_by_text(DISABLED, exact=True)).to_have_count(int(not (pix or checkout)))
    expect(page.get_by_role('button', name='Copiar chave')).to_have_count(int(pix))
    expect(page.get_by_role('button', name='Copiar código Pix')).to_have_count(int(payload))
    expect(page.locator('[data-donation-pix-qr]')).to_have_count(int(payload))
    expect(page.locator('[data-donation-pix]')).to_have_count(int(pix))
    expect(page.locator('[data-donation-pix-payload]')).to_have_count(int(payload))
    if pix:
        expect(page.locator('[data-donation-pix]')).to_have_text(KEY)
    link = page.get_by_role('link', name='Apoiar pelo Mercado Pago')
    expect(link).to_have_count(int(checkout))
    if checkout:
        expect(link).to_have_attribute('href', CHECKOUT)
        expect(page.get_by_text('Escolha Pix ou cartão no checkout externo do Mercado Pago.')).to_be_visible()


def check_copy_and_qr(page, payload):
    canvas = page.get_by_role('img', name='QR Code Pix de valor livre')
    expect(canvas).to_be_visible()
    assert canvas.evaluate("""(el, expected) => {
        const { QRCode, ErrorCorrectLevel } = window.StrideBRQR
        const qr = new QRCode(-1, ErrorCorrectLevel.M)
        qr.addData(expected)
        qr.make()
        const count = qr.getModuleCount()
        const scale = el.width / (count + 8)
        const ctx = el.getContext('2d')
        const pixels = ctx.getImageData(0, 0, el.width, el.height).data
        const shade = (column, row) => pixels[(row * el.width + column) * 4]
        if (!Number.isInteger(scale) || shade(0, 0) !== 255) return false
        for (let row = 0; row < count; row++) {
            for (let column = 0; column < count; column++) {
                const actual = shade((column + 4) * scale, (row + 4) * scale)
                if (actual !== (qr.isDark(row, column) ? 0 : 255)) return false
            }
        }
        return true
    }""", payload)
    assert page.locator('[data-donation-pix-payload]').text_content() == payload
    page.get_by_role('button', name='Copiar chave').click()
    page.get_by_role('button', name='Copiar código Pix').click()
    assert page.evaluate('window.copiedText') == [KEY, payload]
    expect(page.get_by_role('status')).to_have_text('Copiado')


def main(email):
    assert os.environ.get('STRIDEBR_DB_NAME', '').endswith('_test') and email.endswith('@alpha-test.invalid')
    valid = pix_payload()
    pix = {'STRIDEBR_DONATION_PIX_KEY': KEY}
    checkout = {'STRIDEBR_DONATION_URL': CHECKOUT}
    payload = {'STRIDEBR_DONATION_PIX_PAYLOAD': valid}
    cases = [
        ('flag desligada', {**pix, **payload, **checkout, 'STRIDEBR_DONATION_ENABLED': '0'}, False, False, False),
        ('sem meios', {}, False, False, False),
        ('só Pix', pix, True, False, False),
        ('só link', checkout, False, True, False),
        ('ambos com QR', {**pix, **payload, **checkout, 'STRIDEBR_DONATION_PIX_NAME': 'Recebedor de teste'}, True, True, True),
        ('URL HTTP', {'STRIDEBR_DONATION_URL': 'http://checkout.example.invalid'}, False, False, False),
        ('URL malformada com Pix válido', {**pix, 'STRIDEBR_DONATION_URL': 'https://'}, True, False, False),
        ('chave simples no payload', {**pix, 'STRIDEBR_DONATION_PIX_PAYLOAD': KEY}, True, False, False),
        ('payload no campo da chave', {'STRIDEBR_DONATION_PIX_KEY': valid, **payload}, False, False, False),
        ('payload sem chave', payload, False, False, False),
        ('CRC inválido', {**pix, 'STRIDEBR_DONATION_PIX_PAYLOAD': valid[:-4] + '0000'}, True, False, False),
        ('referência inválida', {**pix, 'STRIDEBR_DONATION_PIX_PAYLOAD': pix_payload(reference='?')}, True, False, False),
        ('payload de outra chave', {**pix, 'STRIDEBR_DONATION_PIX_PAYLOAD': pix_payload(key='outra@example.invalid')}, True, False, False),
        ('payload com valor fixo', {**pix, 'STRIDEBR_DONATION_PIX_PAYLOAD': pix_payload(amount='54041.00')}, True, False, False),
    ]
    with sync_playwright() as playwright:
        browser = getattr(playwright, os.environ.get('STRIDEBR_BROWSER_ENGINE', 'chromium')).launch()
        for label, settings, has_pix, has_checkout, has_payload in cases:
            with app(settings) as base:
                context = browser.new_context(locale='pt-BR', viewport={'width': 1440, 'height': 900}, service_workers='block')
                context.route('**/*', lambda route: route.continue_() if route.request.url.startswith(base + '/') else route.abort())
                context.add_init_script("""
                    window.copiedText = []
                    Object.defineProperty(navigator, 'clipboard', {
                        value: {writeText: async text => window.copiedText.push(text)}
                    })
                """)
                page = context.new_page()
                enabled = has_pix or has_checkout
                check_footer(page, base, '/?lang=pt-BR', enabled)
                if not enabled:
                    assert page.goto(base + SUPPORT).ok
                check_methods(page, has_pix, has_checkout, has_payload)

                if label in ('ambos com QR', 'flag desligada', 'sem meios'):
                    page.set_viewport_size({'width': 320, 'height': 800})
                    check_footer(page, base, '/', enabled)
                    if has_payload:
                        check_copy_and_qr(page, valid)
                        expect(page.get_by_text('Recebedor de teste')).to_be_visible()
                        assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth')
                    login(page, base, email)
                    for width in (320, 1440):
                        page.set_viewport_size({'width': width, 'height': 900})
                        check_footer(page, base, '/home.php', enabled)
                context.close()
                print(f'OK {label}', flush=True)
        browser.close()


if __name__ == '__main__':
    main(sys.argv[1])

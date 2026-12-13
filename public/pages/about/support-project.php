<?php

declare(strict_types=1);

require_once dirname(__DIR__, 3) . '/src/includes/app.php';
require_once dirname(__DIR__, 3) . '/src/function/monetization.php';

$pageTitle = 'Apoie o StrideBR';
$pageDescription = 'Apoio voluntário para ajudar a manter a infraestrutura e o desenvolvimento do StrideBR.';
$donationsEnabled = stridebr_donation_enabled();
$pixKey = $donationsEnabled ? stridebr_donation_pix_key() : '';
$pixName = $donationsEnabled ? stridebr_donation_pix_name() : '';
$donationUrl = $donationsEnabled ? stridebr_donation_url() : '';

$pixPayload = stridebr_donation_pix_payload($pixKey);
$copyLocale = stridebr_html_lang();

ob_start();
?>
<p class="static-lead">Seu apoio ajuda a manter a hospedagem e o desenvolvimento independente do StrideBR. A contribuição é voluntária.</p>

<?php if ($pixKey !== ''): ?>
    <section class="support-project-method" aria-labelledby="support-project-pix-title">
        <h2 id="support-project-pix-title">Pix direto</h2>
        <?php if ($pixName !== ''): ?>
            <p>Favorecido: <strong><?php echo stridebr_e($pixName); ?></strong></p>
        <?php endif; ?>
        <p class="support-project-copy">
            <code data-donation-pix><?php echo stridebr_e($pixKey); ?></code>
            <button type="button" class="secondary-button" data-copy-donation-pix lang="<?php echo stridebr_e($copyLocale); ?>" aria-describedby="support-project-copy-status"><?php echo stridebr_e(stridebr_t('support_project.copy_key')); ?></button>
        </p>
        <?php if ($pixPayload !== ''): ?>
            <canvas data-donation-pix-qr hidden role="img" aria-label="QR Code Pix de valor livre"></canvas>
            <h3>Pix Copia e Cola</h3>
            <p class="support-project-copy">
                <code data-donation-pix-payload><?php echo stridebr_e($pixPayload); ?></code>
                <button type="button" class="secondary-button" data-copy-donation-pix-payload lang="<?php echo stridebr_e($copyLocale); ?>" aria-describedby="support-project-copy-status"><?php echo stridebr_e(stridebr_t('support_project.copy_pix_code')); ?></button>
            </p>
            <script src="<?php echo stridebr_e(stridebr_asset('/assets/vendor/qrcode-generator.js')); ?>" defer></script>
        <?php endif; ?>
        <p id="support-project-copy-status" class="visually-hidden" lang="<?php echo stridebr_e($copyLocale); ?>" role="status"></p>
        <script src="<?php echo stridebr_e(stridebr_asset('/assets/js/support-project.js')); ?>" defer></script>
    </section>
<?php endif; ?>

<?php if ($donationUrl !== ''): ?>
    <section class="support-project-method" aria-labelledby="support-project-checkout-title">
        <h2 id="support-project-checkout-title">Mercado Pago</h2>
        <p>Escolha Pix ou cartão no checkout externo do Mercado Pago.</p>
        <a class="primary-button" href="<?php echo stridebr_e($donationUrl); ?>" target="_blank" rel="noopener noreferrer">Apoiar pelo Mercado Pago</a>
    </section>
<?php endif; ?>

<?php if (!$donationsEnabled): ?>
    <p>O apoio financeiro está indisponível no momento.</p>
<?php endif; ?>

<h2>Outras formas de ajudar</h2>
<p>Usar o StrideBR, reportar bugs e sugerir melhorias também ajuda o projeto.</p>
<?php
$pageHtml = (string) ob_get_clean();

require dirname(__DIR__, 3) . '/src/layout/static_page.php';

<?php

declare(strict_types=1);

require_once dirname(__DIR__) . '/src/includes/errors.php';
require_once dirname(__DIR__) . '/src/includes/app.php';
require_once dirname(__DIR__) . '/src/function/monetization.php';

if (stridebr_is_logged_in()) {
    header('Location: /home.php');
    exit;
}

$accountDeleted = (string) ($_GET['conta'] ?? '') === 'excluida';
$pageDescription = stridebr_t('landing.description');
?>
<!DOCTYPE html>
<html lang="<?php echo function_exists('stridebr_html_lang') ? stridebr_e(stridebr_html_lang()) : 'pt-BR'; ?>">
<head>
    <?php if (function_exists('stridebr_ui_boot_script')) echo stridebr_ui_boot_script(); ?>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <meta name="author" content="Bruno Evaristo Pinheiro">
    <?php echo stridebr_seo_head(['title' => stridebr_t('landing.title'), 'description' => $pageDescription, 'path' => '/', 'locale' => stridebr_locale(), 'structured' => stridebr_seo_brand_data(stridebr_locale())]); ?>
    <link rel="icon" type="image/png" href="<?php echo stridebr_e(stridebr_asset('/assets/img/favicon/favicon.png')); ?>">
    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/style.css')); ?>">
    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/index.css')); ?>">
    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/ui-refresh.css')); ?>">
</head>
<body>
<div class="container-fluid">
    <?php require dirname(__DIR__) . '/src/layout/header.php'; ?>
    <main class="main-content">
        <div class="landing-shell">
            <?php require dirname(__DIR__) . '/src/layout/locale_picker.php'; ?>
            <?php if ($accountDeleted): ?><div class="alert alert-success"><?php echo stridebr_e(stridebr_t('landing.account_deleted')); ?></div><?php endif; ?>
            <section class="landing-hero">
                <div class="landing-copy"><span class="landing-eyebrow"><?php echo stridebr_e(stridebr_t('landing.training_activities')); ?></span><h1><span class="landing-brand-name">StrideBR</span> <span><?php echo stridebr_e(stridebr_t('landing.plan_train')); ?><br><?php echo stridebr_e(stridebr_t('landing.log_progress')); ?></span></h1><p><?php echo stridebr_e(stridebr_t('landing.description')); ?></p><div class="landing-actions"><a class="landing-primary" href="/signup.php?lang=<?php echo rawurlencode(stridebr_locale_preference()); ?>"><?php echo stridebr_e(stridebr_t('landing.create_account')); ?></a><a class="landing-secondary" href="/login.php"><?php echo stridebr_e(stridebr_t('landing.sign_in')); ?></a></div></div>
                <div class="landing-principles"><p><?php echo stridebr_e(stridebr_t('landing.principles')); ?></p><span><?php echo stridebr_e(stridebr_t('landing.principles_help')); ?></span></div>
            </section>
            <section class="landing-features"><article><span>01</span><h2><?php echo stridebr_e(stridebr_t('landing.feature_plan')); ?></h2><p><?php echo stridebr_e(stridebr_t('landing.feature_plan_help')); ?></p></article><article><span>02</span><h2><?php echo stridebr_e(stridebr_t('landing.feature_log')); ?></h2><p><?php echo stridebr_e(stridebr_t('landing.feature_log_help')); ?></p></article><article><span>03</span><h2><?php echo stridebr_e(stridebr_t('landing.feature_compare')); ?></h2><p><?php echo stridebr_e(stridebr_t('landing.feature_compare_help')); ?></p></article></section>
            <section class="landing-product-example">
                <div class="landing-example-copy"><span class="landing-eyebrow"><?php echo stridebr_e(stridebr_t('landing.your_week')); ?></span><h2><?php echo stridebr_e(stridebr_t('landing.week_overview')); ?></h2><p><?php echo stridebr_e(stridebr_t('landing.week_help')); ?></p></div>
                <div class="landing-preview" aria-label="<?php echo stridebr_e(stridebr_t('landing.week_overview')); ?>"><div class="landing-preview-head"><span><small><?php echo stridebr_e(stridebr_t('landing.overview')); ?></small><strong><?php echo stridebr_e(stridebr_t('landing.your_week')); ?></strong></span><small><?php echo stridebr_e(stridebr_t('landing.example')); ?></small></div><div class="landing-preview-stats"><span><small><?php echo stridebr_e(stridebr_t('nav.activities')); ?></small><strong>4</strong></span><span><small><?php echo stridebr_e(stridebr_t('progress.time')); ?></small><strong>3h 20min</strong></span><span><small><?php echo stridebr_e(stridebr_t('progress.distance')); ?></small><strong><?php echo stridebr_e(stridebr_format_number(18.6, 1)); ?> km</strong></span></div><div class="landing-preview-chart"><?php foreach ([35, 68, 45, 88, 62, 76, 42] as $offset => $height): ?>
                    <span><i style="height:<?php echo $height; ?>%"></i><small><?php echo stridebr_e(stridebr_weekday_short((new DateTimeImmutable('2026-01-05'))->modify('+' . $offset . ' days'))); ?></small></span>
                <?php endforeach; ?></div></div>
            </section>
        </div>
    </main>
</div>
<?php require dirname(__DIR__) . '/src/layout/footer.php'; ?>
</body>
</html>

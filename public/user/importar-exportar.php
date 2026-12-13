<?php

declare(strict_types=1);

require_once dirname(__DIR__, 2) . '/src/includes/errors.php';
require_once dirname(__DIR__, 2) . '/src/includes/app.php';
$idUsuario = stridebr_require_login();
require_once dirname(__DIR__, 2) . '/src/config/pg_config.php';
require_once dirname(__DIR__, 2) . '/src/function/atividade_modelo.php';

$exchangeSchemaReady = (int) $pdo->query("SELECT CASE WHEN to_regclass('stridebr.atividade_importacoes') IS NULL THEN 0 ELSE 1 END")->fetchColumn() === 1;
if ($exchangeSchemaReady) {
    $recordsStmt = $pdo->prepare("SELECT ra.idregistro, ra.titulo, ra.data_inicio, m.nome AS modalidade_nome, m.slug AS modalidade_slug,
                                         EXISTS (SELECT 1 FROM stridebr.rotas_atividade rota WHERE rota.idregistro = ra.idregistro) AS rota_disponivel,
                                         ai.formato, ai.original_disponivel, ai.rota_importada_disponivel
                                  FROM stridebr.registros_atividade ra
                                  JOIN stridebr.modalidades m ON m.idmodalidade = ra.idmodalidade
                                  LEFT JOIN LATERAL (
                                      SELECT formato,
                                             (arquivo_original IS NOT NULL) AS original_disponivel,
                                             (rota_geojson IS NOT NULL) AS rota_importada_disponivel
                                      FROM stridebr.atividade_importacoes
                                      WHERE idusuario = :usuario_importacao
                                        AND idregistro = ra.idregistro
                                        AND status = 'importado'
                                      ORDER BY data_criacao DESC
                                      LIMIT 1
                                  ) ai ON TRUE
                                  WHERE ra.idusuario = :usuario AND ra.excluido_em IS NULL
                                  ORDER BY ra.data_inicio DESC, ra.idregistro DESC
                                  LIMIT 40");
    $recordsStmt->execute([':usuario' => $idUsuario, ':usuario_importacao' => $idUsuario]);
} else {
    $recordsStmt = $pdo->prepare("SELECT ra.idregistro, ra.titulo, ra.data_inicio, m.nome AS modalidade_nome, m.slug AS modalidade_slug,
                                         EXISTS (SELECT 1 FROM stridebr.rotas_atividade rota WHERE rota.idregistro = ra.idregistro) AS rota_disponivel,
                                         NULL::varchar AS formato, FALSE AS original_disponivel, FALSE AS rota_importada_disponivel
                                  FROM stridebr.registros_atividade ra
                                  JOIN stridebr.modalidades m ON m.idmodalidade = ra.idmodalidade
                                  WHERE ra.idusuario = :usuario AND ra.excluido_em IS NULL
                                  ORDER BY ra.data_inicio DESC, ra.idregistro DESC
                                  LIMIT 40");
    $recordsStmt->execute([':usuario' => $idUsuario]);
}
$registros = $recordsStmt->fetchAll();
$exportResults = dirname(__DIR__, 2) . '/src/layout/activity_exchange_export_results.php';
if (($_GET['fragment'] ?? '') === 'export-results') {
    header('Cache-Control: private, no-store');
    require $exportResults;
    exit;
}
$exchangeUrl = '/user/importar-exportar.php';
if ($_GET !== []) {
    $exchangeUrl .= '?' . http_build_query($_GET, '', '&', PHP_QUERY_RFC3986);
}

$catalogo = atividadeListarCatalogo($pdo, $idUsuario);
$modalidades = [];
foreach ($catalogo as $modalidade) {
    if (empty($modalidade['modelos'])) continue;
    $modalidades[] = [
        'slug' => (string) $modalidade['slug'],
        'name' => stridebr_sport_name((string) $modalidade['slug'], (string) $modalidade['nome']),
        'category' => (string) ($modalidade['categoria'] ?? ''),
    ];
}
?>
<!DOCTYPE html>
<html lang="<?php echo function_exists('stridebr_html_lang') ? stridebr_e(stridebr_html_lang()) : 'pt-BR'; ?>">
<head>
    <?php if (function_exists('stridebr_ui_boot_script')) echo stridebr_ui_boot_script(); ?>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <link rel="icon" type="image/png" href="<?php echo stridebr_e(stridebr_asset('/assets/img/favicon/favicon.png')); ?>">
    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/style.css')); ?>">

    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/activity-exchange.css')); ?>">
    <title><?php echo stridebr_e(stridebr_t('exchange.page_title')); ?></title>
    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/ui-refresh.css')); ?>">
</head>
<body>
<div class="container-fluid">
    <?php require dirname(__DIR__, 2) . '/src/layout/header.php'; ?>
    <main class="main-content exchange-page layout-frame layout-standard" data-exchange-page data-exchange-url="<?php echo stridebr_e($exchangeUrl); ?>" data-csrf-token="<?php echo stridebr_e(stridebr_csrf_token()); ?>">
        <header class="exchange-heading layout-heading">
            <div>
                <a href="/user/atividades.php" class="exchange-back context-back-button" data-safe-back><span aria-hidden="true">←</span><span><?php echo stridebr_e(stridebr_t('activity.summary.activities')); ?></span></a>
                <h1><?php echo stridebr_e(stridebr_t('activity.import_export')); ?></h1>
            </div>
        </header>

        <section class="exchange-card exchange-import-card" id="importar">
            <div class="exchange-card-heading">
                <div><h2><?php echo stridebr_e(stridebr_t('exchange.import_activities')); ?></h2><p><?php echo stridebr_e(stridebr_t('exchange.import_recorded_help')); ?></p></div>
                <div class="exchange-format-badges"><span>FIT</span><span>TCX</span><span>GPX</span></div>
            </div>

            <?php if (!$exchangeSchemaReady): ?>
                <div class="exchange-system-warning"><?php echo stridebr_e(stridebr_t('exchange.schema_unavailable')); ?></div>
            <?php endif; ?>
            <label class="exchange-dropzone<?php echo !$exchangeSchemaReady ? ' is-disabled' : ''; ?>" data-import-dropzone>
                <input type="file" aria-describedby="activity-import-limits" accept=".fit,.tcx,.gpx,application/gpx+xml,application/vnd.garmin.tcx+xml" multiple data-import-files<?php echo !$exchangeSchemaReady ? ' disabled' : ''; ?>>
                <span class="exchange-drop-icon" aria-hidden="true">↑</span>
                <strong><?php echo stridebr_e(stridebr_t('exchange.choose_files')); ?></strong>
                <small id="activity-import-limits"><?php echo stridebr_e(stridebr_t('exchange.file_limits')); ?></small>
            </label>
            <div class="exchange-bulk-toolbar" data-import-bulk hidden>
                <div><strong data-import-selected-count><?php echo stridebr_e(stridebr_t('exchange.none_selected')); ?></strong><span><?php echo stridebr_e(stridebr_t('exchange.bulk_help')); ?></span></div>
                <div class="exchange-bulk-actions">
                    <button type="button" data-import-select-all><?php echo stridebr_e(stridebr_t('exchange.select_all')); ?></button>
                    <button type="button" data-import-close-selected><?php echo stridebr_e(stridebr_t('exchange.close_selected')); ?></button>
                    <button type="button" class="is-primary" data-import-selected><?php echo stridebr_e(stridebr_t('exchange.import_selected')); ?></button>
                </div>
            </div>
            <p class="exchange-import-next"><?php echo stridebr_e(stridebr_t('exchange.review_before_import')); ?></p>
            <div class="exchange-import-list" data-import-list></div>
        </section>

        <section class="exchange-card" id="exportar">
            <div class="exchange-card-heading">
                <div><h2><?php echo stridebr_e(stridebr_t('exchange.export_activities')); ?></h2><p><?php echo stridebr_e(stridebr_t('exchange.gpx_route_requirement')); ?></p></div>
            </div>
            <?php require $exportResults; ?>
        </section>
    </main>
</div>
<script type="application/json" id="activity-import-modalities"><?php echo json_encode($modalidades, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT); ?></script>
<?php require dirname(__DIR__, 2) . '/src/layout/footer.php'; ?>
<script src="<?php echo stridebr_e(stridebr_asset('/assets/js/activity-exchange.js')); ?>"></script>
</body>
</html>

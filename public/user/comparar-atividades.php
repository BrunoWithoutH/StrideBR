<?php

declare(strict_types=1);

require_once dirname(__DIR__, 2) . '/src/includes/errors.php';
require_once dirname(__DIR__, 2) . '/src/includes/app.php';
$idUsuario = stridebr_require_login();
require_once dirname(__DIR__, 2) . '/src/config/pg_config.php';
require_once dirname(__DIR__, 2) . '/src/function/activity_insights.php';
require_once dirname(__DIR__, 2) . '/src/function/product_analytics.php';

$activities = activityInsightsList($pdo, $idUsuario);
$requestedA = is_string($_GET['a'] ?? null) ? trim($_GET['a']) : '';
$requestedB = is_string($_GET['b'] ?? null) ? trim($_GET['b']) : '';
$missingIds = array_diff(array_filter([$requestedA, $requestedB]), array_column($activities, 'idregistro'));
if ($missingIds !== []) $activities = array_merge($activities, activityInsightsList($pdo, $idUsuario, onlyIds: $missingIds));
$availableIds = array_column($activities, 'idregistro');
$unavailable = ($requestedA !== '' && !in_array($requestedA, $availableIds, true))
    || ($requestedB !== '' && !in_array($requestedB, $availableIds, true));
$idA = in_array($requestedA, $availableIds, true) ? $requestedA : (string) ($activities[0]['idregistro'] ?? '');
$idB = in_array($requestedB, $availableIds, true) ? $requestedB : activityInsightsDefaultB($pdo, $idUsuario, $activities, $idA);
$returnTo = stridebr_safe_redirect((string) ($_GET['return_to'] ?? ''), '/user/progresso.php');
if (parse_url($returnTo, PHP_URL_PATH) !== '/user/progresso.php') $returnTo = '/user/progresso.php';
$suggestions = $idA !== '' ? activityInsightsSuggestions($pdo, $idUsuario, $activities, $idA) : [];
$comparison = null;
$error = $unavailable ? stridebr_t('compare.unavailable_activity') : ($idA !== '' && $idA === $idB ? stridebr_t('compare.choose_distinct') : '');
if (!$unavailable && $idA !== '' && $idB !== '' && $idA !== $idB) {
    try {
        $comparison = activityInsightsCompare($pdo, $idUsuario, $idA, $idB);
        productAnalyticsRegistrar($pdo, $idUsuario, 'activity_compared', ['same_sport' => ($comparison['a']['modalidade_slug'] ?? '') === ($comparison['b']['modalidade_slug'] ?? '')]);
    } catch (Throwable $e) {
        $error = stridebr_t('compare.error');
        error_log('StrideBR compare activities: ' . $e->getMessage());
    }
}
$formatActivity = static function (array $row): string {
    $date = !empty($row['data_inicio']) ? stridebr_format_date((string) $row['data_inicio']) : '';
    $slug = (string) ($row['modalidade_slug'] ?? '');
    $title = trim((string) ($row['titulo'] ?? ''));
    if ($title !== '') $title = stridebr_present_activity_title($title, $slug);
    else $title = stridebr_sport_name($slug, (string) ($row['modalidade_nome'] ?? stridebr_t('compare.activity_fallback')));
    return $title . ' · ' . $date;
};
$formatNumber = static fn(float $value, int $digits = 0): string => stridebr_format_number($value, $digits);
$formatPerformance = static function (mixed $value, ?array $analysis): string {
    if (!is_numeric($value)) return '—';
    $unit = (string) ($analysis['pacing']['unit'] ?? '');
    $number = (float) $value;
    if (in_array($unit, ['s_per_km', 's_per_100m'], true)) {
        $seconds = max(0, (int) round($number));
        return intdiv($seconds, 60) . ':' . str_pad((string) ($seconds % 60), 2, '0', STR_PAD_LEFT) . ($unit === 's_per_100m' ? '/100m' : '/km');
    }
    if ($unit === 'km_h') return stridebr_format_number($number, 1) . ' km/h';
    return stridebr_format_number($number, 1);
};
$formatSplit = static function (?array $split, ?array $bundle) use ($formatPerformance): string {
    if ($split === null) return '—';
    $metric = $bundle['sport']['derived_metric'] ?? '';
    return match ($metric) {
        'pace_km' => $formatPerformance($split['pace_s_per_km'] ?? null, ['pacing'=>['unit'=>'s_per_km']]),
        'pace_100m' => $formatPerformance(is_numeric($split['pace_s_per_km'] ?? null) ? $split['pace_s_per_km'] / 10 : null, ['pacing'=>['unit'=>'s_per_100m']]),
        'velocidade_kmh' => $formatPerformance($split['speed_kmh'] ?? null, ['pacing'=>['unit'=>'km_h']]),
        default => is_numeric($split['moving_duration_s'] ?? null) ? stridebr_format_number($split['moving_duration_s'], 1) . ' s' : '—',
    };
};
$patternLabel = static function (?array $analysis): string {
    $pattern = $analysis['pacing']['pattern'] ?? '';
    return in_array($pattern, ['even', 'negative_split', 'positive_split', 'insufficient_data'], true)
        ? stridebr_t('compare.pattern_' . $pattern)
        : '—';
};
?>
<!DOCTYPE html><html lang="<?php echo function_exists('stridebr_html_lang') ? stridebr_e(stridebr_html_lang()) : 'pt-BR'; ?>"><head>
<?php if (function_exists('stridebr_ui_boot_script')) echo stridebr_ui_boot_script(); ?>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<link rel="icon" type="image/png" href="<?php echo stridebr_e(stridebr_asset('/assets/img/favicon/favicon.png')); ?>">
<link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/style.css')); ?>">
<link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/product-insights.css')); ?>">
<link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/activity-comparison-v2.css')); ?>">
<link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/ui-refresh.css')); ?>">
<title><?php echo stridebr_e(stridebr_t('compare.page_title')); ?> | StrideBR</title>
</head><body><div class="container-fluid">
<?php require dirname(__DIR__, 2) . '/src/layout/header.php'; ?>
<main class="main-content product-page comparison-v2 layout-frame <?php echo $comparison ? 'layout-expanded' : 'layout-standard'; ?>">
<header class="product-page-header layout-heading layout-standard"><div><h1><?php echo stridebr_e(stridebr_t('common.compare_activities')); ?></h1><p><?php echo stridebr_e(stridebr_t('compare.help')); ?></p></div><div class="product-toolbar layout-standard"><a class="product-button-secondary" href="/user/atividades.php"><?php echo stridebr_e(stridebr_t('common.history')); ?></a><a class="product-button-secondary" href="<?php echo stridebr_e($returnTo); ?>"><?php echo stridebr_e(stridebr_t('nav.progress')); ?></a></div></header>
<?php if (count($activities) < 2): ?>
<section class="empty-action-state layout-standard"><h2><?php echo stridebr_e(stridebr_t('compare.need_more')); ?></h2><a class="product-button" href="/user/atividades.php?new=1"><?php echo stridebr_e(stridebr_t('home.log_activity')); ?></a></section>
<?php else: ?>
<section class="insight-section layout-standard"><form class="compare-form" method="get">
    <?php if ($returnTo !== '/user/progresso.php'): ?><input type="hidden" name="return_to" value="<?php echo stridebr_e($returnTo); ?>"><?php endif; ?>
    <label><?php echo stridebr_e(stridebr_t('compare.activity_a')); ?><select name="a"><?php foreach ($activities as $row): ?><option value="<?php echo stridebr_e((string) $row['idregistro']); ?>"<?php echo (string) $row['idregistro'] === $idA ? ' selected' : ''; ?>><?php echo stridebr_e($formatActivity($row)); ?></option><?php endforeach; ?></select></label><span class="compare-vs">×</span><label><?php echo stridebr_e(stridebr_t('compare.activity_b')); ?><select name="b"><?php foreach ($activities as $row):  ?><option value="<?php echo stridebr_e((string) $row['idregistro']); ?>"<?php echo (string) $row['idregistro'] === $idB ? ' selected' : ''; ?>><?php echo stridebr_e($formatActivity($row)); ?></option><?php endforeach; ?></select></label><button class="product-button" type="submit"><?php echo stridebr_e(stridebr_t('activity.compare')); ?></button></form>
<?php if ($suggestions): ?><div class="compare-suggestions" aria-label="<?php echo stridebr_e(stridebr_t('compare.suggestions')); ?>"><?php foreach ($suggestions as $suggestion): $row=$suggestion['activity']; ?><a class="compare-suggestion" href="?<?php echo stridebr_e(http_build_query(['a'=>$idA, 'b'=>(string) $row['idregistro'], 'return_to'=>$returnTo])); ?>"><strong><?php echo stridebr_e(stridebr_t('compare.suggestion_' . (string) $suggestion['kind'])); ?></strong><span><?php echo stridebr_e($formatActivity($row)); ?></span></a><?php endforeach; ?></div><?php endif; ?></section>
<?php if ($error !== ''): ?><div class="alert alert-danger" role="alert"><?php echo stridebr_e($error); ?></div><?php endif; ?>
<?php if ($comparison): $a=$comparison['a'];$b=$comparison['b'];$analysisA=$comparison['analysis_a']??null;$analysisB=$comparison['analysis_b']??null;$sameSport=($a['modalidade_slug']??'')===($b['modalidade_slug']??''); ?>
<div class="compare-head"><div class="compare-axis"><span class="insight-muted"><?php echo stridebr_e(stridebr_t('compare.comparison')); ?></span></div><article><small><?php echo stridebr_e(stridebr_t('compare.activity_a')); ?></small><strong><?php echo stridebr_e((string) $a['titulo']); ?></strong><span><?php echo stridebr_e(stridebr_sport_name((string) ($a['modalidade_slug'] ?? ''), (string) $a['modalidade'])); ?> · <?php echo stridebr_e((string) $a['data']); ?></span></article><article><small><?php echo stridebr_e(stridebr_t('compare.activity_b')); ?></small><strong><?php echo stridebr_e((string) $b['titulo']); ?></strong><span><?php echo stridebr_e(stridebr_sport_name((string) ($b['modalidade_slug'] ?? ''), (string) $b['modalidade'])); ?> · <?php echo stridebr_e((string) $b['data']); ?></span></article></div>
<section class="insight-section"><header><div><h2 id="compare-summary-title"><?php echo stridebr_e(stridebr_t('compare.summary')); ?></h2><p><?php echo stridebr_e(stridebr_t($sameSport ? 'compare.summary_help' : 'compare.different_sports')); ?></p></div></header><table class="compare-table" aria-labelledby="compare-summary-title"><thead><tr><th scope="col"><?php echo stridebr_e(stridebr_t('progress.metric')); ?></th><th scope="col"><?php echo stridebr_e(stridebr_t('compare.activity_a')); ?></th><th scope="col"><?php echo stridebr_e(stridebr_t('compare.activity_b')); ?></th></tr></thead><tbody><tr><th scope="row"><?php echo stridebr_e(stridebr_t('compare.effort')); ?></th><td><?php echo $a['esforco'] !== null ? (int)$a['esforco'].'/10' : '—'; ?></td><td><?php echo $b['esforco'] !== null ? (int)$b['esforco'].'/10' : '—'; ?></td></tr><?php foreach ($comparison['metricas'] as $metric): if (preg_match('/eleva|desn[ií]vel|relevo|altitude|ganho/i', (string) ($metric['rotulo'] ?? ''))) continue; ?><tr><th scope="row"><?php echo stridebr_e((string) $metric['rotulo']); ?></th><td><?php echo stridebr_e((string) $metric['a']); ?></td><td><?php echo stridebr_e((string) $metric['b']); ?></td></tr><?php endforeach; ?><tr><th scope="row"><?php echo stridebr_e(stridebr_t('common.equipment')); ?></th><td><?php echo stridebr_e(implode(', ', array_column($a['equipamentos'] ?? [], 'nome')) ?: '—'); ?></td><td><?php echo stridebr_e(implode(', ', array_column($b['equipamentos'] ?? [], 'nome')) ?: '—'); ?></td></tr></tbody></table></section>
<?php if (!empty($comparison['streams_a']['samples']) || !empty($comparison['streams_b']['samples'])): ?>
<section class="insight-section comparison-chart-section"><header><div><h2><?php echo stridebr_e(stridebr_t('compare.curves')); ?></h2><p><?php echo stridebr_e(stridebr_t('compare.curves_help')); ?></p></div><div class="comparison-metric-picker" data-comparison-metrics></div></header><div class="comparison-chart" data-comparison-chart role="img" aria-label="<?php echo stridebr_e(stridebr_t('compare.curves')); ?>"></div><div class="comparison-chart-legend"><span><i class="is-a"></i><?php echo stridebr_e(stridebr_t('compare.activity_a')); ?></span><span><i class="is-b"></i><?php echo stridebr_e(stridebr_t('compare.activity_b')); ?></span></div><p class="comparison-curve-values" data-comparison-values role="status"></p></section>
<?php endif; ?>
<?php $splitsA=$comparison['splits_a']['data']??[];$splitsB=$comparison['splits_b']['data']??[];$splitCount=max(count($splitsA),count($splitsB)); if($splitCount>0): ?>
<section class="insight-section"><header><div><h2><?php echo stridebr_e(stridebr_t('compare.splits')); ?></h2><p><?php echo stridebr_e(stridebr_t('compare.splits_help')); ?></p></div></header><div class="compare-table-scroll" tabindex="0" role="region" aria-label="<?php echo stridebr_e(stridebr_t('compare.splits')); ?>"><table class="compare-table compare-splits"><thead><tr><th scope="col">km</th><th scope="col"><?php echo stridebr_e(stridebr_t('compare.activity_a')); ?></th><th scope="col"><?php echo stridebr_e(stridebr_t('compare.activity_b')); ?></th><th><?php echo stridebr_e(stridebr_t('compare.split_difference')); ?></th><th><?php echo stridebr_e(stridebr_t('compare.hr_a')); ?></th><th><?php echo stridebr_e(stridebr_t('compare.hr_b')); ?></th></tr></thead><tbody><?php for($i=0;$i<$splitCount;$i++): $sa=$splitsA[$i]??null;$sb=$splitsB[$i]??null;$ta=is_array($sa)&&is_numeric($sa['moving_duration_s']??null)?(float)$sa['moving_duration_s']:null;$tb=is_array($sb)&&is_numeric($sb['moving_duration_s']??null)?(float)$sb['moving_duration_s']:null; ?><tr><th scope="row"><?php echo $i+1; ?><?php echo !empty($sa['partial'])||!empty($sb['partial'])?'*':''; ?></th><td><?php echo stridebr_e($formatSplit($sa, $comparison['splits_a'] ?? null)); ?></td><td><?php echo stridebr_e($formatSplit($sb, $comparison['splits_b'] ?? null)); ?></td><td><?php echo $sameSport && $ta!==null && $tb!==null && empty($sa['partial']) && empty($sb['partial']) ? stridebr_e(($tb-$ta>=0?'+':'').stridebr_format_number($tb-$ta,1).' s') : '—'; ?></td><td><?php echo is_numeric($sa['heart_rate_avg_bpm']??null)?(int)round((float)$sa['heart_rate_avg_bpm']).' bpm':'—'; ?></td><td><?php echo is_numeric($sb['heart_rate_avg_bpm']??null)?(int)round((float)$sb['heart_rate_avg_bpm']).' bpm':'—'; ?></td></tr><?php endfor; ?></tbody></table></div></section>
<?php endif; ?>
<?php if (($analysisA['pacing']??null)||($analysisB['pacing']??null)||($analysisA['heart_rate']??null)||($analysisB['heart_rate']??null)): ?>
<section class="insight-section"><header><div><h2><?php echo stridebr_e(stridebr_t('compare.analysis')); ?></h2><p><?php echo stridebr_e(stridebr_t(in_array('s_per_km', [$analysisA['pacing']['unit'] ?? '', $analysisB['pacing']['unit'] ?? ''], true) ? 'compare.analysis_help' : 'compare.analysis_effort_help')); ?></p></div></header><table class="compare-table"><tbody><tr><td><?php echo stridebr_e(stridebr_t('compare.pattern')); ?></td><td><?php echo stridebr_e($patternLabel($analysisA)); ?></td><td><?php echo stridebr_e($patternLabel($analysisB)); ?></td></tr><tr><td><?php echo stridebr_e(stridebr_t('compare.first_half')); ?></td><td><?php echo stridebr_e($formatPerformance($analysisA['pacing']['first_half']??null,$analysisA)); ?></td><td><?php echo stridebr_e($formatPerformance($analysisB['pacing']['first_half']??null,$analysisB)); ?></td></tr><tr><td><?php echo stridebr_e(stridebr_t('compare.second_half')); ?></td><td><?php echo stridebr_e($formatPerformance($analysisA['pacing']['second_half']??null,$analysisA)); ?></td><td><?php echo stridebr_e($formatPerformance($analysisB['pacing']['second_half']??null,$analysisB)); ?></td></tr><tr><td><?php echo stridebr_e(stridebr_t('compare.variability')); ?></td><td><?php echo is_numeric($analysisA['pacing']['variability_percent']??null)?stridebr_e(stridebr_format_number((float)$analysisA['pacing']['variability_percent'],1).'%'):'—'; ?></td><td><?php echo is_numeric($analysisB['pacing']['variability_percent']??null)?stridebr_e(stridebr_format_number((float)$analysisB['pacing']['variability_percent'],1).'%'):'—'; ?></td></tr><tr><td><?php echo stridebr_e(stridebr_t('compare.finish')); ?></td><td><?php echo stridebr_e($formatPerformance($analysisA['pacing']['finish']['last_10_percent']??null,$analysisA)); ?></td><td><?php echo stridebr_e($formatPerformance($analysisB['pacing']['finish']['last_10_percent']??null,$analysisB)); ?></td></tr><tr><td><?php echo stridebr_e(stridebr_t('compare.avg_hr')); ?></td><td><?php echo is_numeric($analysisA['heart_rate']['average_bpm']??null)?(int)round((float)$analysisA['heart_rate']['average_bpm']).' bpm':'—'; ?></td><td><?php echo is_numeric($analysisB['heart_rate']['average_bpm']??null)?(int)round((float)$analysisB['heart_rate']['average_bpm']).' bpm':'—'; ?></td></tr><tr><td><?php echo stridebr_e(stridebr_t('compare.cardiac_drift')); ?></td><td><?php echo is_numeric($analysisA['heart_rate']['decoupling']['decoupling_percent']??null)?stridebr_e(stridebr_format_number((float)$analysisA['heart_rate']['decoupling']['decoupling_percent'],1).'%'):'—'; ?></td><td><?php echo is_numeric($analysisB['heart_rate']['decoupling']['decoupling_percent']??null)?stridebr_e(stridebr_format_number((float)$analysisB['heart_rate']['decoupling']['decoupling_percent'],1).'%'):'—'; ?></td></tr></tbody></table></section>
<?php endif; ?>
<?php if ($comparison['forca_a'] || $comparison['forca_b']): $fa=$comparison['forca_a'];$fb=$comparison['forca_b']; ?>
<section class="insight-section"><header><div><h2><?php echo stridebr_e(stridebr_t('sport.musculacao')); ?></h2></div></header><div class="strength-compare"><article><h3><?php echo stridebr_e((string)$a['titulo']); ?></h3><div class="strength-summary"><div><small><?php echo stridebr_e(stridebr_t('compare.series')); ?></small><strong><?php echo isset($fa['series']) ? (int) $fa['series'] : '—'; ?></strong></div><div><small><?php echo stridebr_e(stridebr_t('compare.repetitions')); ?></small><strong><?php echo isset($fa['repeticoes']) ? $formatNumber((float) $fa['repeticoes']) : '—'; ?></strong></div><div><small><?php echo stridebr_e(stridebr_t('compare.volume')); ?></small><strong><?php echo !empty($fa['volume']) ? $formatNumber((float)$fa['volume']).' kg·rep' : '—'; ?></strong></div><div><small><?php echo stridebr_e(stridebr_t('compare.max_load')); ?></small><strong><?php echo isset($fa['maior_carga'])&&$fa['maior_carga']!==null?$formatNumber((float)$fa['maior_carga'],1).' kg':'—'; ?></strong></div></div></article><article><h3><?php echo stridebr_e((string)$b['titulo']); ?></h3><div class="strength-summary"><div><small><?php echo stridebr_e(stridebr_t('compare.series')); ?></small><strong><?php echo isset($fb['series']) ? (int) $fb['series'] : '—'; ?></strong></div><div><small><?php echo stridebr_e(stridebr_t('compare.repetitions')); ?></small><strong><?php echo isset($fb['repeticoes']) ? $formatNumber((float) $fb['repeticoes']) : '—'; ?></strong></div><div><small><?php echo stridebr_e(stridebr_t('compare.volume')); ?></small><strong><?php echo !empty($fb['volume']) ? $formatNumber((float)$fb['volume']).' kg·rep' : '—'; ?></strong></div><div><small><?php echo stridebr_e(stridebr_t('compare.max_load')); ?></small><strong><?php echo isset($fb['maior_carga'])&&$fb['maior_carga']!==null?$formatNumber((float)$fb['maior_carga'],1).' kg':'—'; ?></strong></div></div></article></div>
<?php $ea=[];foreach($fa['exercicios']??[] as $row)$ea[stridebr_lower((string)$row['nome'])]=$row;$eb=[];foreach($fb['exercicios']??[] as $row)$eb[stridebr_lower((string)$row['nome'])]=$row;$common=array_intersect(array_keys($ea),array_keys($eb)); if($common): ?><h3 class="compare-common-heading"><?php echo stridebr_e(stridebr_t('compare.common_exercises')); ?></h3><table class="compare-table"><tbody><?php foreach($common as $key): ?><tr><td><?php echo stridebr_e((string)$ea[$key]['nome']); ?></td><td><?php echo stridebr_e(stridebr_t('compare.exercise_line', ['sets' => (int) $ea[$key]['series'], 'reps' => $formatNumber((float) $ea[$key]['repeticoes'])])); ?><?php echo $ea[$key]['maior_carga'] !== null ? stridebr_e(stridebr_t('compare.up_to_load', ['load' => $formatNumber((float) $ea[$key]['maior_carga'], 1)])) : ''; ?></td><td><?php echo stridebr_e(stridebr_t('compare.exercise_line', ['sets' => (int) $eb[$key]['series'], 'reps' => $formatNumber((float) $eb[$key]['repeticoes'])])); ?><?php echo $eb[$key]['maior_carga'] !== null ? stridebr_e(stridebr_t('compare.up_to_load', ['load' => $formatNumber((float) $eb[$key]['maior_carga'], 1)])) : ''; ?></td></tr><?php endforeach; ?></tbody></table><?php endif; ?></section>
<?php endif; ?>
<script type="application/json" id="activity-comparison-v2-data"><?php echo json_encode(['a'=>['title'=>$a['titulo'],'streams'=>$comparison['streams_a']], 'b'=>['title'=>$b['titulo'],'streams'=>$comparison['streams_b']]], JSON_UNESCAPED_UNICODE|JSON_UNESCAPED_SLASHES|JSON_HEX_TAG|JSON_HEX_AMP|JSON_HEX_APOS|JSON_HEX_QUOT); ?></script>
<?php endif; ?>
<?php endif; ?>
</main></div>
<?php require dirname(__DIR__, 2) . '/src/layout/footer.php'; ?>
<script src="<?php echo stridebr_e(stridebr_asset('/assets/js/activity-comparison-v2.js')); ?>"></script>
</body></html>

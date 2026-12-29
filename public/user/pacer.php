<?php

declare(strict_types=1);

require_once dirname(__DIR__, 2) . '/src/includes/errors.php';
require_once dirname(__DIR__, 2) . '/src/includes/app.php';
$idUsuario = stridebr_require_login();
require_once dirname(__DIR__, 2) . '/src/config/pg_config.php';
require_once dirname(__DIR__, 2) . '/src/function/activity_stream_service.php';
require_once dirname(__DIR__, 2) . '/src/function/pacer_service.php';

function stridebr_pacer_web_seconds(string $value): ?float
{
    $value = trim($value);
    if ($value === '') return null;
    if (is_numeric($value)) return (float) $value;
    if (!preg_match('/^\d{1,3}:\d{1,2}(?::\d{1,2})?$/', $value)) return null;
    $parts = array_map('intval', explode(':', $value));
    if (count($parts) === 2 && $parts[1] < 60) return $parts[0] * 60 + $parts[1];
    if (count($parts) === 3 && $parts[1] < 60 && $parts[2] < 60) return $parts[0] * 3600 + $parts[1] * 60 + $parts[2];
    return null;
}

function stridebr_pacer_web_time(float $seconds): string
{
    $total = max(0, (int) round($seconds));
    $h = intdiv($total, 3600);
    $m = intdiv($total % 3600, 60);
    $s = $total % 60;
    return $h > 0 ? sprintf('%d:%02d:%02d', $h, $m, $s) : sprintf('%d:%02d', $m, $s);
}

function stridebr_pacer_web_payload(array $source): array
{
    $strategy = trim((string) ($source['strategy'] ?? 'even'));
    $distanceKm = isset($source['target_distance_km']) ? (float) str_replace(',', '.', (string) $source['target_distance_km']) : 0.0;
    $targetTime = stridebr_pacer_web_seconds((string) ($source['target_time'] ?? ''));
    $payload = [
        'name' => trim((string) ($source['name'] ?? '')),
        'sport' => trim((string) ($source['sport'] ?? '')),
        'target_distance_m' => $distanceKm * 1000,
        'target_time_s' => $targetTime,
        'goal_mode' => trim((string) ($source['goal_mode'] ?? 'target_time')),
        'clock_mode' => trim((string) ($source['clock_mode'] ?? 'auto')),
        'strategy' => $strategy,
        'tolerance_s_per_km' => (float) ($source['tolerance_s_per_km'] ?? 10),
        'constraints' => [],
        'guidance_rules' => pacerDefaultRules(),
        'status' => 'active',
    ];
    if (in_array($strategy, ['negative_split', 'positive_split'], true)) {
        $payload['constraints']['progression_percent'] = pacerValidateProgression($source['progression_percent'] ?? 8);
        $payload['constraints']['segment_distance_m'] = (float) ($source['segment_distance_m'] ?? 2000);
    }
    if ($strategy !== 'custom') {
        $floor = trim((string) ($source['heart_rate_floor_bpm'] ?? ''));
        $ceiling = trim((string) ($source['heart_rate_ceiling_bpm'] ?? ''));
        if ($floor !== '') $payload['constraints']['heart_rate_floor_bpm'] = (int) $floor;
        if ($ceiling !== '') $payload['constraints']['heart_rate_ceiling_bpm'] = (int) $ceiling;
    }
    if ($strategy === 'custom') {
        $payload['segments'] = [];
        foreach ((array) ($source['segments'] ?? []) as $segment) {
            if (!is_array($segment)) continue;
            $start = (float) str_replace(',', '.', (string) ($segment['start_km'] ?? '0')) * 1000;
            $end = (float) str_replace(',', '.', (string) ($segment['end_km'] ?? '0')) * 1000;
            $pace = stridebr_pacer_web_seconds((string) ($segment['pace'] ?? ''));
            $tolerance = trim((string) ($segment['tolerance'] ?? ''));
            $hrFloor = trim((string) ($segment['hr_floor'] ?? ''));
            $hrCeiling = trim((string) ($segment['hr_ceiling'] ?? ''));
            $payload['segments'][] = [
                'basis' => 'distance',
                'start_distance_m' => $start,
                'end_distance_m' => $end,
                'target_pace_s_per_km' => $pace,
                'tolerance_s_per_km' => $tolerance === '' ? $payload['tolerance_s_per_km'] : (float) $tolerance,
                'heart_rate_floor_bpm' => $hrFloor === '' ? null : (int) $hrFloor,
                'heart_rate_ceiling_bpm' => $hrCeiling === '' ? null : (int) $hrCeiling,
            ];
        }
    }
    return $payload;
}

$errors = [];
if (($_SERVER['REQUEST_METHOD'] ?? 'GET') === 'POST') {
    stridebr_verify_csrf();
    try {
        $action = trim((string) ($_POST['action'] ?? ''));
        if ($action === 'save') {
            $id = trim((string) ($_POST['idplan'] ?? '')) ?: null;
            $payload = stridebr_pacer_web_payload($_POST);
            if ($id !== null) {
                $existing = pacerPlanGet($pdo, $idUsuario, $id);
                if ($existing === []) throw new InvalidArgumentException(stridebr_t('pacer.web.not_found'));
                $unchangedGeneratedShape = $payload['strategy'] !== 'custom'
                    && empty($_POST['generated_options_changed'])
                    && (string) $existing['sport']['id'] === (string) $payload['sport']
                    && abs((float) $existing['target_distance_m'] - (float) $payload['target_distance_m']) <= 0.01
                    && abs((float) $existing['target_time_s'] - (float) $payload['target_time_s']) <= 0.01
                    && (string) $existing['strategy'] === (string) $payload['strategy']
                    && abs((float) $existing['default_tolerance_s_per_km'] - (float) $payload['tolerance_s_per_km']) <= 0.01;
                if ($unchangedGeneratedShape) {
                    $payload['_preserve_segments'] = true;
                    $payload['segments'] = $existing['segments'];
                }
            }
            $saved = pacerPlanSave($pdo, $idUsuario, $payload, $id);
            stridebr_flash('success', stridebr_t('pacer.web.saved'));
            header('Location: /user/pacer.php?edit=' . rawurlencode((string) $saved['id']));
            exit;
        }
        if ($action === 'archive') {
            pacerPlanArchive($pdo, $idUsuario, trim((string) ($_POST['idplan'] ?? '')));
            stridebr_flash('success', stridebr_t('pacer.web.plan_archived'));
            header('Location: /user/pacer.php');
            exit;
        }
        if ($action === 'duplicate') {
            $source = pacerPlanGet($pdo, $idUsuario, trim((string) ($_POST['idplan'] ?? '')));
            if ($source === []) throw new InvalidArgumentException(stridebr_t('pacer.web.not_found'));
            $payload = [
                'name' => $source['name'] . ' (cópia)',
                'sport' => $source['sport']['id'],
                'target_distance_m' => $source['target_distance_m'],
                'target_time_s' => $source['target_time_s'],
                'goal_mode' => $source['goal_mode'] ?? ($source['guidance_rules']['goal_mode'] ?? 'target_time'),
                'clock_mode' => $source['clock_mode'] ?? ($source['guidance_rules']['clock_mode'] ?? 'auto'),
                'strategy' => 'custom',
                'tolerance_s_per_km' => $source['default_tolerance_s_per_km'],
                'segments' => $source['segments'],
                'guidance_rules' => $source['guidance_rules'],
                'status' => 'active',
            ];
            $copy = pacerPlanSave($pdo, $idUsuario, $payload);
            stridebr_flash('success', stridebr_t('pacer.web.plan_duplicated'));
            header('Location: /user/pacer.php?edit=' . rawurlencode((string) $copy['id']));
            exit;
        }
        throw new InvalidArgumentException(stridebr_t('pacer.web.invalid_action'));
    } catch (InvalidArgumentException $e) {
        $errors[] = $e->getMessage();
    }
}

$requestedStatus = strtolower(trim((string) ($_GET['status'] ?? 'active')));
$status = in_array($requestedStatus, ['active', 'archived'], true) ? $requestedStatus : 'active';
$alternateStatus = $status === 'active' ? 'archived' : 'active';
$plans = pacerPlanList($pdo, $idUsuario, ['status' => $status]);
$hasAnyPlans = $plans !== [] || pacerPlanList($pdo, $idUsuario, ['status' => $alternateStatus]) !== [];
$editId = trim((string) ($_GET['edit'] ?? ''));
$editing = $editId !== '' ? pacerPlanGet($pdo, $idUsuario, $editId) : [];
$sportsStmt = $pdo->prepare("SELECT idmodalidade,slug,nome,idusuario FROM modalidades WHERE ativo=TRUE AND metrica_derivada='pace_km' AND (idusuario IS NULL OR idusuario=:user) ORDER BY CASE WHEN idusuario IS NULL THEN 0 ELSE 1 END,nome");
$sportsStmt->execute([':user' => $idUsuario]);
$sports = $sportsStmt->fetchAll();
$csrf = stridebr_csrf_token();
$defaultSport = (string) ($editing['sport']['id'] ?? ($sports[0]['idmodalidade'] ?? ''));
$editingSegments = is_array($editing['segments'] ?? null) ? $editing['segments'] : [];
$editingProgression = (float) ($editingSegments[0]['instruction_metadata']['generated_progression_percent'] ?? 8);
$editingSegmentDistance = $editingSegments !== [] ? (float) (($editingSegments[0]['end_distance_m'] ?? 2000) - ($editingSegments[0]['start_distance_m'] ?? 0)) : 2000.0;
$editingHrFloor = $editingSegments[0]['heart_rate_floor_bpm'] ?? '';
$editingHrCeiling = $editingSegments[0]['heart_rate_ceiling_bpm'] ?? '';
$editingGoalMode = (string) ($editing['goal_mode'] ?? ($editing['guidance_rules']['goal_mode'] ?? 'target_time'));
$editingClockMode = (string) ($editing['clock_mode'] ?? ($editing['guidance_rules']['clock_mode'] ?? 'auto'));
?>
<!DOCTYPE html>
<html lang="<?php echo stridebr_e(stridebr_locale()); ?>">
<head>
    <?php echo stridebr_ui_boot_script(); ?>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <link rel="icon" type="image/png" href="<?php echo stridebr_e(stridebr_asset('/assets/img/favicon/favicon.png')); ?>">
    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/style.css')); ?>">
    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/ui-refresh.css')); ?>">
    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/pacer-web.css')); ?>">
    <title>Pacer | StrideBR</title>
</head>
<body>
<div class="container-fluid">
<?php require dirname(__DIR__, 2) . '/src/layout/header.php'; ?>
<main class="main-content pacer-page layout-frame layout-standard" data-pacer-page data-csrf="<?php echo stridebr_e($csrf); ?>">
    <header class="pacer-head layout-heading"><div><span><?php echo stridebr_e(stridebr_t('pacer.web.training')); ?></span><h1>Pacer</h1><p><?php echo stridebr_e(stridebr_t('pacer.web.page_intro')); ?></p></div><a class="secondary-button" href="/user/cronogramatreinos.php"><?php echo stridebr_e(stridebr_t('pacer.web.schedule')); ?></a></header>
    <?php foreach ($errors as $error): ?><div class="pacer-error" role="alert"><?php echo stridebr_e($error); ?></div><?php endforeach; ?>
    <div class="pacer-layout<?php echo !$hasAnyPlans ? ' is-first-use' : ''; ?>">
        <?php if ($hasAnyPlans): ?><section class="pacer-library">
            <div class="pacer-toolbar"><div><strong><?php echo stridebr_e(stridebr_t('pacer.web.strategies')); ?></strong><span><?php echo count($plans); ?></span></div><div><a class="<?php echo $status === 'active' ? 'is-active' : ''; ?>" href="/user/pacer.php"><?php echo stridebr_e(stridebr_t('pacer.web.active')); ?></a><a class="<?php echo $status === 'archived' ? 'is-active' : ''; ?>" href="/user/pacer.php?status=archived"><?php echo stridebr_e(stridebr_t('pacer.web.archived')); ?></a></div></div>
            <?php if ($plans === []): ?><div class="pacer-empty"><strong><?php echo stridebr_e(stridebr_t('pacer.web.empty')); ?></strong><span><?php echo stridebr_e(stridebr_t('pacer.web.empty_help')); ?></span></div><?php else: ?><div class="pacer-list"><?php foreach ($plans as $plan): ?><article class="pacer-card<?php echo $editId === $plan['id'] ? ' is-active' : ''; ?>"><a href="/user/pacer.php?edit=<?php echo rawurlencode($plan['id']); ?><?php echo $status === 'archived' ? '&status=archived' : ''; ?>"><span><?php echo stridebr_e($plan['sport']['name']); ?> · <?php echo stridebr_e(stridebr_format_number($plan['target_distance_m'] / 1000, 2)); ?> km</span><strong><?php echo stridebr_e($plan['name']); ?></strong><small><?php echo stridebr_e(stridebr_pacer_web_time($plan['target_time_s'])); ?> · <?php echo stridebr_e(stridebr_pacer_web_time($plan['target_average_pace_s_per_km'])); ?>/km · <?php echo stridebr_e(stridebr_t('home.pacer_strategy_' . $plan['strategy'], [], (string) $plan['strategy'])); ?></small></a><div><?php if ($plan['status'] === 'active'): ?><form method="post"><?php echo stridebr_csrf_field(); ?><input type="hidden" name="action" value="duplicate"><input type="hidden" name="idplan" value="<?php echo stridebr_e($plan['id']); ?>"><button type="submit"><?php echo stridebr_e(stridebr_t('pacer.web.duplicate')); ?></button></form><form method="post" data-confirm="<?php echo stridebr_e(stridebr_t('pacer.web.archive_confirm')); ?>"><?php echo stridebr_csrf_field(); ?><input type="hidden" name="action" value="archive"><input type="hidden" name="idplan" value="<?php echo stridebr_e($plan['id']); ?>"><button type="submit"><?php echo stridebr_e(stridebr_t('pacer.web.archive')); ?></button></form><?php endif; ?></div></article><?php endforeach; ?></div><?php endif; ?>
        </section><?php endif; ?>
        <section class="pacer-editor">
            <form method="post" data-pacer-form>
                <?php echo stridebr_csrf_field(); ?><input type="hidden" name="action" value="save"><input type="hidden" name="generated_options_changed" value="" data-generated-options-changed><input type="hidden" name="idplan" value="<?php echo stridebr_e((string) ($editing['id'] ?? '')); ?>">
                <div class="pacer-editor-head"><div><span><?php echo $editing ? stridebr_t('pacer.web.edit') : stridebr_t('pacer.web.create'); ?></span><strong><?php echo stridebr_e((string) ($editing['name'] ?? (!$hasAnyPlans ? stridebr_t('pacer.web.start_here') : stridebr_t('pacer.web.plan')))); ?></strong></div><div class="pacer-editor-head-actions"><button type="button" class="pacer-help-button" data-pacer-help-open="overview" aria-haspopup="dialog" aria-controls="pacer-help-dialog">ⓘ <span><?php echo stridebr_e(stridebr_t('pacer.web.help')); ?></span></button><?php if ($editing): ?><a href="/user/pacer.php"><?php echo stridebr_e(stridebr_t('pacer.web.new')); ?></a><?php endif; ?></div></div>
                <div class="pacer-fields">
                    <label class="is-wide"><span><?php echo stridebr_e(stridebr_t('pacer.web.name')); ?></span><input type="text" name="name" maxlength="120" value="<?php echo stridebr_e((string) ($editing['name'] ?? '')); ?>" placeholder="<?php echo stridebr_e(stridebr_t('pacer.web.name_example')); ?>"></label>
                    <label><span><?php echo stridebr_e(stridebr_t('pacer.web.sport')); ?></span><select name="sport" required data-pacer-sport><?php foreach ($sports as $sport): ?><option value="<?php echo stridebr_e((string) $sport['idmodalidade']); ?>"<?php echo $defaultSport === (string) $sport['idmodalidade'] ? ' selected' : ''; ?>><?php echo stridebr_e(empty($sport['idusuario']) ? stridebr_sport_name((string) $sport['slug'], (string) $sport['nome']) : (string) $sport['nome']); ?></option><?php endforeach; ?></select></label>
                    <label><span><?php echo stridebr_e(stridebr_t('pacer.web.distance')); ?></span><div class="pacer-input-unit field-with-unit"><input type="number" name="target_distance_km" step="0.01" min="0.2" max="500" required value="<?php echo $editing ? stridebr_e(rtrim(rtrim(number_format($editing['target_distance_m'] / 1000, 3, '.', ''), '0'), '.')) : '10'; ?>"><span class="pacer-input-unit-label">km</span></div></label>
                    <fieldset class="pacer-goal is-wide"><legend><?php echo stridebr_e(stridebr_t('pacer.web.goal')); ?></legend><label><input type="radio" name="goal_mode" value="target_time"<?php echo $editingGoalMode !== 'best_effort' ? ' checked' : ''; ?>><span><b><?php echo stridebr_e(stridebr_t('pacer.web.goal_mark')); ?></b><small><?php echo stridebr_e(stridebr_t('pacer.web.goal_mark_summary')); ?></small></span></label><label><input type="radio" name="goal_mode" value="best_effort"<?php echo $editingGoalMode === 'best_effort' ? ' checked' : ''; ?>><span><b><?php echo stridebr_e(stridebr_t('pacer.web.goal_best')); ?></b><small><?php echo stridebr_e(stridebr_t('pacer.web.goal_best_summary')); ?></small></span></label></fieldset>
                    <label><span data-target-time-label><?php echo $editingGoalMode === 'best_effort' ? stridebr_t('pacer.web.reference_time') : stridebr_t('pacer.web.target_time'); ?></span><input type="text" name="target_time" inputmode="numeric" required value="<?php echo $editing ? stridebr_e(stridebr_pacer_web_time($editing['target_time_s'])) : '52:00'; ?>" placeholder="52:00"></label>
                    <label><span><?php echo stridebr_e(stridebr_t('pacer.web.strategy')); ?></span><select name="strategy" data-pacer-strategy><option value="even"<?php echo ($editing['strategy'] ?? '') === 'even' ? ' selected' : ''; ?>><?php echo stridebr_e(stridebr_t('pacer.web.even')); ?></option><option value="negative_split"<?php echo ($editing['strategy'] ?? 'negative_split') === 'negative_split' ? ' selected' : ''; ?>><?php echo stridebr_e(stridebr_t('pacer.web.negative_option')); ?></option><option value="custom"<?php echo ($editing['strategy'] ?? '') === 'custom' ? ' selected' : ''; ?>><?php echo stridebr_e(stridebr_t('pacer.web.custom')); ?></option><option value="positive_split"<?php echo ($editing['strategy'] ?? '') === 'positive_split' ? ' selected' : ''; ?>>Positive split</option></select></label>
                </div>
                <details class="pacer-advanced"><summary><?php echo stridebr_e(stridebr_t('pacer.web.advanced')); ?></summary><div class="pacer-generation-fields" data-generated-options>
                    <label><span><?php echo stridebr_e(stridebr_t('pacer.web.tolerance')); ?></span><div class="pacer-input-unit field-with-unit"><input type="number" name="tolerance_s_per_km" min="0" max="600" step="1" value="<?php echo stridebr_e((string) ($editing['default_tolerance_s_per_km'] ?? 10)); ?>"><span class="pacer-input-unit-label">s/km</span></div><small><?php echo stridebr_e(stridebr_t('pacer.web.tolerance_example')); ?></small></label>
                    <label data-progressive-option><span><?php echo stridebr_e(stridebr_t('pacer.web.progression')); ?></span><div class="pacer-input-unit field-with-unit"><input type="number" name="progression_percent" min="0.1" max="30" step="any" required value="<?php echo stridebr_e((string) $editingProgression); ?>"><span class="pacer-input-unit-label">%</span></div></label>
                    <label data-progressive-option><span><?php echo stridebr_e(stridebr_t('pacer.web.segment_distance')); ?></span><div class="pacer-input-unit field-with-unit"><input type="number" name="segment_distance_m" min="200" step="any" value="<?php echo stridebr_e((string) $editingSegmentDistance); ?>"><span class="pacer-input-unit-label">m</span></div></label>
                    <label data-global-hr><span><?php echo stridebr_e(stridebr_t('pacer.web.optional_min_hr')); ?></span><div class="pacer-input-unit field-with-unit"><input type="number" name="heart_rate_floor_bpm" min="20" max="260" value="<?php echo stridebr_e((string) $editingHrFloor); ?>"><span class="pacer-input-unit-label">bpm</span></div></label>
                    <label data-global-hr><span><?php echo stridebr_e(stridebr_t('pacer.web.optional_max_hr')); ?></span><div class="pacer-input-unit field-with-unit"><input type="number" name="heart_rate_ceiling_bpm" min="20" max="260" value="<?php echo stridebr_e((string) $editingHrCeiling); ?>"><span class="pacer-input-unit-label">bpm</span></div></label>
                    <label><span><?php echo stridebr_e(stridebr_t('pacer.web.clock')); ?></span><select name="clock_mode"><option value="auto"<?php echo $editingClockMode === 'auto' ? ' selected' : ''; ?>><?php echo stridebr_e(stridebr_t('pacer.web.automatic')); ?></option><option value="elapsed"<?php echo $editingClockMode === 'elapsed' ? ' selected' : ''; ?>><?php echo stridebr_e(stridebr_t('pacer.web.elapsed_time')); ?></option><option value="moving"<?php echo $editingClockMode === 'moving' ? ' selected' : ''; ?>><?php echo stridebr_e(stridebr_t('pacer.web.moving_time')); ?></option></select></label>
                </div></details>
                <div class="pacer-custom" data-custom-segments hidden><div class="pacer-section-head"><div><span><?php echo stridebr_e(stridebr_t('pacer.web.segments')); ?></span><strong><?php echo stridebr_e(stridebr_t('pacer.web.segment_heading')); ?></strong></div><button type="button" class="secondary-button" data-add-pacer-segment><?php echo stridebr_e(stridebr_t('pacer.web.add_segment')); ?></button></div><div data-pacer-segments><?php foreach ($editingSegments as $index => $segment): ?><div class="pacer-segment-row" data-pacer-segment><input type="number" step="0.1" name="segments[<?php echo $index; ?>][start_km]" value="<?php echo stridebr_e((string) ($segment['start_distance_m'] / 1000)); ?>" aria-label="<?php echo stridebr_e(stridebr_t('pacer.web.segment_start')); ?>"><input type="number" step="0.1" name="segments[<?php echo $index; ?>][end_km]" value="<?php echo stridebr_e((string) ($segment['end_distance_m'] / 1000)); ?>" aria-label="<?php echo stridebr_e(stridebr_t('pacer.web.segment_end')); ?>"><input type="text" name="segments[<?php echo $index; ?>][pace]" value="<?php echo stridebr_e(stridebr_pacer_web_time((float) $segment['target_pace_s_per_km'])); ?>" aria-label="<?php echo stridebr_e(stridebr_t('pacer.web.target_pace')); ?>"><input type="number" name="segments[<?php echo $index; ?>][tolerance]" value="<?php echo stridebr_e((string) $segment['tolerance_s_per_km']); ?>" aria-label="<?php echo stridebr_e(stridebr_t('pacer.web.tolerance')); ?>"><input type="number" name="segments[<?php echo $index; ?>][hr_floor]" value="<?php echo stridebr_e((string) ($segment['heart_rate_floor_bpm'] ?? '')); ?>" aria-label="<?php echo stridebr_e(stridebr_t('pacer.web.min_hr')); ?>"><input type="number" name="segments[<?php echo $index; ?>][hr_ceiling]" value="<?php echo stridebr_e((string) ($segment['heart_rate_ceiling_bpm'] ?? '')); ?>" aria-label="<?php echo stridebr_e(stridebr_t('pacer.web.max_hr')); ?>"><button type="button" data-remove-pacer-segment aria-label="<?php echo stridebr_e(stridebr_t('pacer.web.remove_segment')); ?>">×</button></div><?php endforeach; ?></div></div>
                <section class="pacer-preview" data-pacer-preview><div class="pacer-preview-empty" role="status"><strong><?php echo stridebr_e(stridebr_t('pacer.web.preview')); ?></strong><span><?php echo stridebr_e(stridebr_t('pacer.web.generating')); ?></span></div></section>
                <section class="pacer-final-explainer"><strong><?php echo stridebr_e(stridebr_t('pacer.web.final_phase')); ?></strong><span><?php echo stridebr_e(stridebr_t('pacer.web.final_help')); ?></span><span data-best-effort-explainer<?php echo $editingGoalMode === 'best_effort' ? '' : ' hidden'; ?>><?php echo stridebr_e(stridebr_t('pacer.web.best_effort_help')); ?></span></section>
                <p class="pacer-note"><?php echo stridebr_e(stridebr_t('pacer.web.hr_note')); ?></p>
                <div class="pacer-actions"><a class="secondary-button" href="/user/pacer.php"><?php echo stridebr_e(stridebr_t('common.cancel')); ?></a><button type="submit" class="primary-button"><?php echo stridebr_e(stridebr_t('common.save')); ?></button></div>
            </form>
        </section>
    </div>
    <dialog class="pacer-help-dialog" id="pacer-help-dialog" data-pacer-help-dialog aria-labelledby="pacer-help-title">
        <div class="pacer-help-dialog-inner">
            <header><div><span><?php echo stridebr_e(stridebr_t('pacer.web.guide')); ?></span><h2 id="pacer-help-title"><?php echo stridebr_e(stridebr_t('pacer.web.help_title')); ?></h2></div><button type="button" class="pacer-help-close" data-pacer-help-close aria-label="<?php echo stridebr_e(stridebr_t('pacer.web.close_help')); ?>">×</button></header>
            <div class="pacer-help-content">
                <section data-pacer-help-section="goal"><h3><?php echo stridebr_e(stridebr_t('pacer.web.goal')); ?></h3><dl><div><dt><?php echo stridebr_e(stridebr_t('pacer.web.goal_mark')); ?></dt><dd><?php echo stridebr_e(stridebr_t('pacer.web.help_mark')); ?></dd></div><div><dt><?php echo stridebr_e(stridebr_t('pacer.web.goal_best')); ?></dt><dd><?php echo stridebr_e(stridebr_t('pacer.web.help_best')); ?></dd></div></dl></section>
                <section data-pacer-help-section="strategy"><h3><?php echo stridebr_e(stridebr_t('pacer.web.strategy')); ?></h3><dl><div><dt><?php echo stridebr_e(stridebr_t('pacer.web.even')); ?></dt><dd><?php echo stridebr_e(stridebr_t('pacer.web.help_even')); ?></dd></div><div><dt>Negative split</dt><dd><?php echo stridebr_e(stridebr_t('pacer.web.help_negative')); ?></dd></div><div><dt>Positive split</dt><dd><?php echo stridebr_e(stridebr_t('pacer.web.help_positive')); ?></dd></div><div><dt><?php echo stridebr_e(stridebr_t('pacer.web.custom')); ?></dt><dd><?php echo stridebr_e(stridebr_t('pacer.web.help_custom')); ?></dd></div></dl></section>
                <section data-pacer-help-section="advanced"><h3><?php echo stridebr_e(stridebr_t('pacer.web.advanced')); ?></h3><dl><div><dt><?php echo stridebr_e(stridebr_t('pacer.web.tolerance')); ?></dt><dd><?php echo stridebr_e(stridebr_t('pacer.web.help_tolerance')); ?></dd></div><div><dt><?php echo stridebr_e(stridebr_t('pacer.web.progression')); ?></dt><dd><?php echo stridebr_e(stridebr_t('pacer.web.help_progression')); ?></dd></div><div><dt><?php echo stridebr_e(stridebr_t('pacer.web.segment_distance')); ?></dt><dd><?php echo stridebr_e(stridebr_t('pacer.web.help_segment_distance')); ?></dd></div><div><dt><?php echo stridebr_e(stridebr_t('pacer.web.help_hr_label')); ?></dt><dd><?php echo stridebr_e(stridebr_t('pacer.web.help_hr')); ?></dd></div><div><dt><?php echo stridebr_e(stridebr_t('pacer.web.clock')); ?></dt><dd><?php echo stridebr_e(stridebr_t('pacer.web.help_clock')); ?></dd></div></dl></section>
            </div>
        </div>
    </dialog>
</main>
<?php require dirname(__DIR__, 2) . '/src/layout/footer.php'; ?>
</div>
<script src="<?php echo stridebr_e(stridebr_asset('/assets/js/pacer-web.js')); ?>"></script>
</body>
</html>

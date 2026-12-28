<?php

declare(strict_types=1);

require_once dirname(__DIR__, 2) . '/src/includes/errors.php';
require_once dirname(__DIR__, 2) . '/src/includes/app.php';
$idUsuario = stridebr_require_login();
require_once dirname(__DIR__, 2) . '/src/config/pg_config.php';
require_once dirname(__DIR__, 2) . '/src/function/atividade_modelo.php';
require_once dirname(__DIR__, 2) . '/src/function/activity_stream_service.php';
require_once dirname(__DIR__, 2) . '/src/function/zone_profile_service.php';
require_once dirname(__DIR__, 2) . '/src/function/sport_catalog.php';

date_default_timezone_set('America/Sao_Paulo');
$errors = [];
$returnTo = zoneProfileReturnTo((string) ($_REQUEST['return_to'] ?? ''));

function stridebr_zone_pace_seconds(string $value): ?float
{
    $value = trim($value);
    if ($value === '') return null;
    if (is_numeric($value)) return (float) $value;
    if (preg_match('/^(\d{1,3}):([0-5]\d)$/', $value, $match) !== 1) throw new InvalidArgumentException(stridebr_t('zones.pace_format'));
    return ((int) $match[1]) * 60 + (int) $match[2];
}

function stridebr_zone_pace_text(mixed $value): string
{
    if (!is_numeric($value)) return '';
    $seconds = max(0, (int) round((float) $value));
    return intdiv($seconds, 60) . ':' . str_pad((string) ($seconds % 60), 2, '0', STR_PAD_LEFT);
}

if ($_SERVER['REQUEST_METHOD'] === 'POST') {
    stridebr_verify_csrf();
    $action = trim((string) ($_POST['action'] ?? 'save'));
    try {
        if ($action === 'delete') {
            zoneProfileDelete($pdo, $idUsuario, trim((string) ($_POST['idprofile'] ?? '')));
            stridebr_flash('success', stridebr_t('zones.deleted'));
            header('Location: /user/zonas.php' . ($returnTo !== '' ? '?return_to=' . rawurlencode($returnTo) : ''));
            exit;
        }
        $type = zoneProfileNormalizeType((string) ($_POST['profile_type'] ?? ''));
        $zones = [];
        foreach ((array) ($_POST['zones'] ?? []) as $zone) {
            if (!is_array($zone)) continue;
            $code = strtoupper(trim((string) ($zone['code'] ?? '')));
            $label = trim((string) ($zone['label'] ?? ''));
            if ($code === '' && $label === '' && trim((string) ($zone['min'] ?? '')) === '' && trim((string) ($zone['max'] ?? '')) === '') continue;
            $min = $type === 'pace' ? stridebr_zone_pace_seconds((string) ($zone['min'] ?? '')) : (trim((string) ($zone['min'] ?? '')) === '' ? null : str_replace(',', '.', trim((string) $zone['min'])));
            $max = $type === 'pace' ? stridebr_zone_pace_seconds((string) ($zone['max'] ?? '')) : (trim((string) ($zone['max'] ?? '')) === '' ? null : str_replace(',', '.', trim((string) $zone['max'])));
            $zones[] = ['code' => $code, 'label' => $label, 'min' => $min, 'max' => $max];
        }
        zoneProfileSave($pdo, $idUsuario, [
            'profile_type' => $type,
            'name' => trim((string) ($_POST['name'] ?? '')),
            'sport' => trim((string) ($_POST['sport'] ?? '')),
            'is_default' => !empty($_POST['is_default']),
            'zones' => $zones,
        ], trim((string) ($_POST['idprofile'] ?? '')) ?: null);
        stridebr_flash('success', stridebr_t('zones.saved'));
        header('Location: ' . ($returnTo !== '' ? $returnTo : '/user/zonas.php'));
        exit;
    } catch (ZoneProfileValidationException $e) {
        $errors[] = stridebr_t($e->translationKey);
    } catch (Throwable $e) {
        $errors[] = $e instanceof InvalidArgumentException ? $e->getMessage() : stridebr_t($action === 'delete' ? 'zones.error.delete' : 'zones.error.save');
    }
}

$profiles = zoneProfileList($pdo, $idUsuario);
$catalog = atividadeListarCatalogo($pdo, $idUsuario);
$sportNames = sportCatalogDisplayNames($pdo, $idUsuario);
$editId = trim((string) ($_GET['edit'] ?? ''));
$returnQuery = $returnTo !== '' ? '&return_to=' . rawurlencode($returnTo) : '';
$editing = $editId !== '' ? zoneProfileGet($pdo, $idUsuario, $editId) : [];
$submitted = $_SERVER['REQUEST_METHOD'] === 'POST' && $action !== 'delete';
$values = $submitted ? $_POST : $editing;
$type = (string) ($values['profile_type'] ?? 'heart_rate');
$name = (string) ($values['name'] ?? '');
$sport = (string) ($submitted ? ($values['sport'] ?? '') : ($values['sport']['id'] ?? ''));
$isDefault = !empty($values['is_default']);
$zones = is_array($values['zones'] ?? null) ? array_values($values['zones']) : [];
if ($zones === []) {
    for ($i = 1; $i <= 5; $i++) $zones[] = ['code' => 'Z' . $i, 'label' => '', 'min' => '', 'max' => ''];
}
$renderZoneRow = static function (array $zone, int $index) use ($type, $submitted): void {
    $bound = static function (string $key) use ($zone, $type, $submitted): string {
        $value = $zone[$key] ?? '';
        return $type === 'pace' && !$submitted && is_numeric($value) ? stridebr_zone_pace_text($value) : (string) $value;
    };
    $zoneMin = $bound('min');
    $zoneMax = $bound('max');
    ?>
    <div class="zones-row" data-zone-row>
        <input type="text" name="zones[<?php echo $index; ?>][code]" maxlength="20" required value="<?php echo stridebr_e((string) ($zone['code'] ?? '')); ?>" placeholder="Z<?php echo $index + 1; ?>" aria-label="<?php echo stridebr_e(stridebr_t('zones.code')); ?>">
        <input type="text" name="zones[<?php echo $index; ?>][label]" maxlength="80" value="<?php echo stridebr_e((string) ($zone['label'] ?? '')); ?>" placeholder="<?php echo stridebr_e(stridebr_t('zones.optional_name')); ?>" aria-label="<?php echo stridebr_e(stridebr_t('zones.name')); ?>">
        <label><span><?php echo stridebr_e(stridebr_t('zones.lower_bound')); ?></span><input type="text" inputmode="decimal" name="zones[<?php echo $index; ?>][min]" value="<?php echo stridebr_e($zoneMin); ?>" data-zone-bound="min"></label>
        <label><span><?php echo stridebr_e(stridebr_t('zones.upper_bound')); ?></span><input type="text" inputmode="decimal" name="zones[<?php echo $index; ?>][max]" value="<?php echo stridebr_e($zoneMax); ?>" data-zone-bound="max"></label>
        <button type="button" data-zone-remove aria-label="<?php echo stridebr_e(stridebr_t('zones.remove')); ?>">×</button>
    </div>
    <?php
};
?>
<!DOCTYPE html>
<html lang="<?php echo function_exists('stridebr_html_lang') ? stridebr_e(stridebr_html_lang()) : 'pt-BR'; ?>">
<head>
    <?php if (function_exists('stridebr_ui_boot_script')) echo stridebr_ui_boot_script(); ?>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
    <link rel="icon" type="image/png" href="<?php echo stridebr_e(stridebr_asset('/assets/img/favicon/favicon.png')); ?>">
    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/style.css')); ?>">
    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/ui-refresh.css')); ?>">
    <link rel="stylesheet" href="<?php echo stridebr_e(stridebr_asset('/assets/css/zones.css')); ?>">
    <title><?php echo stridebr_e(stridebr_t('activity.detail_zones')); ?> | StrideBR</title>
</head>
<body>
<div class="container-fluid">
    <?php require dirname(__DIR__, 2) . '/src/layout/header.php'; ?>
    <main class="main-content zones-page layout-frame layout-standard" data-zone-page>
        <header class="zones-page-head layout-heading">
            <div><span><?php echo stridebr_e(stridebr_t('zones.settings_heading')); ?></span><h1><?php echo stridebr_e(stridebr_t('activity.detail_zones')); ?></h1><p><?php echo stridebr_e(stridebr_t('zones.intro')); ?></p></div>
            <div class="zones-page-actions"><button type="button" class="activity-secondary-button" data-zones-page-help>ⓘ <?php echo stridebr_e(stridebr_t('zones.help_title')); ?></button><a class="activity-secondary-button" href="/user/atividades.php"><?php echo stridebr_e(stridebr_t('nav.activities')); ?></a></div>
        </header>
        <dialog class="zones-help-dialog" data-zones-help-dialog aria-labelledby="zones-help-title">
            <form method="dialog">
                <header><strong id="zones-help-title"><?php echo stridebr_e(stridebr_t('zones.help_title')); ?></strong><button type="submit" value="cancel" aria-label="<?php echo stridebr_e(stridebr_t('common.close')); ?>">×</button></header>
                <p><?php echo stridebr_e(stridebr_t('zones.help_one')); ?></p>
                <p><?php echo stridebr_e(stridebr_t('zones.help_two')); ?></p>
                <p><?php echo stridebr_e(stridebr_t('zones.help_three')); ?></p>
                <div><button type="submit" class="activity-primary-action"><?php echo stridebr_e(stridebr_t('common.close')); ?></button></div>
            </form>
        </dialog>
        <?php foreach ($errors as $error): ?><div class="zones-error" role="alert"><?php echo stridebr_e($error); ?></div><?php endforeach; ?>
        <div class="zones-layout">
            <section class="zones-list">
                <div class="zones-section-head"><div><span><?php echo stridebr_e(stridebr_t('zones.profiles')); ?></span><strong><?php echo stridebr_e(stridebr_tn('zones.count.one', 'zones.count.other', count($profiles))); ?></strong></div><a href="/user/zonas.php?return_to=<?php echo rawurlencode($returnTo); ?>" class="activity-primary-action"><?php echo stridebr_e(stridebr_t('zones.new_profile')); ?></a></div>
                <?php if ($profiles === []): ?>
                    <div class="zones-empty"><strong><?php echo stridebr_e(stridebr_t('zones.empty')); ?></strong><span><?php echo stridebr_e(stridebr_t('zones.empty_help')); ?></span></div>
                <?php else: ?>
                    <div class="zones-profile-list">
                        <?php foreach ($profiles as $profile): ?>
                            <article class="zones-profile-card<?php echo $editId === (string) $profile['id'] ? ' is-active' : ''; ?>">
                                <div><span><?php echo stridebr_e($profile['profile_type'] === 'heart_rate' ? stridebr_t('activity.filter.heart_rate') : stridebr_t('activity.pace')); ?></span><strong><?php echo stridebr_e((string) $profile['name']); ?></strong><small><?php echo stridebr_e(isset($profile['sport']) ? ($sportNames[$profile['sport']['id']] ?? $profile['sport']['name']) : stridebr_t('zones.all_sports')); ?><?php echo !empty($profile['is_default']) ? ' · ' . stridebr_e(stridebr_t('zones.default')) : ''; ?></small></div>
                                <div class="zones-profile-actions"><a href="/user/zonas.php?edit=<?php echo rawurlencode((string) $profile['id']); ?><?php echo $returnQuery; ?>"><?php echo stridebr_e(stridebr_t('common.edit')); ?></a><form method="post" data-confirm="<?php echo stridebr_e(stridebr_t('zones.delete_confirm')); ?>"><?php echo stridebr_csrf_field(); ?><input type="hidden" name="action" value="delete"><input type="hidden" name="return_to" value="<?php echo stridebr_e($returnTo); ?>"><input type="hidden" name="idprofile" value="<?php echo stridebr_e((string) $profile['id']); ?>"><button type="submit"><?php echo stridebr_e(stridebr_t('common.delete')); ?></button></form></div>
                            </article>
                        <?php endforeach; ?>
                    </div>
                <?php endif; ?>
            </section>
            <section class="zones-editor">
                <div class="zones-section-head"><div><span><?php echo stridebr_e(stridebr_t($editing ? 'zones.edit_profile' : 'zones.new_profile')); ?></span><strong><?php echo stridebr_e($editing ? (string) $editing['name'] : stridebr_t('zones.manual_limits')); ?></strong></div></div>
                <form method="post" data-zone-form>
                    <?php echo stridebr_csrf_field(); ?>
                    <input type="hidden" name="action" value="save">
                    <input type="hidden" name="idprofile" value="<?php echo stridebr_e((string) ($editing['id'] ?? '')); ?>">
                    <input type="hidden" name="return_to" value="<?php echo stridebr_e($returnTo); ?>">
                    <div class="zones-fields">
                        <label><span><?php echo stridebr_e(stridebr_t('zones.type')); ?></span><select name="profile_type" data-zone-type><option value="heart_rate"<?php echo $type === 'heart_rate' ? ' selected' : ''; ?>><?php echo stridebr_e(stridebr_t('activity.filter.heart_rate')); ?></option><option value="pace"<?php echo $type === 'pace' ? ' selected' : ''; ?>><?php echo stridebr_e(stridebr_t('activity.pace')); ?></option></select></label>
                        <label><span><?php echo stridebr_e(stridebr_t('common.name')); ?></span><input type="text" name="name" maxlength="80" required value="<?php echo stridebr_e($name); ?>" placeholder="<?php echo stridebr_e(stridebr_t('zones.name_example')); ?>"></label>
                        <label><span><?php echo stridebr_e(stridebr_t('common.sport')); ?></span><select name="sport"><option value=""><?php echo stridebr_e(stridebr_t('zones.all_sports')); ?></option><?php foreach ($catalog as $item): ?><option value="<?php echo stridebr_e((string) $item['idmodalidade']); ?>"<?php echo $sport === (string) $item['idmodalidade'] ? ' selected' : ''; ?>><?php echo stridebr_e($sportNames[$item['idmodalidade']] ?? (string) $item['nome']); ?></option><?php endforeach; ?></select></label>
                        <label class="zones-default"><input type="checkbox" name="is_default" value="1"<?php echo $isDefault ? ' checked' : ''; ?>><span><?php echo stridebr_e(stridebr_t('zones.default_scope')); ?></span></label>
                    </div>
                    <div class="zones-table-head"><div><strong><?php echo stridebr_e(stridebr_t('zones.ranges')); ?></strong><span data-zone-unit><?php echo $type === 'pace' ? 'mm:ss/km' : 'bpm'; ?></span></div><button type="button" class="activity-secondary-button" data-zone-add><?php echo stridebr_e(stridebr_t('zones.add')); ?></button></div>
                    <div class="zones-rows" data-zone-rows>
                        <?php foreach ($zones as $index => $zone) $renderZoneRow(is_array($zone) ? $zone : [], $index); ?>
                    </div>
                    <template data-zone-row-template><?php $renderZoneRow([], 0); ?></template>
                    <p class="zones-help"><?php echo stridebr_e(stridebr_t('zones.continuity_help')); ?></p>
                    <div class="zones-form-actions"><a class="activity-secondary-button" href="<?php echo stridebr_e($returnTo !== '' ? $returnTo : '/user/zonas.php'); ?>"><?php echo stridebr_e(stridebr_t('common.cancel')); ?></a><button class="activity-primary-action" type="submit"><?php echo stridebr_e(stridebr_t('common.save')); ?></button></div>
                </form>
            </section>
        </div>
    </main>
    <?php require dirname(__DIR__, 2) . '/src/layout/footer.php'; ?>
</div>
<script src="<?php echo stridebr_e(stridebr_asset('/assets/js/zone-profiles.js')); ?>"></script>
</body>
</html>

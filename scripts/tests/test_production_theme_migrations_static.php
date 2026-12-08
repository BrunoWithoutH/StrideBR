<?php

declare(strict_types=1);

$root = dirname(__DIR__, 2);
$i18n = (string) file_get_contents($root . '/src/includes/i18n.php');
$boot = (string) file_get_contents($root . '/public/assets/js/ui-boot.js');
require_once $root . '/src/includes/http_headers.php';
$htaccess = stridebr_content_security_policy();
$diagnostics = (string) file_get_contents($root . '/public/admin/diagnostics.php');
$rc = (string) file_get_contents($root . '/src/database/migrations/20260903_v1_rc.sql');

$checks = 0;
$assert = static function (bool $condition, string $message) use (&$checks): void {
    $checks++;
    if (!$condition) {
        fwrite(STDERR, "Falha produção/theme/migrations: {$message}\n");
        exit(1);
    }
};

$assert(str_contains($htaccess, "script-src 'self' https://unpkg.com"), 'CSP de produção deve continuar sem liberar script inline.');
$assert(str_contains($i18n, "stridebr_asset('/assets/js/ui-boot.js')"), 'boot de tema deve usar arquivo JS same-origin.');
$assert(!str_contains($i18n, '<script data-stridebr-ui-boot>(function()'), 'boot inline antigo não pode voltar.');
$assert(str_contains($boot, 'document.currentScript'), 'boot externo deve ler as preferências renderizadas pelo servidor.');
$assert(str_contains($boot, "root.dataset.theme = theme"), 'boot externo deve aplicar data-theme.');
$assert(str_contains($boot, "root.dataset.themeMode = theme"), 'boot externo deve aplicar data-theme-mode.');
$assert(str_contains($diagnostics, "preg_match_all('/^-- Consolidated from:"), 'diagnóstico deve reconhecer migrations consolidadas pela RC.');
$assert(str_contains($diagnostics, '$currentApplied'), 'diagnóstico deve contar apenas migrations atuais no indicador.');
$assert(str_contains($diagnostics, '$orphanHistory'), 'diagnóstico deve manter alerta para histórico realmente órfão.');
$assert(str_contains($diagnostics, '$orphanHistory === []'), 'histórico órfão deve impedir readiness verde.');
preg_match_all('/^-- Consolidated from:\s*([^\r\n]+\.sql)\s*$/m', $rc, $matches);
$consolidated = array_values(array_map('basename', $matches[1] ?? []));
$assert(count($consolidated) === 36, 'RC deve expor as 36 migrations intermediárias consolidadas desta release.');
$current = array_values(array_map('basename', glob($root . '/src/database/migrations/*.sql') ?: []));
$appliedSimulation = array_values(array_unique(array_merge($current, $consolidated)));
$unknownSimulation = array_values(array_diff($appliedSimulation, $current));
$consolidatedSimulation = array_values(array_intersect($unknownSimulation, $consolidated));
$orphanSimulation = array_values(array_diff($unknownSimulation, $consolidated));
$assert(count($current) === 35 && in_array('20261201_persistent_web_login_v1.sql', $current, true) && in_array('20261208_exercise_goblet_squat.sql', $current, true), 'deploy atual deve possuir as 35 migrations, incluindo login persistente e a classificação do agachamento goblet.');
$assert(in_array('20260923_workout_builder_v2.sql', $current, true), 'deploy atual precisa incluir a migration Workout Builder V2.');
$assert(in_array('20260924_session_snapshot_fidelity.sql', $current, true), 'deploy atual precisa incluir a migration de fidelidade do snapshot de sessão.');
$assert(in_array('20260920_coach_workspace_v1.sql', $current, true), 'deploy atual precisa incluir a migration Coach Workspace V1.');
$assert(in_array('20260917_shared_activity_v1.sql', $current, true), 'deploy atual precisa incluir a migration Shared Activity V1.');
$assert(in_array('20260918_external_sports_events_v1.sql', $current, true), 'deploy atual precisa incluir a migration External Sports Events V1.');
$assert(in_array('20260914_progress_b5_combat.sql', $current, true), 'migration B5 deve integrar o registry atual.');
$assert(in_array('20260914_mobile_workouts_v1.sql', $current, true), 'migration Mobile Workouts v1 deve integrar o registry atual.');
$assert(in_array('20260914_mobile_workouts_v1_exercise_snapshot.sql', $current, true), 'migration de snapshot de exercícios do Mobile Workouts v1 deve integrar o registry atual.');
$assert(in_array('20260914_mobile_workout_session_v1.sql', $current, true), 'migration Mobile Workout Session v1 deve integrar o registry atual.');
$assert(in_array('20260915_mobile_progress_platform_v1.sql', $current, true), 'migration Mobile Progress Platform v1 deve integrar o registry atual.');
$assert(in_array('20260915_activity_streams_analysis_pacer_v1.sql', $current, true), 'migration Activity Streams + Analysis + Pacer v1 deve integrar o registry atual.');
$assert(in_array('20260915_web_product_expansion_v1.sql', $current, true), 'migration Web Product Expansion v1 deve integrar o registry atual.');
$assert(in_array('20260915_institutional_athlete_surface_v1.sql', $current, true), 'migration Institutional Athlete Surface v1 deve integrar o registry atual.');
$assert(in_array('20260915_z_mobile_activity_publish_p0.sql', $current, true), 'repair P0 de publicação mobile deve integrar o registry atual.');
$assert(count($appliedSimulation) === 71, 'histórico após as migrations aditivas deve totalizar 71 registros.');
$assert(count($consolidatedSimulation) === 36, 'os 36 registros sem arquivo devem ser reconhecidos como consolidados.');
$assert($orphanSimulation === [], 'o histórico consolidado mais a migration aditiva não deve produzir registros órfãos.');

printf("✓ production theme/migrations static: %d assertions\n", $checks);

<?php
declare(strict_types=1);
require_once __DIR__ . '/../../src/function/activity_file_exchange.php';
return function (PDO $pdo): void {
    $a = alphaTestUser($pdo, 'security_2026_a');
    $b = alphaTestUser($pdo, 'security_2026_b');
    $payload = ['idmodelo' => alphaTestGeneralModel($pdo), 'titulo' => 'Private baseline', 'data_inicio' => '2026-09-01 08:00', 'status' => 'concluido', 'visibilidade' => 'privado'];
    $activity = atividadeSalvarRegistro($pdo, $a, $payload);
    AlphaTest::same([], atividadeCarregarRegistro($pdo, $activity, $b), 'Activity IDOR read');
    AlphaTest::throws(fn() => atividadeSalvarRegistro($pdo, $b, $payload, $activity), 'Activity IDOR edit');
    AlphaTest::assert(!atividadeExcluirRegistro($pdo, $activity, $b), 'Activity IDOR delete');
    AlphaTest::throws(fn() => atividadeArquivoExportData($pdo, $b, $activity), 'Activity IDOR export');
    AlphaTest::same($activity, atividadeArquivoExportData($pdo, $a, $activity)['record']['idregistro'] ?? null, 'Owner export');
    $schedule = cronogramaCriar($pdo, $a, 'Security private schedule');
    AlphaTest::same([], cronogramaBuscar($pdo, $schedule, $b), 'Schedule IDOR');
    AlphaTest::assert(!cronogramaExcluir($pdo, $schedule, $b), 'Schedule IDOR delete');
    $equipment = atividadeSalvarEquipamento($pdo, $a, ['nome' => 'Security equipment', 'tipo' => 'tenis']);
    AlphaTest::throws(fn() => atividadeSalvarEquipamento($pdo, $b, ['nome' => 'Changed', 'tipo' => 'tenis'], $equipment), 'Equipment IDOR');
    AlphaTest::throws(fn() => treinadorAtividadeReadOnly($pdo, $b, $a, $activity), 'Unrelated coach read');
    foreach (['gpx', 'tcx'] as $ext) {
        foreach (['not xml', '<gpx><trk>', '<!DOCTYPE gpx><gpx/>', '<other/>'] as $invalid) {
            AlphaTest::throws(fn() => atividadeArquivoAnalisar('upload.' . $ext, $invalid), 'Malformed/XML declaration accepted');
        }
    }
    AlphaTest::throws(fn() => atividadeArquivoAnalisar('upload.php', 'plain text'), 'Disallowed extension accepted');
    AlphaTest::throws(fn() => atividadeArquivoAnalisar('upload.gpx', str_repeat('x', STRIDEBR_ACTIVITY_FILE_MAX_BYTES + 1)), 'Oversize accepted');
    $gpx = '<gpx version="1.1"><trk><trkseg><trkpt lat="-30" lon="-51"></trkpt><trkpt lat="-30.01" lon="-51.01"></trkpt></trkseg></trk></gpx>';
    AlphaTest::same('gpx', atividadeArquivoAnalisar('valid.gpx', $gpx)['format'], 'Valid GPX rejected');
    AlphaTest::same('tcx', atividadeArquivoAnalisar('valid.tcx', '<TrainingCenterDatabase><Activities/></TrainingCenterDatabase>')['format'], 'Valid TCX rejected');
};

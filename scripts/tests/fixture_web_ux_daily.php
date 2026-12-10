<?php

declare(strict_types=1);

if (PHP_SAPI !== 'cli' || getenv('STRIDEBR_DB_NAME') !== 'stridebr_exchange_test') {
    throw new RuntimeException('Use o banco descartável stridebr_exchange_test.');
}

require __DIR__ . '/bootstrap.php';
require_once dirname(__DIR__, 2) . '/src/function/activity_file_exchange.php';

$accounts = [];
$verified = $pdo->prepare('UPDATE usuarios SET verificado=TRUE,email_verificado_em=NOW(),termos_versao=:terms,privacidade_versao=:privacy WHERE idusuario=:id');
foreach (['empty', 'with_routes'] as $role) {
    $suffix = 'web-ux-' . bin2hex(random_bytes(4));
    $id = alphaTestUser($pdo, $suffix);
    $verified->execute([':terms' => stridebr_terms_version(), ':privacy' => stridebr_privacy_version(), ':id' => $id]);
    $accounts[$role] = ['email' => $suffix . '@alpha-test.invalid', 'id' => $id];
}

$owner = $accounts['with_routes']['id'];
$activities = [];
foreach (['recorded' => [100, 112, 107], 'terrain' => [200, 212, 207], 'no_altitude' => []] as $kind => $altitudes) {
    $start = new DateTimeImmutable('2026-10-' . (10 + count($activities)) . 'T12:00:00Z');
    $date = $start->format(DATE_ATOM);
    $points = '';
    for ($i = 0; $i < 3; $i++) {
        $time = $start->modify('+' . ($i * 100) . ' seconds')->format(DATE_ATOM);
        $latitude = -23 + $i * 0.002;
        $altitude = isset($altitudes[$i]) ? '<AltitudeMeters>' . $altitudes[$i] . '</AltitudeMeters>' : '';
        $points .= "<Trackpoint><Time>{$time}</Time><Position><LatitudeDegrees>{$latitude}</LatitudeDegrees><LongitudeDegrees>-46</LongitudeDegrees></Position>{$altitude}<DistanceMeters>" . ($i * 250) . '</DistanceMeters></Trackpoint>';
    }
    $xml = '<TrainingCenterDatabase xmlns="http://www.garmin.com/xmlschemas/TrainingCenterDatabase/v2"><Activities><Activity Sport="Running">'
        . "<Id>{$date}</Id><Lap StartTime=\"{$date}\"><TotalTimeSeconds>200</TotalTimeSeconds><DistanceMeters>500</DistanceMeters><Track>{$points}</Track></Lap>"
        . '</Activity></Activities></TrainingCenterDatabase>';
    $tmp = tempnam(sys_get_temp_dir(), 'stridebr-ux-tcx-');
    try {
        file_put_contents($tmp, $xml);
        $preview = atividadeArquivoCriarPreview($pdo, $owner, ['error' => UPLOAD_ERR_OK, 'tmp_name' => $tmp, 'name' => $kind . '.tcx']);
        $title = 'TCX UX ' . $kind;
        $id = atividadeArquivoConfirmarImportacao($pdo, $owner, $preview['id'], ['title' => $title]);
    } finally {
        unlink($tmp);
    }
    if ($kind === 'terrain') {
        $route = $pdo->prepare("UPDATE rotas_atividade SET ganho_elevacao_m=236, perda_elevacao_m=95, fonte_elevacao='open-meteo-copernicus' WHERE idregistro=:id");
        $route->execute([':id' => $id]);
    }
    $activities[$kind] = ['id' => $id, 'title' => $title];
}

echo json_encode(['accounts' => $accounts, 'activities' => $activities], JSON_THROW_ON_ERROR), PHP_EOL;

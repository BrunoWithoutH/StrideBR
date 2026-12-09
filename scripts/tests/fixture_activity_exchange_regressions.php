<?php

declare(strict_types=1);

if (PHP_SAPI !== 'cli' || getenv('STRIDEBR_DB_NAME') !== 'stridebr_exchange_test') {
    throw new RuntimeException('Use o banco descartável stridebr_exchange_test.');
}

require __DIR__ . '/bootstrap.php';
require_once dirname(__DIR__, 2) . '/src/function/zone_profile_service.php';

$suffix = 'exchange-' . bin2hex(random_bytes(4));
$user = alphaTestUser($pdo, $suffix);
$stmt = $pdo->prepare('UPDATE usuarios SET verificado=TRUE,email_verificado_em=NOW(),termos_versao=:terms,privacidade_versao=:privacy WHERE idusuario=:id');
$stmt->execute([':terms' => stridebr_terms_version(), ':privacy' => stridebr_privacy_version(), ':id' => $user]);

$profiles = ['pace' => ['Ritmo QA', [240, 300, 360, 420, 480, 540]], 'heart_rate' => ['FC QA', [100, 120, 140, 160, 180, 200]]];
foreach ($profiles as $type => [$name, $limits]) {
    $zones = [];
    for ($i = 1; $i < count($limits); $i++) {
        $zones[] = ['code' => 'Z' . $i, 'min' => $limits[$i - 1], 'max' => $limits[$i]];
    }
    zoneProfileSave($pdo, $user, ['profile_type' => $type, 'name' => $name, 'sport' => 'corrida', 'is_default' => true, 'zones' => $zones]);
}

echo $suffix . '@alpha-test.invalid', PHP_EOL;

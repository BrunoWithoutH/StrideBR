<?php

declare(strict_types=1);

require __DIR__ . '/bootstrap.php';

if ($alphaTestDatabase !== 'stridebr_activities_round3_browser_test' || !stridebr_is_development()) {
    throw new RuntimeException('Use o banco descartável da Rodada 3.');
}
require_once dirname(__DIR__, 2) . '/src/function/workout_session_service.php';

$fixture = ['accounts' => []];
foreach (['user', 'empty'] as $role) {
    $suffix = 'ux-act-' . bin2hex(random_bytes(5));
    $id = alphaTestUser($pdo, $suffix);
    $password = bin2hex(random_bytes(16));
    $update = $pdo->prepare('UPDATE usuarios SET senhausuario = :password, verificado = TRUE,
        email_verificado_em = NOW(), termos_versao = :terms, privacidade_versao = :privacy WHERE idusuario = :id');
    $update->execute([
        'id' => $id, 'password' => stridebr_password_hash($password),
        'terms' => stridebr_terms_version(), 'privacy' => stridebr_privacy_version(),
    ]);
    $fixture['accounts'][$role] = ['email' => $suffix . '@alpha-test.invalid', 'password' => $password];
    if ($role === 'user') $user = $id;
}

$base = ['idmodelo' => alphaTestRouteModel($pdo), 'status' => 'concluido', 'visibilidade' => 'privado'];
$fixture['route'] = atividadeSalvarRegistro($pdo, $user, $base + [
    'titulo' => 'Corrida QA com rota', 'data_inicio' => '2026-12-09 08:00',
    'duracao_segundos' => 1500, 'distancia_metros' => 4200,
    'rota_coordenadas' => ['type' => 'LineString', 'coordinates' => [[-51.23, -30.03], [-51.22, -30.025], [-51.21, -30.03]]],
    'ocultar_inicio_m' => 200, 'ocultar_fim_m' => 200, 'origem' => 'gps',
]);
$fixture['manual'] = atividadeSalvarRegistro($pdo, $user, $base + [
    'titulo' => 'Corrida QA manual', 'data_inicio' => '2026-12-08 08:00',
    'duracao_segundos' => 1260, 'distancia_metros' => 3000, 'origem' => 'manual',
]);
$fixture['android'] = atividadeSalvarRegistro($pdo, $user, $base + [
    'titulo' => 'Corrida QA Android', 'data_inicio' => '2026-12-07 08:00',
    'duracao_segundos' => 900, 'distancia_metros' => 2500, 'origem' => 'gps',
]);
$provider = $pdo->prepare("UPDATE registros_atividade SET origem_provedor = 'stridebr_android' WHERE idregistro = :id AND idusuario = :usuario");
$provider->execute(['id' => $fixture['android'], 'usuario' => $user]);
$fixture['schedule'] = cronogramaCriar($pdo, $user, 'Rotina de QA');
$fixture['workout'] = cronogramaSalvarTreino($pdo, $user, [
    'idcronograma' => $fixture['schedule'], 'titulo' => 'Musculação planejada QA',
    'idmodalidade' => 'm_musculacao', 'dia_semana' => 4, 'hora_inicio' => '07:00', 'hora_fim' => '08:00',
    'vigencia_inicio' => '2026-12-10', 'vigencia_fim' => '2026-12-10',
]);

echo json_encode($fixture, JSON_THROW_ON_ERROR), PHP_EOL;

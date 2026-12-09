<?php

declare(strict_types=1);

if (PHP_SAPI !== 'cli' || getenv('STRIDEBR_APP_ENV') !== 'development'
    || !str_ends_with((string) getenv('STRIDEBR_DB_NAME'), '_test')) {
    throw new RuntimeException('Use um PostgreSQL descartável em development.');
}

require_once dirname(__DIR__, 2) . '/src/includes/app.php';
require_once dirname(__DIR__, 2) . '/src/config/pg_config.php';
require_once dirname(__DIR__, 2) . '/src/function/cronograma.php';
require_once dirname(__DIR__, 2) . '/src/function/pacer_service.php';

foreach (['review_empty', 'review_route'] as $user) {
    $pdo->prepare("INSERT INTO usuarios (idusuario,nomeusuario,emailusuario,senhausuario,username,statususuario,onboarding_concluido)
        VALUES (:id,'QA Routes',:email,:password,:id,'Ativo',TRUE) ON CONFLICT (idusuario) DO NOTHING")
        ->execute([':id' => $user, ':email' => $user . '@example.invalid', ':password' => stridebr_password_hash('Routes-Fixture-Test-42!')]);

    if (pacerPlanList($pdo, $user) === []) {
        pacerPlanSave($pdo, $user, ['name' => 'QA Active Pacer', 'sport' => 'm_corrida', 'strategy' => 'even', 'target_time_s' => 3000, 'target_distance_m' => 10000]);
    }
}

$pdo->exec("INSERT INTO rotas_salvas (idrota_salva,idusuario,nome,idmodalidade,coordenadas,privacidade)
    VALUES ('review_private','review_route','Private route fixture','m_corrida',
    '{\"type\":\"LineString\",\"coordinates\":[[-46.60,-23.50],[-46.60,-23.51]]}'::jsonb,'privado')
    ON CONFLICT (idrota_salva) DO NOTHING");

$catalog = cronogramaListarExerciciosBiblioteca($pdo, 'review_route');
foreach (['Halter' => 'halteres', 'Barra' => 'barra'] as $name => $equipment) {
    $title = 'QA Review Catalog ' . $name;
    if (!in_array($title, array_column($catalog, 'nome'), true)) {
        cronogramaCriarExercicioCompleto($pdo, 'review_route', $title, null, [], [], null, null, [], $equipment);
    }
}

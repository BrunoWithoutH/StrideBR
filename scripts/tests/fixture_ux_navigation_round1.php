<?php

declare(strict_types=1);

if (PHP_SAPI !== 'cli' || getenv('STRIDEBR_DB_NAME') !== 'stridebr_navigation_test') {
    throw new RuntimeException('Use o banco descartável stridebr_navigation_test.');
}

require __DIR__ . '/bootstrap.php';

$enabled = !in_array('--flags-off', $argv, true);
$flags = $pdo->prepare("UPDATE feature_flags SET ativo = :enabled WHERE chave IN ('trainer.enabled', 'monthly_calendar.enabled')");
$flags->bindValue(':enabled', $enabled, PDO::PARAM_BOOL);
$flags->execute();

$fixture = ['features' => $enabled, 'accounts' => []];
$verified = $pdo->prepare('UPDATE usuarios SET senhausuario = :password, papelusuario = :role, verificado = TRUE,
    email_verificado_em = NOW(), termos_versao = :terms, privacidade_versao = :privacy WHERE idusuario = :id');
foreach (['user', 'admin'] as $role) {
    $suffix = 'ux-nav-' . bin2hex(random_bytes(4));
    $id = alphaTestUser($pdo, $suffix);
    $password = bin2hex(random_bytes(16));
    $verified->execute([
        ':password' => stridebr_password_hash($password), ':role' => $role, ':terms' => stridebr_terms_version(),
        ':privacy' => stridebr_privacy_version(), ':id' => $id,
    ]);
    $fixture['accounts'][$role] = ['email' => $suffix . '@alpha-test.invalid', 'password' => $password];
    if ($role === 'user') {
        $fixture['schedule'] = cronogramaCriar($pdo, $id, 'Rotina de QA');
        $fixture['workout'] = cronogramaSalvarTreinoModelo($pdo, $id, ['titulo' => 'Treino salvo de QA']);
        if (in_array('--with-scheduled-workout', $argv, true)) {
            $fixture['scheduledWorkout'] = cronogramaSalvarTreino($pdo, $id, [
                'idcronograma' => $fixture['schedule'], 'titulo' => 'Treino agendado de QA',
                'dia_semana' => 1, 'hora_inicio' => '08:00', 'hora_fim' => '09:00',
            ]);
        }
        if (in_array('--with-layout-content', $argv, true)) {
            $route = ['type' => 'LineString', 'coordinates' => [[-51.23, -30.03], [-51.22, -30.02]]];
            $routeId = atividadeGerarId();
            $insertRoute = $pdo->prepare("INSERT INTO rotas_salvas
                (idrota_salva, idusuario, nome, idmodalidade, coordenadas, privacidade)
                VALUES (:id, :user, 'Rota de QA', 'm_corrida', CAST(:coordinates AS jsonb), 'privado')");
            $insertRoute->execute([':id' => $routeId, ':user' => $id, ':coordinates' => json_encode($route, JSON_THROW_ON_ERROR)]);
            $fixture['route'] = $routeId;
            $fixture['activities'] = [];
            foreach (['08:00', '10:00'] as $time) {
                $fixture['activities'][] = atividadeSalvarRegistro($pdo, $id, [
                    'idmodelo' => alphaTestRouteModel($pdo),
                    'titulo' => 'Atividade de QA ' . $time,
                    'data_inicio' => date('Y-m-d') . ' ' . $time,
                    'duracao_segundos' => 1200,
                    'distancia_metros' => 3000,
                    'status' => 'concluido',
                    'visibilidade' => 'privado',
                    'rota_coordenadas' => $route,
                ]);
            }
        }
    }
}

echo json_encode($fixture, JSON_THROW_ON_ERROR), PHP_EOL;

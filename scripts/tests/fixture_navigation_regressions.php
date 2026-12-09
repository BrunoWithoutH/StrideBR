<?php

declare(strict_types=1);

if (PHP_SAPI !== 'cli' || getenv('STRIDEBR_DB_NAME') !== 'stridebr_navigation_test') {
    throw new RuntimeException('Use o banco descartável stridebr_navigation_test.');
}

require_once dirname(__DIR__, 2) . '/src/includes/app.php';
require_once dirname(__DIR__, 2) . '/src/config/pg_config.php';

$suffix = bin2hex(random_bytes(4));
$password = bin2hex(random_bytes(16));
$passwordHash = stridebr_password_hash($password);
$accounts = [];

$pdo->beginTransaction();
$pdo->exec("UPDATE feature_flags SET ativo = TRUE WHERE chave IN ('trainer.enabled', 'monthly_calendar.enabled')");
$pdo->exec("UPDATE feature_flags SET ativo = FALSE WHERE chave = 'public_profiles.enabled'");
$insert = $pdo->prepare("INSERT INTO usuarios (idusuario, nomeusuario, nome_exibicao, emailusuario, senhausuario, username,
    statususuario, onboarding_concluido, modo_treinador, descobrivel, visibilidadeperfil, termos_versao, privacidade_versao,
    verificado, email_verificado_em)
    VALUES (:id, :name, :name, :email, :password, :username, 'Ativo', TRUE, FALSE, TRUE, 'privado', :terms, :privacy, TRUE, NOW())");

foreach (['coach' => 'Treinador QA', 'athlete' => 'Último Atleta QA'] as $role => $name) {
    $id = 'nav_' . $role . '_' . $suffix;
    $email = $id . '@alpha-test.invalid';
    $username = $role === 'coach' ? $id : null;
    $insert->execute([
        'id' => $id,
        'name' => $name,
        'email' => $email,
        'password' => $passwordHash,
        'username' => $username,
        'terms' => stridebr_terms_version(),
        'privacy' => stridebr_privacy_version(),
    ]);
    $accounts[$role] = ['id' => $id, 'name' => $name, 'email' => $email, 'username' => $username];
}

$prefix = 'nav_roster_' . $suffix;
$rosterUsers = $pdo->prepare("INSERT INTO usuarios (idusuario, nomeusuario, senhausuario, emailusuario)
    SELECT :prefix || n, 'Atleta da lista ' || n, :password, :prefix || n || '@alpha-test.invalid'
    FROM generate_series(1, 50) AS n");
$rosterUsers->execute(['prefix' => $prefix, 'password' => $passwordHash]);
$roster = $pdo->prepare("INSERT INTO vinculos_treinador_atleta (idvinculo, idtreinador, idatleta, solicitado_por, status, aceito_em)
    SELECT idusuario, :coach, idusuario, 'treinador', 'aceito', NOW()
    FROM usuarios WHERE starts_with(idusuario, :prefix)");
$roster->execute(['coach' => $accounts['coach']['id'], 'prefix' => $prefix]);
$pdo->commit();

echo json_encode(['accounts' => $accounts, 'password' => $password, 'workout' => 'Treino prescrito QA ' . $suffix], JSON_THROW_ON_ERROR), PHP_EOL;

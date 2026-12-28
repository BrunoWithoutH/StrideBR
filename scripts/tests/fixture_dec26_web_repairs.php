<?php

declare(strict_types=1);

if (PHP_SAPI !== 'cli' || getenv('STRIDEBR_DB_NAME') !== 'stridebr_dec26_browser_test') {
    throw new RuntimeException('Use o banco descartável stridebr_dec26_browser_test.');
}
require __DIR__ . '/bootstrap.php';

if (!stridebr_is_development()) throw new RuntimeException('Use somente o ambiente local de QA.');
date_default_timezone_set('America/Sao_Paulo');

$fixture = ['accounts' => []];
$users = [];
$verify = $pdo->prepare('UPDATE usuarios SET senhausuario=:password, verificado=TRUE, email_verificado_em=NOW(),
    termos_versao=:terms, privacidade_versao=:privacy, username=NULL WHERE idusuario=:id');
foreach (['progress', 'athlete', 'other'] as $role) {
    $suffix = 'dec26-' . bin2hex(random_bytes(5));
    $id = alphaTestUser($pdo, $suffix);
    $password = bin2hex(random_bytes(16));
    $verify->execute([':password' => stridebr_password_hash($password), ':terms' => stridebr_terms_version(),
        ':privacy' => stridebr_privacy_version(), ':id' => $id]);
    $users[$role] = $id;
    $fixture['accounts'][$role] = ['email' => $suffix . '@alpha-test.invalid', 'password' => $password];
}

$runModel = 'md_corrida';
$distanceField = array_values(array_filter(atividadeBuscarCamposModelo($pdo, $runModel),
    static fn(array $field): bool => $field['slug'] === 'distancia'))[0];
$log = static function (string $owner, string $title, DateTimeImmutable $date, float $km, int $minutes, array $equipment = []) use ($pdo, $runModel, $distanceField): string {
    $distance = $distanceField['unidade_simbolo'] === 'km' ? $km : $km * 1000;
    $values = [$distanceField['idcampo'] => $distance];
    return atividadeSalvarRegistro($pdo, $owner, [
        'idmodelo' => $runModel,
        'titulo' => $title,
        'data_inicio' => $date->format('Y-m-d H:i:s'),
        'data_fim' => $date->modify("+{$minutes} minutes")->format('Y-m-d H:i:s'),
        'status' => 'concluido',
        'visibilidade' => 'privado',
        'record_values' => $distanceField['escopo'] === 'registro' ? $values : [],
        'unidades' => $distanceField['escopo'] === 'registro' ? [] : [['values' => $values]],
        'equipamentos' => $equipment,
    ]);
};

$today = new DateTimeImmutable('today');
$first = $today->modify('-27 days');
$next = $today->modify('+1 day');
$fixture['first'] = $first->format('Y-m-d');
$fixture['last'] = $today->format('Y-m-d');
$fixture['startLabel'] = stridebr_format_date_short($first, 'pt-BR');
$fixture['endLabel'] = stridebr_format_date_short($today, 'pt-BR');
$log($users['progress'], 'QA Antes da meia-noite inicial', $first->modify('-1 second'), 40, 50);
$log($users['progress'], 'QA Meia-noite inicial', $first, 2, 12);
$log($users['progress'], 'QA Mesmo dia civil', $first->setTime(23, 30), 3, 18);
$log($users['progress'], 'QA Segundo anterior ao fim', $next->modify('-1 second'), 4, 20);
$log($users['progress'], 'QA Meia-noite final', $next, 60, 60);

$user = $users['athlete'];
$active = atividadeSalvarEquipamento($pdo, $user, ['nome' => 'Tênis ativo QA', 'categoria' => 'tenis']);
$archived = atividadeSalvarEquipamento($pdo, $user, ['nome' => 'Tênis arquivado QA', 'categoria' => 'tenis']);
$fixture['equipment'] = ['active' => $active, 'archived' => $archived];
$fixture['active_activity'] = $log($user, 'QA Atividade do tênis ativo', $today->setTime(6, 0), 4, 20, [$active]);
for ($index = 1; $index <= 20; $index++) {
    $log($user, 'QA Atividade mais recente ' . $index, $today->modify("-{$index} days")->setTime(8, 0), 1, 5);
}
$fixture['archived_activity'] = $log($user, 'QA Atividade do tênis arquivado', $today->modify('-25 days'), 5, 25, [$archived]);
atividadeDefinirEquipamentoAtivo($pdo, $user, $archived, false);
$fixture['private_activity'] = $log($users['other'], 'QA Registro privado de outro atleta', $today->setTime(8, 0), 2, 10);

$fixture['schedule'] = cronogramaCriar($pdo, $user, 'Agenda fictícia QA');
$fixture['workout'] = cronogramaSalvarTreinoModelo($pdo, $user, ['titulo' => 'Prescrições QA', 'idmodalidade' => 'm_musculacao']);
cronogramaSalvarExerciciosTreinoModelo($pdo, $user, $fixture['workout'], [
    ['nome' => 'Força QA', 'tracking_mode' => 'load_reps', 'prescription' => ['sets' => 3,
        'reps' => ['mode' => 'fixed', 'value' => 10], 'load' => ['value' => 12.5, 'unit' => 'kg'], 'rest_after_s' => 60]],
    ['nome' => 'Tempo e distância QA', 'tracking_mode' => 'duration_distance', 'prescription' => [
        'duration_s' => 90, 'distance_m' => 1500, 'distance_display_unit' => 'km', 'rest_after_s' => 0]],
    ['nome' => 'Cluster QA', 'metodo_prescricao' => 'cluster', 'prescription' => [
        'blocks' => 2, 'clusters' => [['reps' => 3], ['reps' => 2]], 'load' => ['value' => 20, 'unit' => 'kg'],
        'intra_cluster_rest_s' => 10, 'between_blocks_rest_s' => 90]],
    ['nome' => 'Drop QA', 'metodo_prescricao' => 'drop_set', 'prescription' => ['rounds' => 2, 'round_rest_s' => 120, 'stages' => [
        ['load' => ['value' => 40, 'unit' => 'kg'], 'reps' => ['mode' => 'fixed', 'value' => 10]],
        ['load' => ['value' => 30, 'unit' => 'kg'], 'reps' => ['mode' => 'amrap']],
    ]]],
]);

echo json_encode($fixture, JSON_THROW_ON_ERROR), PHP_EOL;

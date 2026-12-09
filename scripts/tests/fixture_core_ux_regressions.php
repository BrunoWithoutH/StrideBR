<?php

declare(strict_types=1);

if (PHP_SAPI !== 'cli' || getenv('STRIDEBR_DB_NAME') !== 'stridebr_five_test') {
    throw new RuntimeException('Use o banco descartável stridebr_five_test.');
}

require __DIR__ . '/bootstrap.php';
require_once dirname(__DIR__, 2) . '/src/function/workout_session_service.php';

$suffix = 'core-ux-' . bin2hex(random_bytes(4));
$user = alphaTestUser($pdo, $suffix);
$verified = $pdo->prepare('UPDATE usuarios SET verificado=TRUE,email_verificado_em=NOW(),termos_versao=:terms,privacidade_versao=:privacy WHERE idusuario=:id');
$verified->execute([':terms' => stridebr_terms_version(), ':privacy' => stridebr_privacy_version(), ':id' => $user]);
$now = new DateTimeImmutable('today 09:00');
$running = $pdo->query("SELECT mm.idmodelo, cm.idcampo FROM modelos_modalidade mm JOIN modalidades m ON m.idmodalidade=mm.idmodalidade JOIN campos_modelo cm ON cm.idmodelo=mm.idmodelo AND cm.slug='distancia' WHERE m.slug='corrida' AND mm.ativo ORDER BY mm.padrao DESC LIMIT 1")->fetch();
foreach ([['Corrida QA com distância', $now->modify('-42 days'), 3000], ['Corrida QA sem distância', $now->modify('-1 day'), null]] as [$title, $start, $distance]) {
    atividadeSalvarRegistro($pdo, $user, [
        'idmodelo' => $running['idmodelo'], 'titulo' => $title, 'visibilidade' => 'privado', 'status' => 'concluido',
        'data_inicio' => $start->format('Y-m-d H:i'), 'data_fim' => $start->modify('+20 minutes')->format('Y-m-d H:i'),
        'unidades' => $distance === null ? [] : [['values' => [$running['idcampo'] => (string) ($distance / 1000)]]],
    ]);
}

$schedule = cronogramaCriar($pdo, $user, 'Cronograma privado QA');
$workout = cronogramaSalvarTreino($pdo, $user, [
    'idcronograma' => $schedule, 'titulo' => 'Força QA', 'dia_semana' => 1,
    'hora_inicio' => '08:30', 'hora_fim' => '09:15',
    'vigencia_inicio' => $now->modify('-4 days')->format('Y-m-d'), 'vigencia_fim' => $now->modify('+45 days')->format('Y-m-d'),
]);
cronogramaSalvarExercicios($pdo, $workout, $user, [
    ['nome' => 'Agachamento Goblet', 'series' => '3', 'repeticoes' => '10', 'carga' => '12,5 kg', 'descanso' => '60 s'],
], []);
$model = cronogramaSalvarTreinoModelo($pdo, $user, ['titulo' => 'Modelo de força QA']);
$session = sessaoIniciarCronograma($pdo, $user, $workout);
$pdo->prepare("UPDATE sessoes_treino SET data_inicio=NOW() - INTERVAL '20 minutes' WHERE idsessao=:id AND idusuario=:user")
    ->execute([':id' => $session['idsessao'], ':user' => $user]);

echo json_encode(['email' => $suffix . '@alpha-test.invalid', 'schedule' => $schedule, 'model' => $model], JSON_THROW_ON_ERROR), PHP_EOL;

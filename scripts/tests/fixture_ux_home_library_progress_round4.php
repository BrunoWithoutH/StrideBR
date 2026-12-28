<?php

declare(strict_types=1);

if (PHP_SAPI !== 'cli' || getenv('STRIDEBR_DB_NAME') !== 'stridebr_round4_browser_test'
    || getenv('STRIDEBR_APP_ENV') !== 'development') {
    throw new RuntimeException('Use o banco descartável de QA da Rodada 4.');
}
require __DIR__ . '/bootstrap.php';
require_once dirname(__DIR__, 2) . '/src/function/api_v1.php';
require_once dirname(__DIR__, 2) . '/src/function/workout_session_service.php';
require_once dirname(__DIR__, 2) . '/src/function/competitions.php';
require_once dirname(__DIR__, 2) . '/src/function/pacer_service.php';
require_once dirname(__DIR__, 2) . '/src/function/strength_activity.php';

date_default_timezone_set('America/Sao_Paulo');
$pdo->exec("UPDATE feature_flags SET ativo=TRUE WHERE chave IN ('trainer.enabled', 'workout_sessions.enabled', 'monthly_calendar.enabled')");
$today = new DateTimeImmutable('today');
$tomorrow = $today->modify('+1 day');
$fixture = ['accounts' => [], 'today' => $today->format('Y-m-d'), 'tomorrow' => $tomorrow->format('Y-m-d')];
$users = [];
$password = bin2hex(random_bytes(16));
$passwordHash = stridebr_password_hash($password);
$verify = $pdo->prepare('UPDATE usuarios SET senhausuario=:password, verificado=TRUE, email_verificado_em=NOW(),
    termos_versao=:terms, privacidade_versao=:privacy WHERE idusuario=:id');
foreach (['athlete', 'empty', 'rest', 'active', 'completed', 'coach', 'assigned'] as $role) {
    $suffix = 'round4-' . $role . '-' . bin2hex(random_bytes(5));
    $username = 'r4_' . str_replace('-', '_', $suffix);
    $id = alphaTestUser($pdo, $suffix, ['username'=>$username]);
    $verify->execute([':password'=>$passwordHash, ':terms'=>stridebr_terms_version(), ':privacy'=>stridebr_privacy_version(), ':id'=>$id]);
    $users[$role] = $id;
    $fixture['accounts'][$role] = ['email'=>$suffix . '@alpha-test.invalid', 'password'=>$password, 'username'=>$username];
}

$log = static function (string $owner, string $sport, string $title, DateTimeImmutable $started, array $metrics, array $extra = []) use ($pdo): string {
    $query = $pdo->prepare('SELECT mm.idmodelo FROM modelos_modalidade mm JOIN modalidades m USING (idmodalidade)
        WHERE m.slug=:sport AND mm.ativo=TRUE ORDER BY mm.padrao DESC LIMIT 1');
    $query->execute([':sport'=>$sport]);
    $model = (string) $query->fetchColumn();
    $values = $units = [];
    foreach (atividadeBuscarCamposModelo($pdo, $model) as $field) {
        if ($field['slug'] !== 'distancia' || !isset($metrics['distance_m'])) continue;
        $value = $metrics['distance_m'] / ($field['unidade_simbolo'] === 'km' ? 1000 : 1);
        if ($field['escopo'] === 'registro') $values[$field['idcampo']] = $value;
        else $units[$field['idcampo']] = $value;
    }
    $id = atividadeSalvarRegistro($pdo, $owner, [
        'idmodelo'=>$model, 'titulo'=>$title, 'visibilidade'=>'privado', 'status'=>'concluido',
        'data_inicio'=>$started->format('Y-m-d H:i:s'),
        'data_fim'=>$started->modify('+' . ($metrics['duration_s'] ?? 0) . ' seconds')->format('Y-m-d H:i:s'),
        'record_values'=>$values, 'unidades'=>$units === [] ? [] : [['values'=>$units]], 'permitir_campos_vazios'=>true,
    ]);
    if ($extra !== []) atividadeForcaPersistirSeriesManuais($pdo, $owner, $id, $extra);
    return $id;
};
$athlete = $users['athlete'];
$fixture['runA'] = $log($athlete, 'corrida', 'Corrida no parque QA', $today->setTime(7, 0), ['duration_s'=>1560,'distance_m'=>5000]);
$fixture['runB'] = $log($athlete, 'corrida', 'Corrida na pista QA', $today->modify('-17 days')->setTime(7, 0), ['duration_s'=>1680,'distance_m'=>5000]);
foreach (['runA'=>31200, 'runB'=>33600] as $name => $step) {
    $samples = [];
    for ($i = 0; $i <= 50; $i++) {
        $samples[] = [
            'elapsed_ms'=>$i * $step, 'distance_m'=>$i * 100,
            'heart_rate_bpm'=>$name === 'runB' || ($i >= 17 && $i < 24) ? null : 134 + $i % 14,
            'altitude_m'=>65 + $i % 8,
        ];
    }
    activityStreamSaveBundle($pdo, $athlete, $fixture[$name], ['schema_version'=>1,'source'=>'stridebr_android','samples'=>$samples]);
}
$log($athlete, 'corrida', 'Corrida sem distância QA', $today->modify('-8 days')->setTime(7, 0), ['duration_s'=>1200]);
$log($athlete, 'corrida', 'Corrida de novembro QA', $today->modify('-36 days')->setTime(7, 0), ['duration_s'=>1800,'distance_m'=>6000]);
$log($athlete, 'ciclismo', 'Pedal local QA', $today->setTime(6, 0), ['duration_s'=>3600,'distance_m'=>24000]);
$log($athlete, 'caminhada', 'Caminhada no bairro QA', $today->modify('-5 days')->setTime(6, 0), ['duration_s'=>2100,'distance_m'=>3000]);
$log($athlete, 'natacao', 'Natação fora do período QA', $today->modify('-78 days')->setTime(6, 0), ['duration_s'=>1200,'distance_m'=>700]);
$fixture['exercise'] = cronogramaCriarExercicioCompleto($pdo, $athlete, 'Supino QA pessoal', null, [], [], null, null, ['Peitoral Lunar'], 'barra');
$pdo->prepare("INSERT INTO exercicios (idexercicio,idusuario,nome,slug,ativo,visibilidade,status_publicacao)
    VALUES (:id,:owner,'bench press','bench-press',TRUE,'privado','privado')")
    ->execute([':id'=>stridebr_generate_id(), ':owner'=>$athlete]);
$strength = [['nome'=>'Supino QA pessoal','idexercicio'=>$fixture['exercise'],'series'=>[
    ['repeticoes'=>8,'carga_kg'=>40],['repeticoes'=>8,'carga_kg'=>45],
]]];
$log($athlete, 'musculacao', 'Força realizada QA', $today->setTime(8, 0), ['duration_s'=>2100], $strength);
$log($athlete, 'musculacao', 'Força anterior QA', $today->modify('-10 days')->setTime(8, 0), ['duration_s'=>1800], $strength);
$fixture['private'] = $log($users['rest'], 'corrida', 'Resultado privado QA', $today->modify('-1 day')->setTime(8, 0), ['duration_s'=>1600,'distance_m'=>4000]);

$fixture['workout'] = cronogramaSalvarTreinoModelo($pdo, $athlete, ['titulo'=>'Força Reutilizável QA', 'codigo'=>'FOR-8', 'foco'=>'Peitoral e tríceps', 'idmodalidade'=>'m_musculacao']);
cronogramaSalvarExerciciosTreinoModelo($pdo, $athlete, $fixture['workout'], [['nome'=>'Supino QA pessoal','series'=>3,'repeticoes'=>'8','carga'=>'45 kg']]);
cronogramaSalvarTreinoModelo($pdo, $athlete, ['titulo'=>'Corrida Leve QA', 'codigo'=>'RUN-5', 'foco'=>'Base aeróbica', 'idmodalidade'=>'m_corrida']);
$scheduleWorkout = static function (string $owner, string $schedule, DateTimeImmutable $date, string $title, string $time = '08:00') use ($pdo): string {
    return cronogramaSalvarTreino($pdo, $owner, ['idcronograma'=>$schedule, 'titulo'=>$title, 'dia_semana'=>(int) $date->format('w'),
        'hora_inicio'=>$time, 'hora_fim'=>$date->setTime((int) substr($time, 0, 2), (int) substr($time, 3))->modify('+1 hour')->format('H:i'),
        'vigencia_inicio'=>$date->format('Y-m-d'), 'vigencia_fim'=>$date->format('Y-m-d'),
        'idmodalidade'=>'m_corrida']);
};
foreach (['athlete','rest','active','completed'] as $role) {
    $owner = $users[$role];
    $schedule = cronogramaCriar($pdo, $owner, 'Cronograma QA ' . $role);
    if ($role === 'athlete') {
        $fixture['schedule'] = $schedule;
        $scheduleWorkout($owner, $schedule, $today, 'Intervalado de hoje QA');
        $scheduleWorkout($owner, $schedule, $today, 'Rodagem extra QA', '18:30');
    }
    $scheduleWorkout($owner, $schedule, $tomorrow, 'Rodagem de amanhã QA');
    if (in_array($role, ['active','completed'], true)) {
        $workout = $scheduleWorkout($owner, $schedule, $today, 'Sessão QA ' . $role);
        $run = sessaoIniciarCronograma($pdo, $owner, $workout, ['data_ocorrencia_origem'=>$fixture['today'], 'data_ocorrencia_planejada'=>$fixture['today']]);
        if ($role === 'completed') sessaoFinalizar($pdo, $owner, $run['idsessao'], ['inicio_real'=>$fixture['today'] . 'T08:00', 'fim_real'=>$fixture['today'] . 'T08:30']);
    }
}
$pdo->prepare('UPDATE usuarios SET modo_treinador=TRUE WHERE idusuario=:id')->execute([':id'=>$users['coach']]);
$pdo->prepare('UPDATE usuarios SET descobrivel=TRUE WHERE idusuario=:id')->execute([':id'=>$users['assigned']]);
$invitation = treinadorCriarConvite($pdo, $users['coach'], $fixture['accounts']['assigned']['username'], 'treinador');
treinadorResponderVinculo($pdo, $users['assigned'], $invitation, 'aceitar');
treinadorCriarPrescricao($pdo, $users['coach'], $users['assigned'], ['titulo'=>'Treino recebido QA','data_treino'=>$fixture['today'],
    'hora_inicio'=>'18:00','status'=>'publicado','idmodalidade'=>'m_corrida'], [['nome'=>'Corrida','series'=>3,'repeticoes'=>'400 m']]);

dashboardCriarMeta($pdo, $athlete, ['nome'=>'Regularidade QA','metrica'=>'atividades','periodo'=>'mensal','valor_alvo'=>12]);
competitionCreate($pdo, $athlete, ['nome'=>'Prova de verão QA','status'=>'planejada','data_inicio'=>$today->modify('+14 days')->format('Y-m-d'),'idmodalidade_principal'=>'m_corrida']);
pacerPlanSave($pdo, $athlete, ['name'=>'Pacer QA','sport'=>'m_corrida','strategy'=>'even','target_time_s'=>1560,'target_distance_m'=>5000,'status'=>'active']);
benchmarkCreate($pdo, $athlete, ['tipo'=>'distance_time','idmodalidade'=>'m_corrida','valor_canonico'=>1560,'distancia_m'=>5000,'data_resultado'=>$fixture['today'],'origem'=>'manual','metodo'=>'medido']);
$trackSport = athleticsModalityRows($pdo, $athlete)['100m']['idmodalidade'];
seasonCreate($pdo, $athlete, ['idmodalidade'=>$trackSport,'nome'=>'Temporada QA','data_inicio'=>$today->modify('-21 days')->format('Y-m-d'),'status'=>'ativa']);
$trackMark = ['tipo'=>'athletics','idmodalidade'=>$trackSport,'origem'=>'manual','metodo'=>'medido','contexto'=>'competicao',
    'oficialidade'=>'informado_oficial','athletics_environment'=>'outdoor','wind_mps'=>1.0,'timing_method'=>'fat'];
benchmarkCreate($pdo, $athlete, $trackMark + ['valor_canonico'=>11.72,'data_resultado'=>$fixture['today']]);
benchmarkCreate($pdo, $athlete, $trackMark + ['valor_canonico'=>11.63,'data_resultado'=>$today->modify('-40 days')->format('Y-m-d')]);
echo json_encode($fixture, JSON_THROW_ON_ERROR), PHP_EOL;

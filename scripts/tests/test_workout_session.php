<?php
require_once dirname(__DIR__, 2) . '/src/function/workout_session_service.php';
require_once dirname(__DIR__, 2) . '/src/function/progress_service.php';
require_once dirname(__DIR__, 2) . '/src/function/atividade_presenter.php';

return function (PDO $pdo): void {
    $user = alphaTestUser($pdo, 'session_a');
    $other = alphaTestUser($pdo, 'session_b');
    $schedule = cronogramaCriar($pdo, $user, 'Sessão');
    $workout = cronogramaSalvarTreino($pdo, $user, [
        'idcronograma' => $schedule,
        'titulo' => 'Treino sessão',
        'dia_semana' => 1,
        'hora_inicio' => '08:00',
        'hora_fim' => '09:00',
    ]);

    $session = stridebr_generate_id();
    $insert = $pdo->prepare("INSERT INTO sessoes_treino (idsessao, idusuario, idcronograma_origem, idtreino_origem, titulo_snapshot) VALUES (:id, :usuario, :cronograma, :treino, 'Treino sessão')");
    $insert->execute([':id' => $session, ':usuario' => $user, ':cronograma' => $schedule, ':treino' => $workout]);
    AlphaTest::throws(fn() => $insert->execute([':id' => stridebr_generate_id(), ':usuario' => $user, ':cronograma' => $schedule, ':treino' => $workout]), 'Usuário conseguiu criar duas sessões ativas');

    $otherSession = stridebr_generate_id();
    $insert->execute([':id' => $otherSession, ':usuario' => $other, ':cronograma' => null, ':treino' => null]);
    AlphaTest::assert($otherSession !== '', 'Outro usuário não conseguiu ter sessão própria');

    $exercise = stridebr_generate_id();
    $pdo->prepare("INSERT INTO sessoes_treino_exercicios (idsessao_exercicio, idsessao, nome_snapshot, series_planejadas, ordem) VALUES (:id, :sessao, 'Agachamento', 2, 1)")
        ->execute([':id' => $exercise, ':sessao' => $session]);
    $setInsert = $pdo->prepare('INSERT INTO sessoes_treino_series (idserie, idsessao_exercicio, numero) VALUES (:id, :exercicio, :numero)');
    $setInsert->execute([':id' => stridebr_generate_id(), ':exercicio' => $exercise, ':numero' => 1]);
    $setInsert->execute([':id' => stridebr_generate_id(), ':exercicio' => $exercise, ':numero' => 2]);
    AlphaTest::throws(fn() => $setInsert->execute([':id' => stridebr_generate_id(), ':exercicio' => $exercise, ':numero' => 2]), 'Número de série duplicado foi aceito');

    $pdo->prepare("UPDATE sessoes_treino SET status = 'cancelado', data_fim = NOW() WHERE idsessao = :id AND idusuario = :usuario")
        ->execute([':id' => $session, ':usuario' => $user]);
    $replacement = stridebr_generate_id();
    $insert->execute([':id' => $replacement, ':usuario' => $user, ':cronograma' => $schedule, ':treino' => $workout]);
    AlphaTest::assert($replacement !== '', 'Cancelar sessão não liberou nova sessão ativa');

    $pdo->beginTransaction();
    try {
        $id = atividadeSalvarRegistro($pdo, $user, [
            'idmodelo' => alphaTestGeneralModel($pdo),
            'titulo' => 'Sessão concluída',
            'data_inicio' => '2026-08-25 08:00',
            'data_fim' => '2026-08-25 09:00',
            'status' => 'concluido',
            'visibilidade' => 'privado',
        ]);
        AlphaTest::assert($pdo->inTransaction(), 'Salvar atividade encerrou transação externa da sessão');
        $pdo->rollBack();
    } catch (Throwable $e) {
        if ($pdo->inTransaction()) $pdo->rollBack();
        throw $e;
    }
    $stmt = $pdo->prepare('SELECT 1 FROM registros_atividade WHERE idregistro = :id');
    $stmt->execute([':id' => $id]);
    AlphaTest::assert(!$stmt->fetchColumn(), 'Rollback da conclusão deixou atividade órfã');

    $runner = alphaTestUser($pdo, 'session_edited_occurrence');
    $schedule = cronogramaCriar($pdo, $runner, 'Corridas');
    $model = cronogramaSalvarTreinoModelo($pdo, $runner, ['titulo' => 'Corrida leve', 'idmodalidade' => 'm_corrida']);
    $day = new DateTimeImmutable('yesterday', progressTimezone());
    $date = $day->format('Y-m-d');
    $weekday = (int) $day->format('w');
    $workout = cronogramaAdicionarTreinoModeloAoCronograma($pdo, $runner, $model, $schedule, $weekday, '08:00', '08:15', false, $date, $date);
    $nextDate = $day->modify('+7 days')->format('Y-m-d');
    $otherWorkout = cronogramaAdicionarTreinoModeloAoCronograma($pdo, $runner, $model, $schedule, $weekday, '08:00', '08:15', false, $nextDate, $nextDate);
    cronogramaEditarTreinoEscopo($pdo, $runner, $workout, $date, 'this', [
        'titulo' => 'Corrida revisada', 'dia_semana' => $weekday,
        'hora_inicio' => '08:30', 'hora_fim' => '08:45', 'idmodalidade' => 'm_corrida',
    ]);
    $run = sessaoIniciarCronograma($pdo, $runner, $workout, [
        'data_ocorrencia_origem' => $date, 'data_ocorrencia_planejada' => $date, 'hora_ocorrencia_planejada' => '08:00',
    ]);
    AlphaTest::same('Corrida revisada', $run['titulo_snapshot'], 'Sessão deve usar o título efetivo da ocorrência');
    AlphaTest::same('08:30', substr((string) $run['hora_ocorrencia_planejada'], 0, 5), 'Sessão deve usar o horário efetivo da ocorrência');
    $times = ['inicio_real' => "{$date}T08:30", 'fim_real' => "{$date}T08:45"];
    $finished = sessaoFinalizar($pdo, $runner, $run['idsessao'], $times);
    AlphaTest::same('Corrida revisada', $finished['summary']['titulo'], 'Resumo deve usar o título salvo na sessão');
    AlphaTest::same(900, $finished['summary']['duracao_segundos'], 'Resumo deve manter os 15 minutos');
    $retried = sessaoFinalizar($pdo, $runner, $run['idsessao'], $times);
    AlphaTest::same($finished['activity_id'], $retried['activity_id'], 'Repetir a conclusão não deve duplicar a atividade');
    $activity = atividadeDetalheApi($pdo, $finished['activity_id'], $runner);
    AlphaTest::same('planned_workout_session', $activity['origin_kind'], 'A origem Web da atividade deve identificar a sessão planejada');
    AlphaTest::same('Corrida revisada', $activity['treino']['titulo'], 'O contexto deve preservar o título executado da ocorrência');
    AlphaTest::assert(!empty($activity['treino']['planned_date']), 'O detalhe deve mostrar a data planejada da ocorrência');
    AlphaTest::assert(!empty($activity['treino']['planning_url']), 'O proprietário deve poder abrir o cronograma a partir do detalhe');

    $range = progressResolveRange(['from' => $date, 'to' => $date]);
    $rows = progressLoadActivities($pdo, $runner, $range, progressResolveSport($pdo, $runner, 'corrida'));
    AlphaTest::same(['Corrida revisada'], array_column($rows['current'], 'titulo'), 'Histórico de corrida deve conter uma atividade com o nome revisado');
    $summary = progressActivitySummary($rows['current'], $range);
    AlphaTest::same(900, (int) $summary['total_duration_s'], 'Progresso deve somar os 15 minutos uma única vez');

    $agenda = cronogramaListarOcorrenciasConciliadas($pdo, $runner, $date, $nextDate, $schedule);
    AlphaTest::same($finished['activity_id'], $agenda[0]['idregistro'] ?? null, 'Agenda deve vincular a conclusão à ocorrência editada');
    AlphaTest::assert(empty($agenda[1]['concluido']), 'Outra ocorrência deve continuar pendente');
    AlphaTest::same('Corrida leve', cronogramaBuscarTreino($pdo, $otherWorkout, $runner)['titulo'], 'Outro treino deve manter o título original');
    AlphaTest::same('Corrida leve', cronogramaBuscarTreinoModelo($pdo, $runner, $model)['titulo'], 'Modelo deve manter o título original');
};

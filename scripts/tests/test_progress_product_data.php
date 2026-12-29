<?php

declare(strict_types=1);

$root = dirname(__DIR__, 2);
require_once $root . '/src/includes/app.php';
require_once $root . '/src/function/sport_hub.php';
require_once $root . '/src/function/progress_service.php';

$assertions = 0;
$assert = static function (bool $condition, string $message) use (&$assertions): void {
    $assertions++;
    if (!$condition) throw new RuntimeException($message);
};

$activities = [
    ['data_inicio' => '2026-08-03 07:00:00-03', 'modalidade_slug' => 'corrida', 'modalidade_nome' => 'Corrida', 'hub_bucket' => 'endurance', 'duration_s' => 1800, 'distancia_metros' => 5000, 'ganho_elevacao_m' => 90],
    ['data_inicio' => '2026-08-04 18:00:00-03', 'modalidade_slug' => 'musculacao', 'modalidade_nome' => 'Musculação', 'hub_bucket' => 'strength', 'duration_s' => 0, 'distancia_metros' => 0, 'ganho_elevacao_m' => 0],
    ['data_inicio' => '2026-08-04 20:00:00-03', 'modalidade_slug' => 'corrida', 'modalidade_nome' => 'Corrida', 'hub_bucket' => 'endurance', 'duration_s' => 0, 'distancia_metros' => 0, 'ganho_elevacao_m' => 0],
    ['data_inicio' => '2026-08-12 08:00:00-03', 'modalidade_slug' => 'ciclismo', 'modalidade_nome' => 'Ciclismo', 'hub_bucket' => 'endurance', 'duration_s' => 3600, 'distancia_metros' => 28000, 'ganho_elevacao_m' => 250],
];

$sports = sportHubAvailableSports($activities);
$assert(count($sports) === 3, 'filtro oferece apenas modalidades existentes');
$assert($sports[0]['slug'] === 'corrida' && $sports[0]['count'] === 2, 'modalidades são priorizadas por uso real');
$assert(count(sportHubFilterSport($activities, 'corrida')) === 2, 'filtro de corrida mantém somente corrida');
$assert(count(sportHubFilterSport($activities, 'all')) === 4, 'todos os esportes preserva conjunto completo');

$summary = sportHubSummaryMetrics($activities);
$assert($summary['activities'] === 4, 'atividade sem duração continua contando no KPI');
$assert($summary['active_days'] === 3, 'consistência usa dias com presença e não minutos');
$assert(abs($summary['distance_m'] - 33000) < .01, 'distância soma somente valores existentes');
$assert(abs($summary['duration_s'] - 5400) < .01, 'tempo soma apenas duração conhecida');

$start = new DateTimeImmutable('2026-08-03 00:00:00-03');
$end = new DateTimeImmutable('2026-08-24 00:00:00-03');
$coverageRows = [
    ['data_inicio' => '2026-08-03 07:00:00-03', 'modalidade_slug' => 'corrida', 'hub_bucket' => 'cardio', 'duration_s' => 3240, 'distancia_metros' => 10000],
    ['data_inicio' => '2026-08-04 07:00:00-03', 'modalidade_slug' => 'corrida', 'hub_bucket' => 'cardio', 'duration_s' => 1200, 'distancia_metros' => null],
    ['data_inicio' => '2026-08-05 07:00:00-03', 'modalidade_slug' => 'corrida', 'hub_bucket' => 'cardio', 'duration_s' => null, 'distancia_metros' => 2000],
    ['data_inicio' => '2026-08-24 00:00:00-03', 'modalidade_slug' => 'corrida', 'hub_bucket' => 'cardio', 'duration_s' => 900, 'distancia_metros' => 5000],
];
$cardio = sportHubCardioDashboard($coverageRows, ['current_start' => $start, 'current_end' => $end, 'has_previous' => false])['summary']['run']['current'];
$assert($cardio['activities'] === 3 && $cardio['distance_activities'] === 2 && $cardio['duration_activities'] === 2, 'cada total usa apenas atividades do período com aquela medida');
$assert($cardio['pace_activities'] === 1 && $cardio['avg_pace_km_s'] === 324.0, 'ritmo médio e cobertura usam somente registros com distância e duração');
$assert($cardio['duration_s'] === 4440.0 && $cardio['distance_m'] === 12000.0, 'mostrar cobertura não altera distância, duração ou limites do período');
$series = sportHubWeeklySeries($activities, $start, $end);
$assert(count($series) === 3, 'período de três semanas produz três buckets semanais');
$assert($series[0]['activities'] === 3, 'primeira semana agrega eventos discretos');
$assert($series[0]['distance_known'] === true, 'semana conhece distância se pelo menos uma atividade possui distância');
$assert($series[0]['duration_known'] === true, 'semana conhece duração se pelo menos uma atividade possui duração');
$assert($series[1]['activities'] === 1 && $series[1]['distance_known'] === true, 'segunda semana mantém magnitude de ciclismo');
$assert($series[2]['activities'] === 0 && $series[2]['distance_known'] === false, 'semana realmente vazia fica distinguível de medição presente');
$assert(sportHubSeriesMeasure($series[0], 'distance') === 5000.0, 'O gráfico mantém o total dos valores medidos');
$assert(sportHubSeriesMeasure($series[2], 'distance') === null, 'Distância sem medição fica ausente no gráfico');
$assert(sportHubSeriesMeasure($series[2], 'activities') === 0.0, 'Uma contagem conhecida mantém o zero');
$assert(sportHubVolumeCoverage($activities, 'distancia_metros') === ['count'=>2, 'total'=>4, 'value'=>33000.0], 'Cobertura explica uma soma parcial em vez de compará-la como total');

$onlyUnknownMetric = sportHubWeeklySeries([
    ['data_inicio' => '2026-08-03 12:00:00-03', 'modalidade_slug' => 'musculacao', 'duration_s' => 0, 'distancia_metros' => 0, 'ganho_elevacao_m' => 0],
], $start, $start->modify('+7 days'));
$assert(count($onlyUnknownMetric) === 1, 'uma semana usa representação discreta única');
$assert($onlyUnknownMetric[0]['activities'] === 1, 'sessão sem distância/duração continua presente');
$assert($onlyUnknownMetric[0]['distance_known'] === false && $onlyUnknownMetric[0]['duration_known'] === false, 'métrica ausente não é inventada como medição');

$days = sportHubConsistencyDays($activities, $start, $start->modify('+7 days'));
$aug4 = array_values(array_filter($days, static fn(array $day): bool => $day['date']->format('Y-m-d') === '2026-08-04'))[0] ?? null;
$assert(is_array($aug4) && $aug4['count'] === 2, 'duas atividades no mesmo dia ficam visíveis como quantidade');
$assert(isset($aug4['sports']['musculacao'], $aug4['sports']['corrida']), 'consistência não depende apenas de cor e preserva modalidade');

$breakdown = sportHubModalitiesBreakdown($activities);
$assert($breakdown[0]['slug'] === 'corrida' && $breakdown[0]['activities'] === 2, 'lista de modalidades favorece leitura direta em vez de donut');

foreach (['4w','12w','6m','1y'] as $period) {
    $window = sportHubResolvePeriod($period);
    $assert($window['view'] === $period, "período {$period} é aceito");
    $assert($window['current_start'] < $window['current_end'] && $window['previous_end'] == $window['current_start'], "período {$period} possui janela anterior equivalente contígua");
}

$civil = progressResolveRange(['from' => '2026-08-04', 'to' => '2026-08-31']);
$preset = sportHubResolvePeriod('4w', '', null, $civil['to']);
$assert($preset['current_start'] == $civil['start'] && $preset['current_end'] == $civil['end'], 'O período aberto pela Home tem os mesmos limites');
$assert($preset['previous_start'] == $civil['previous_start'], 'A janela anterior também tem 28 dias civis');
$assert($preset['current_start']->format('Y-m-d H:i:sP') === '2026-08-04 00:00:00-03:00', 'Meia-noite inicial no fuso de São Paulo');
$assert($preset['current_end']->format('Y-m-d H:i:sP') === '2026-09-01 00:00:00-03:00', 'Meia-noite final exclusiva no fuso de São Paulo');
$boundaryRows = array_map(static fn(string $date): array => ['data_inicio' => $date, 'duration_s' => 120, 'distancia_metros' => 500], [
    '2026-08-04T02:59:59Z', '2026-08-04T03:00:00Z', '2026-09-01T01:00:00Z', '2026-09-01T02:59:59Z', '2026-09-01T03:00:00Z',
]);
$current = sportHubActivitiesInWindow($boundaryRows, $preset['current_start'], $preset['current_end']);
$windowSummary = sportHubSummaryMetrics($current);
$assert($windowSummary['activities'] === 3 && $windowSummary['active_days'] === 2, 'Inclui início e exclui o fim, agrupando pelos dias locais');
$assert($windowSummary['distance_m'] === 1500.0 && $windowSummary['duration_s'] === 360.0, 'Os totais contam somente atividades do intervalo');
$assert(sportHubResolvePeriod('all', '', $civil['start'], $civil['to'])['view'] === 'all', 'A troca para histórico ignora a data da Home');
$dst = progressResolveRange(['from' => '2018-11-04', 'to' => '2018-11-05']);
$assert($dst['days'] === 2, 'O início do horário de verão preserva os dois dias civis');
$assert($dst['start']->format('Y-m-d H:i P') === '2018-11-04 01:00 -02:00', 'O primeiro dia começa na primeira hora local disponível');
$assert($dst['end']->format('Y-m-d H:i P') === '2018-11-06 00:00 -02:00', 'O limite seguinte volta à meia-noite');
$assert(stridebr_sport_name('corrida-de-rua', 'Corrida de rua', 'en') === 'Road running', 'Corrida de rua é traduzida pelo catálogo central');

echo "✓ progress product data: {$assertions} assertions\n";

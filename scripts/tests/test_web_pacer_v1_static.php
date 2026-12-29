<?php

declare(strict_types=1);

$root = dirname(__DIR__, 2);
$read = static fn(string $path): string => (string) file_get_contents($root . '/' . $path);
$count = 0;
$assert = static function (bool $ok, string $message) use (&$count): void {
    $count++;
    if (!$ok) {
        fwrite(STDERR, "Web Pacer v1 static failed: {$message}\n");
        exit(1);
    }
};

$page = $read('public/user/pacer.php');
$js = $read('public/assets/js/pacer-web.js');
$css = $read('public/assets/css/pacer-web.css');
$previewApi = $read('public/api/pacer-preview.php');
$service = $read('src/function/pacer_service.php');
$cronograma = $read('src/function/cronograma.php');
$schedulePage = $read('public/user/cronogramatreinos.php');
$scheduleJs = $read('public/assets/js/cronogramas.js');
$pt = require $root . '/src/i18n/pt-BR.php';
$en = require $root . '/src/i18n/en.php';
$header = $read('src/layout/header.php');
$navigation = $read('src/layout/navigation.php');

foreach (['pacer.web.help', 'pacer.web.hr_note', 'pacer.web.invalid_hr_order', 'pacer.web.chart_help', 'pacer.web.close_help'] as $key) {
    $assert(!empty($pt[$key]) && !empty($en[$key]) && $pt[$key] !== $en[$key], "Pacer precisa traduzir {$key} em PT-BR e EN.");
}
$assert(str_contains($page, 'pacerPlanList(') && str_contains($page, 'pacerPlanSave(') && str_contains($page, 'pacerPlanArchive('), 'Pacer Web deve operar no service canônico.');
$assert(str_contains($page, 'action" value="duplicate') && str_contains($page, 'pacer.web.plan_duplicated'), 'Pacer Web precisa permitir duplicar planos sem domínio paralelo.');
$assert(str_contains($page, 'pacer.web.even') && str_contains($page, 'value="negative_split"') && str_contains($page, 'pacer.web.custom') && str_contains($page, 'Positive split'), 'editor precisa explicar as estratégias suportadas pelo Core.');
$assert(str_contains($page, 'target_distance_km') && str_contains($page, 'target_time') && str_contains($page, 'tolerance_s_per_km'), 'editor precisa coletar distância, tempo e tolerância.');
$assert(str_contains($page, 'heart_rate_floor_bpm') && str_contains($page, 'heart_rate_ceiling_bpm') && str_contains($page, 'pacer.web.hr_note'), 'constraints de FC precisam ser opcionais e não médicas.');
$assert(str_contains($page, 'generated_options_changed') && str_contains($page, "'_preserve_segments'") && str_contains($page, "\$payload['segments'] = \$existing['segments']"), 'edições administrativas não podem regenerar silenciosamente segmentos gerados.');
$assert(str_contains($js, '/api/pacer-preview.php') && str_contains($previewApi, 'pacerBlueprint('), 'preview Web precisa usar a geração determinística canônica do Core.');
$assert(str_contains($js, 'pacer-preview-row') && str_contains($js, 'target_average_pace_s_per_km') && str_contains($js, 'calculated_target_time_s') === false, 'preview deve apresentar segmentos, pace médio e alvo sem algoritmo alternativo.');
$assert(str_contains($js, 'data-progressive-option') && str_contains($js, 'negative_split') && str_contains($js, 'positive_split'), 'progressão deve aparecer apenas em estratégias progressivas.');
$assert(str_contains($js, 'data-pacer-segment') && str_contains($js, 'data-add-pacer-segment') && str_contains($js, 'data-remove-pacer-segment'), 'Custom precisa ter editor por segmentos reutilizável.');
$httpResponse = $read('src/includes/http_response.php');
$assert(str_contains($previewApi, 'stridebr_verify_csrf()') && str_contains($previewApi, 'stridebr_require_login()') && str_contains($previewApi, 'stridebr_json_response(') && str_contains($httpResponse, 'Cache-Control: private, no-store'), 'preview deve ser privado, session-auth e protegido por CSRF.');
$assert(str_contains($service, "['even','negative_split','positive_split','custom']") && str_contains($service, 'pacerValidateSegments(') && str_contains($service, 'Segmentos precisam cobrir a distância sem gaps ou sobreposição.'), 'validação de estratégia e segmentos deve permanecer no service.');
$assert(str_contains($service, "activityStreamEncodeJsonObject(\$segment['instruction_metadata'])"), 'Pacer precisa serializar instruction_metadata vazio como objeto JSON compatível com o constraint.');
$assert(str_contains($page, 'catch (InvalidArgumentException $e)') && str_contains($page, 'stridebr_json_response(422,') && str_contains($page, 'stridebr_json_response(500,') && str_contains($page, '$pdo->rollBack()') && str_contains($page, 'error_log('), 'O Pacer precisa distinguir rejeição de validação e falhas de persistência, fazer rollback e registrar falhas internas.');

require_once $root . '/src/includes/i18n.php';
require_once $root . '/src/includes/pacer_web.php';
$assert(is_subclass_of(PacerValidationException::class, InvalidArgumentException::class), 'Validação tipada precisa manter o tipo de exceção aceito pela API.');
try {
    pacerValidateTarget(10000, 50);
    $assert(false, 'Ritmo inválido precisa ser rejeitado pelo domínio.');
} catch (PacerValidationException $e) {
    $assert($e->reason === 'average_pace' && $e->getMessage() === 'O pace alvo é estruturalmente inválido para o Pacer v1.', 'Validação precisa manter diagnóstico canônico e código estável.');
    $assert(stridebr_pacer_web_validation($e, 'even')['field'] === 'target_time', 'O erro de ritmo precisa apontar ao campo acionável.');
}
foreach (['editor_error', 'session_error', 'save_error', 'save_unconfirmed', 'duplicate_error', 'validation.segment_continuity'] as $key) {
    $key = 'pacer.web.' . $key;
    $assert(isset($pt[$key], $en[$key]) && $pt[$key] !== $en[$key], 'Erro Web precisa ter tradução nos dois catálogos.');
}
$assert(str_contains($service, "'persistence_s' => 15") && str_contains($service, "'hysteresis_s_per_km' => 3.0") && str_contains($service, "'cooldown_s' => 20"), 'regras offline de guidance precisam permanecer versionadas no Core.');
$assert(str_contains($cronograma, 'pacerPlanValidateForWorkout(') && str_contains($cronograma, 'idpacerplan = :pacer') && str_contains($cronograma, 'idpacerplan, idrota_salva, descricao'), 'cronograma Web precisa persistir vínculo Pacer validado pelo Core.');
$assert(str_contains($cronograma, 'não pode ser alterada isoladamente') && str_contains($cronograma, "\$payload['pacer_plan_id'] = \$requestedPacerPlanId"), 'edição recorrente precisa preservar a semântica this/future do vínculo Pacer.');
$assert(str_contains($schedulePage, 'name="pacer_plan_id"') && str_contains($schedulePage, 'data-editor-pacer') && str_contains($schedulePage, '/user/pacer.php'), 'editor de Workout precisa oferecer seleção de Pacer e acesso ao gerenciador.');
$assert(str_contains($schedulePage, "'pacer_plan_id' => (string) (\$item['idpacerplan'] ?? '')"), 'payload do editor precisa carregar o Pacer já vinculado.');
$assert(str_contains($scheduleJs, "set('pacer_plan_id'") && str_contains($scheduleJs, 'syncEditorPacer') && str_contains($scheduleJs, 'option.dataset.sport === sport'), 'editor JS precisa restaurar o plano e filtrar por modalidade compatível.');
$assert(str_contains($header, '/user/pacer.php') && str_contains($navigation, "'/user/pacer.php', '/user/rotas.php', '/user/zonas.php', '/user/ferramentastreino.php' => 'tools'"), 'Pacer deve estar acessível pela navegação de Ferramentas.');
$assert(str_contains($page, '$hasAnyPlans') && str_contains($page, 'is-first-use') && str_contains($page, 'pacer.web.page_intro'), 'Primeiro acesso ao Pacer precisa priorizar criação e preview, sem coluna vazia.');
$assert(str_contains($css, '@media(max-width:980px)') && str_contains($css, '@media(max-width:620px)'), 'Pacer Web precisa ter layout responsivo.');
$assert(str_contains($page, 'data-pacer-help-dialog') && str_contains($page, 'data-pacer-help-section="strategy"') && str_contains($js, 'helpDialog.showModal()') && !str_contains($page, 'class="pacer-guide"'), 'Editor precisa oferecer ajuda contextual sob demanda sem guia lateral permanente.');
$assert(str_contains($page, 'field-with-unit') && str_contains($css, '.pacer-page .pacer-editor .pacer-input-unit.field-with-unit input[type="number"]{') && !str_contains($page, '<b>km</b>'), 'Campos com unidade precisam usar um único contorno visual.');
$assert(str_contains($js, 'simulationDistance') && str_contains($js, 'maxDistance*.5') && !str_contains($js, 'data.target_distance_m*.62'), 'Simulador precisa preservar posição e usar 50% apenas no estado inicial.');
$assert(str_contains($js, 'pacer.web.invalid_hr_order') && str_contains($js, 'pacer.web.invalid_hr'), 'Validação de FC opcional precisa explicar range e ordem dos limites.');
$assert(!str_contains($page, 'IA') && !str_contains($js, 'OpenAI'), 'Pacer Web não deve depender de IA generativa.');

printf("✓ Web Pacer v1 static: %d assertions\n", $count);

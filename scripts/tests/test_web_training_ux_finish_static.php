<?php

declare(strict_types=1);

$root = dirname(__DIR__, 2);
$read = static fn(string $path): string => (string) file_get_contents($root . '/' . $path);
$count = 0;
$assert = static function (bool $ok, string $message) use (&$count): void {
    $count++;
    if (!$ok) {
        fwrite(STDERR, "Web Training UX + Pacer Help failed: {$message}\n");
        exit(1);
    }
};

$pacerPage = $read('public/user/pacer.php');
$pacerJs = $read('public/assets/js/pacer-web.js');
$pacerCss = $read('public/assets/css/pacer-web.css');
$footer = $read('src/layout/footer.php');
$prescription = $read('public/assets/js/workout-prescription.js');
$scheduleJs = $read('public/assets/js/cronogramas.js');
$builderJs = $read('public/assets/js/workout-builder.js');
$sessionJs = $read('public/assets/js/workout-session.js');
$style = $read('public/assets/css/style.css');
$exercisePage = $read('public/user/exercicioscronograma.php');
$exerciseCss = $read('public/assets/css/cronogramas.css');

$assert(!str_contains($pacerPage, 'class="pacer-guide"') && !str_contains($pacerCss, '.pacer-guide{') && !str_contains($pacerJs, 'setGuide('), 'guia permanente do Pacer deve ter sido removido.');
$assert(str_contains($pacerPage, 'data-pacer-help-open="overview"') && str_contains($pacerPage, 'data-pacer-help-dialog') && str_contains($pacerPage, 'pacer.web.help'), 'Pacer precisa expor ajuda discreta sob demanda.');
$assert(str_contains($pacerPage, 'data-pacer-help-section="strategy"') && str_contains($pacerPage, 'Negative split') && str_contains($pacerPage, 'Positive split') && str_contains($pacerPage, 'pacer.web.custom'), 'ajuda precisa explicar estratégias.');
$assert(str_contains($pacerPage, 'data-pacer-help-section="advanced"') && str_contains($pacerPage, 'pacer.web.tolerance') && str_contains($pacerPage, 'pacer.web.segment_distance') && str_contains($pacerPage, 'pacer.web.help_hr_label'), 'ajuda precisa explicar opções avançadas.');
$assert(str_contains($pacerJs, 'helpDialog.showModal()') && str_contains($pacerJs, "helpDialog?.addEventListener('close'") && str_contains($pacerJs, 'helpReturnFocus?.focus()'), 'dialog Pacer precisa abrir modalmente e restaurar foco.');
$assert(str_contains($pacerCss, '.pacer-help-dialog') && str_contains($pacerCss, '::backdrop') && !str_contains($pacerCss, 'grid-template-columns:minmax(0,1fr) 230px'), 'ajuda fechada não pode reservar terceira coluna.');
$assert(str_contains($pacerPage, 'aria-label="<?php echo stridebr_e(stridebr_t(\'pacer.web.close_help\')); ?>"') && str_contains($pacerPage, 'aria-haspopup="dialog"') && str_contains($pacerPage, 'aria-controls="pacer-help-dialog"'), 'controles de ajuda precisam de semântica acessível.');

$helperPos = strpos($footer, '/assets/js/workout-prescription.js');
$sessionPos = strpos($footer, '/assets/js/workout-session.js');
$assert($helperPos !== false && $sessionPos !== false && $helperPos < $sessionPos, 'resolver de prescrição precisa carregar antes da execução Web.');
foreach (['LOAD_REPS', 'REPS', 'DURATION', 'DISTANCE', 'LOAD_DURATION', 'DURATION_DISTANCE', 'EMPTY'] as $mode) {
    $assert(str_contains($prescription, "'{$mode}'"), "resolver precisa suportar {$mode}.");
}
$assert(str_contains($prescription, 'looksLikeDuration(reps)') && str_contains($prescription, 'reps = null'), 'resolver precisa corrigir dado legado de duração salvo como reps sem renderizar reps falsas.');
$assert(str_contains($scheduleJs, 'StrideBRWorkoutPrescription?.resolve?.(exercise)') && str_contains($scheduleJs, '...prescription.summaryParts'), 'preview de cronograma precisa reutilizar resolver central.');
$assert(str_contains($sessionJs, 'plannedPrescription(exercise)') && str_contains($sessionJs, 'const fields = workoutPrescription.loggingFields(prescription)'), 'execução Web precisa resolver campos dinamicamente.');
$assert(str_contains($sessionJs, 'prescription.labels?.[field]') && str_contains($sessionJs, 'data-session-field-count') && str_contains($sessionJs, '--session-field-count:${fields.length}'), 'headers e grid da execução precisam seguir campos realmente presentes.');
$assert(str_contains($sessionJs, "if (field === 'load')") && str_contains($sessionJs, "if (field === 'reps')") && str_contains($sessionJs, 'data-session-set-${field}'), 'Todos os campos de execução precisam ser editáveis, com metas planejadas separadas.');
$assert(!str_contains($sessionJs, '<span>Load</span><span>Reps</span>'), 'execução não pode manter header fixo Carga/Reps.');

$assert(str_contains($exercisePage, 'data-wb-empty') && str_contains($exercisePage, "stridebr_t('workout_builder.empty')") && str_contains($exercisePage, 'data-wb-add-exercise'), 'treino vazio precisa de empty state e ação de adicionar exercício no Builder.');
$assert(str_contains($builderJs, "q(root, '[data-wb-empty]')") && str_contains($builderJs, "qa(root, '[data-wb-add-exercise]')") && str_contains($builderJs, 'openPicker'), 'adicionar exercício pelo empty state precisa reutilizar o picker do Builder.');
$assert(str_contains($exerciseCss, '.workout-builder-empty'), 'empty state do Builder precisa de layout próprio.');

if (!preg_match('/\.session-exercise-number\s*\{([^}]*)\}/s', $style, $numberRule)) {
    $assert(false, 'regra do número do exercício não encontrada.');
} else {
    $rule = $numberRule[1];
    $assert(str_contains($rule, 'background: var(--ui-panel-strong') && str_contains($rule, 'color: var(--ui-text-strong)') && str_contains($rule, 'border: 1px solid var(--ui-border)'), 'indicador numérico precisa usar tokens semânticos com contraste light/dark.');
    $assert(!preg_match('/background\s*:\s*(#(?:fff|ffffff)|white)/i', $rule), 'indicador numérico não pode voltar a background branco hardcoded.');
}
$assert(str_contains($style, '.workout-finish-time-grid input') && str_contains($style, 'color: var(--ui-text-secondary)') && str_contains($style, 'border: 1px solid var(--ui-border)'), 'inputs de finalização precisam usar tokens no dark/light.');
$assert(str_contains($style, '.session-set-row input') && str_contains($style, 'color: var(--ui-text-strong)') && str_contains($style, 'border-color: var(--ui-accent)'), 'inputs de séries precisam evitar texto hardcoded incompatível com dark.');

printf("✓ Web Training UX + Pacer Help: %d assertions\n", $count);

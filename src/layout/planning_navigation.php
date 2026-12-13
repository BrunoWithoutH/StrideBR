<?php

declare(strict_types=1);

function stridebr_planning_navigation(
    string $active,
    string $schedulesUrl = '/user/cronogramatreinos.php',
    ?string $agendaUrl = '/user/agenda-mensal.php',
    ?string $trainerUrl = null,
    ?array $context = null,
    bool $showLibrary = true
): void {
    $destinations = [
        'schedules' => ['nav.schedules', $schedulesUrl],
        'agenda' => ['nav.agenda', $agendaUrl],
        'library' => ['nav.library', $showLibrary ? '/user/biblioteca.php?tab=treinos' : null],
        'trainer' => ['nav.trainer', $trainerUrl],
    ];
    ?>
    <nav class="planning-subnav monthly-planning-subnav layout-context" aria-label="<?php echo stridebr_e(stridebr_t('schedule.planning_navigation')); ?>">
        <?php foreach ($destinations as $key => [$label, $href]): ?>
            <?php if ($href === null) continue; ?>
            <a<?php echo $active === $key ? ' class="is-active" aria-current="page"' : ''; ?><?php echo $active === 'schedules' && $key === 'agenda' ? ' data-schedule-all-agenda' : ''; ?> href="<?php echo stridebr_e($href); ?>"><?php echo stridebr_e(stridebr_t($label)); ?></a>
        <?php endforeach; ?>
        <?php if ($context !== null): ?><a class="planning-subnav-context" href="<?php echo stridebr_e($context['href']); ?>"><?php echo stridebr_e(stridebr_t($context['label'])); ?></a><?php endif; ?>
    </nav>
    <?php
}

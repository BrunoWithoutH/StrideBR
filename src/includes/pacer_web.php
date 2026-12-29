<?php

declare(strict_types=1);

require_once __DIR__ . '/../function/pacer_service.php';

function stridebr_pacer_web_validation(InvalidArgumentException $error, string $strategy): array
{
    $reason = $error instanceof PacerValidationException ? $error->reason : 'configuration';
    $index = $error instanceof PacerValidationException ? $error->segmentIndex : null;

    $field = match ($reason) {
        'name', 'sport', 'strategy' => $reason,
        'goal' => 'goal_mode',
        'clock' => 'clock_mode',
        'distance' => 'target_distance_km',
        'time', 'average_pace' => 'target_time',
        'progression' => 'progression_percent',
        'tolerance' => 'tolerance_s_per_km',
        'segments_count', 'segment_shape' => 'segments',
        'segments_coverage' => 'segments_end',
        default => null,
    };
    $segmentField = match ($reason) {
        'segment_continuity' => 'start_km',
        'segment_distance' => 'end_km',
        'segment_pace' => 'pace',
        'segment_tolerance' => 'tolerance',
        'hr_floor' => 'hr_floor',
        'hr_ceiling', 'hr_order' => 'hr_ceiling',
        default => null,
    };
    if ($index !== null && $strategy === 'custom' && $segmentField !== null) {
        $field = "segments[{$index}][{$segmentField}]";
    } elseif (str_starts_with($reason, 'hr_')) {
        $field = $reason === 'hr_floor' ? 'heart_rate_floor_bpm' : 'heart_rate_ceiling_bpm';
    } elseif ($reason === 'segment_pace') {
        $field = 'target_time';
    }
    $key = match ($reason) {
        'not_found' => 'pacer.web.not_found',
        'hr_floor', 'hr_ceiling' => 'pacer.web.invalid_hr',
        default => 'pacer.web.validation.' . $reason,
    };
    if ($strategy === 'custom' && $index !== null) {
        return ['error' => stridebr_t('pacer.web.segment_error', ['segment' => (string) ($index + 1), 'error' => stridebr_t($key)]), 'field' => $field];
    }
    return ['error' => stridebr_t($key), 'field' => $field];
}

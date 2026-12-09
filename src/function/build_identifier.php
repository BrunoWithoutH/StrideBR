<?php

declare(strict_types=1);

function stridebr_build_identifier(): ?string
{
    $file = dirname(__DIR__, 2) . '/.stridebr-revision';
    if (!is_file($file)) return null;

    $revision = trim((string) file_get_contents($file));
    return preg_match('/\A(?:[0-9a-f]{40}|[0-9a-f]{64})\z/', $revision) === 1 ? $revision : null;
}

<?php

declare(strict_types=1);

$gitDir = $argv[1];
$read = static fn(string $file): string => is_file($file) ? trim((string) file_get_contents($file)) : '';
$revision = $read($gitDir . '/HEAD');
if (str_starts_with($revision, 'ref: ')) {
    $ref = substr($revision, 5);
    $revision = '';
    if (str_starts_with($ref, 'refs/heads/') && !str_contains($ref, '..') && !preg_match('/[\x00-\x20\x7f\\\\]/', $ref)) {
        $revision = $read($gitDir . '/' . $ref);
        if ($revision === '') {
            foreach (explode("\n", $read($gitDir . '/packed-refs')) as $line) {
                [$hash, $name] = array_pad(explode(' ', $line, 2), 2, '');
                if (rtrim($name, "\r") === $ref) {
                    $revision = $hash;
                    break;
                }
            }
        }
    }
}

if (preg_match('/\A(?:[0-9a-f]{40}|[0-9a-f]{64})\z/', $revision) === 1) {
    echo $revision, PHP_EOL;
}

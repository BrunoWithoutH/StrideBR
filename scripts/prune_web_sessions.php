<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') exit(1);
$options = getopt('', ['apply', 'dry-run', 'retention-days:', 'limit:']);
if (isset($options['apply'], $options['dry-run'])) { fwrite(STDERR, "Choose --apply or --dry-run\n"); exit(2); }
require_once __DIR__ . '/../src/includes/app.php';
require_once __DIR__ . '/../src/config/pg_config.php';
try {
    $result = stridebr_persistent_prune($pdo, (int)($options['retention-days'] ?? 90), (int)($options['limit'] ?? 1000), isset($options['apply']));
    echo json_encode($result, JSON_PRETTY_PRINT | JSON_THROW_ON_ERROR), PHP_EOL;
} catch (Throwable $e) {
    fwrite(STDERR, "Session retention failed; no batch committed.\n");
    exit(1);
}

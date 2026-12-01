<?php
declare(strict_types=1);
require_once __DIR__ . '/../../src/includes/runtime_security.php';
foreach (['8.4.24', '8.4.26', '8.5.11', '8.3.36', '9.0.0'] as $version) {
    if (stridebr_runtime_security_errors($version, false) === []) throw new RuntimeException('Unsafe/unreviewed PHP accepted: ' . $version);
}
foreach (['8.4.27', '8.4.28', '8.5.12', '8.5.13'] as $version) {
    if (stridebr_runtime_security_errors($version, false) !== []) throw new RuntimeException('Patched PHP rejected');
    if (stridebr_runtime_security_errors($version, true) === []) throw new RuntimeException('Upload progress accepted');
}
$ini = parse_ini_file(__DIR__ . '/../../docker/php.ini');
foreach (['session.upload_progress.enabled', 'session.use_trans_sid', 'display_errors', 'expose_php'] as $key) {
    if (!array_key_exists($key, $ini) || (bool) $ini[$key]) throw new RuntimeException('Unsafe ini: ' . $key);
}
echo "PASS: security runtime floors and ini contracts (17 checks)\n";

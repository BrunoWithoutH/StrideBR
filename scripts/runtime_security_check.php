<?php
declare(strict_types=1);
require_once __DIR__ . '/../src/includes/runtime_security.php';
$errors = stridebr_runtime_security_errors(PHP_VERSION, (bool) ini_get('session.upload_progress.enabled'));
foreach ($errors as $error) fwrite(STDERR, 'FAIL: ' . $error . PHP_EOL);
if ($errors !== []) exit(1);
echo 'PASS: PHP ', PHP_VERSION, '; session upload progress Off', PHP_EOL;

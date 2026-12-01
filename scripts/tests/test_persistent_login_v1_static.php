<?php
declare(strict_types=1);
require_once __DIR__ . '/../../src/includes/app.php';
$assert = static function (bool $value, string $message): void { if (!$value) throw new RuntimeException($message); };
$assert(stridebr_persistent_parse(str_repeat('a',48).'.'.str_repeat('b',64)) !== null, 'Well-formed device token');
foreach (['', '../cookie', str_repeat('a',200), str_repeat('a',48).'.'.str_repeat('b',63), str_repeat('a',48).'.'.str_repeat('z',64)] as $raw) {
    $assert(stridebr_persistent_parse($raw) === null, 'Invalid token accepted');
}
$_SERVER['HTTPS'] = 'on';
$assert(str_starts_with(stridebr_persistent_cookie_name(), '__Host-'), 'HTTPS host-only cookie');
unset($_SERVER['HTTPS']);
putenv('STRIDEBR_WEB_LOGIN_IDLE_DAYS=30');
$assert(stridebr_persistent_policy()['idle'] === 30*86400, 'Server configurable inactivity');
putenv('STRIDEBR_WEB_LOGIN_IDLE_DAYS');
echo "PASS: Persistent Login V1 static, 8 policy/format assertions\n";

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
$savedServer=$_SERVER;
foreach ([['/api/web-session.php',true],['/api/v1/me',true],['/function/treino_sessao.php',true],['/function/integration-action.php',false],['/function/salvarcronograma.php',false],['/user/account.php',false]] as [$uri,$expected]) {
    $_SERVER['REQUEST_URI']=$uri;unset($_SERVER['HTTP_ACCEPT'],$_SERVER['HTTP_X_REQUESTED_WITH']);
    $assert(stridebr_request_expects_json()===$expected,'Consumer routing contract');
}
$_SERVER['HTTP_X_REQUESTED_WITH']='XMLHttpRequest';
$assert(stridebr_request_expects_json(),'Explicit AJAX consumer');
unset($_SERVER['HTTP_X_REQUESTED_WITH']);
$_SERVER['CONTENT_TYPE']='application/json';
$assert(stridebr_request_expects_json(),'JSON request body consumer');
$_SERVER=$savedServer;
putenv('STRIDEBR_WEB_LOGIN_TOUCH_SECONDS=1');
$assert(stridebr_persistent_policy()['touch']===30,'Conservative minimum touch interval');
putenv('STRIDEBR_WEB_LOGIN_TOUCH_SECONDS');
echo "PASS: Persistent Login V1 static, 17 policy/format/transport assertions\n";

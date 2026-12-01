<?php
declare(strict_types=1);
require_once dirname(__DIR__, 2) . '/src/includes/app.php';
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: private, no-store');
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'GET') { http_response_code(405); exit; }
if (!stridebr_is_logged_in()) {
    http_response_code(401);
    echo json_encode(['ok'=>false,'code'=>'auth_required']);
    exit;
}
require_once dirname(__DIR__, 2) . '/src/config/pg_config.php';
echo json_encode(['ok'=>true,'user_id'=>stridebr_user_id(),'csrf_token'=>stridebr_csrf_token()]);

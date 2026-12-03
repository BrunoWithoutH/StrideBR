<?php
declare(strict_types=1);
require_once dirname(__DIR__, 2) . '/src/includes/app.php';
header('Content-Type: application/json; charset=utf-8');
header('Cache-Control: private, no-store');
if (($_SERVER['REQUEST_METHOD'] ?? '') !== 'GET') {
    header('Allow: GET');
    stridebr_json_response(405, ['ok'=>false,'code'=>'method_not_allowed','error'=>'Método inválido.']);
}
if (!stridebr_is_logged_in()) {
    stridebr_session_response();
}
require_once dirname(__DIR__, 2) . '/src/config/pg_config.php';
stridebr_json_response(200, ['ok'=>true,'user_id'=>stridebr_user_id(),'csrf_token'=>stridebr_csrf_token()]);

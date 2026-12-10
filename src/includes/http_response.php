<?php
declare(strict_types=1);

function stridebr_request_expects_json(): bool
{
    $path = (string) (parse_url((string) ($_SERVER['REQUEST_URI'] ?? '/'), PHP_URL_PATH) ?: '/');
    return (defined('STRIDEBR_API_JSON') && STRIDEBR_API_JSON)
        || str_starts_with($path, '/api/')
        || $path === '/function/treino_sessao.php'
        || str_contains(strtolower((string) ($_SERVER['HTTP_ACCEPT'] ?? '')), 'application/json')
        || str_contains(strtolower((string) ($_SERVER['CONTENT_TYPE'] ?? '')), 'application/json')
        || strtolower((string) ($_SERVER['HTTP_X_REQUESTED_WITH'] ?? '')) === 'xmlhttprequest';
}

function stridebr_json_response(int $status, array $payload): never
{
    while (ob_get_level() > 0) ob_end_clean();
    http_response_code($status);
    header('Content-Type: application/json; charset=utf-8');
    header('Cache-Control: private, no-store');
    header('X-Content-Type-Options: nosniff');
    echo json_encode($payload, JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_THROW_ON_ERROR);
    exit;
}

function stridebr_session_response(string $code = 'auth_required', string $loginUrl = '/login.php', bool $sessionInvalid = false): never
{
    $legal = $code === 'legal_required';
    $status = $legal ? 403 : 401;
    $message = $legal ? 'Aceite os termos para continuar.' : 'Sua sessão expirou. Entre novamente.';
    if (stridebr_request_expects_json()) {
        if (defined('STRIDEBR_API_JSON') && STRIDEBR_API_JSON && function_exists('stridebr_api_error')) {
            stridebr_api_error($status, $code, $message);
        }
        stridebr_json_response($status, ['ok'=>false, 'code'=>$code, 'error'=>$message]);
    }
    $target = '/accept-legal.php';
    if (!$legal) {
        $return = ($_SERVER['REQUEST_METHOD'] ?? 'GET') === 'GET'
            ? stridebr_safe_redirect((string) ($_SERVER['REQUEST_URI'] ?? '/'), '/home.php')
            : stridebr_safe_redirect(is_string($_POST['return'] ?? null) ? $_POST['return'] : null, '/home.php');
        if (session_status() === PHP_SESSION_ACTIVE) $_SESSION['previous_page'] = $return;
        $target = stridebr_safe_redirect($loginUrl, '/login.php');
        $query = $sessionInvalid ? ['session' => 'invalid', 'redirect' => $return] : ['redirect' => $return];
        $target .= (str_contains($target, '?') ? '&' : '?') . http_build_query($query, '', '&', PHP_QUERY_RFC3986);
    }
    header('Cache-Control: private, no-store');
    header('Location: ' . $target, true, 302);
    exit;
}

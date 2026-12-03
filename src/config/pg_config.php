<?php

declare(strict_types=1);

require_once dirname(__DIR__) . '/includes/environment.php';
require_once dirname(__DIR__) . '/includes/http_response.php';
if (!stridebr_is_development()) {
    foreach (['HOST', 'NAME', 'USER', 'PASSWORD'] as $key) {
        if (trim((string) getenv('STRIDEBR_DB_' . $key)) === '') throw new RuntimeException('Missing required database configuration');
    }
}

$dbhost = getenv('STRIDEBR_DB_HOST') ?: 'localhost';
$dbport = getenv('STRIDEBR_DB_PORT') ?: '5432';
$dbname = getenv('STRIDEBR_DB_NAME') ?: 'stridebr';
$dbuser = getenv('STRIDEBR_DB_USER') ?: 'stridebr';
$dbpassword = getenv('STRIDEBR_DB_PASSWORD') ?: '';
$dbSslMode = getenv('STRIDEBR_DB_SSLMODE') ?: 'prefer';
if (!in_array($dbSslMode, ['disable','allow','prefer','require','verify-ca','verify-full'], true)) throw new RuntimeException('Invalid database SSL mode');
foreach ([$dbhost, $dbport, $dbname] as $value) {
    if (preg_match('/[;\s]/', $value)) throw new RuntimeException('Invalid database configuration');
}
$dbConnectTimeout = max(2, min(20, (int) (getenv('STRIDEBR_DB_CONNECT_TIMEOUT') ?: 6)));
$dbStatementTimeout = max(3000, min(60000, (int) (getenv('STRIDEBR_DB_STATEMENT_TIMEOUT_MS') ?: 15000)));
$dbLockTimeout = max(1000, min(30000, (int) (getenv('STRIDEBR_DB_LOCK_TIMEOUT_MS') ?: 5000)));

try {
    if (!isset($GLOBALS['stridebr_pdo'])) {
        $dbConnectStartedAt = microtime(true);
        $dsn = "pgsql:host={$dbhost};port={$dbport};dbname={$dbname};sslmode={$dbSslMode};connect_timeout={$dbConnectTimeout}";

        $pdo = new PDO($dsn, $dbuser, $dbpassword, [
            PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
            PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC,
            PDO::ATTR_EMULATE_PREPARES => false,
        ]);

        $pdo->exec("SET TIME ZONE 'America/Sao_Paulo'; SET search_path TO stridebr, public; SET statement_timeout TO '{$dbStatementTimeout}ms'; SET lock_timeout TO '{$dbLockTimeout}ms'");
        $GLOBALS['stridebr_pdo'] = $pdo;
        $GLOBALS['stridebr_pdo_initializations'] = ($GLOBALS['stridebr_pdo_initializations'] ?? 0) + 1;
        if (function_exists('stridebr_timing_measure')) stridebr_timing_measure('db_connect', $dbConnectStartedAt, 'Conexão PostgreSQL');

    }
    $pdo = $GLOBALS['stridebr_pdo'];

    require_once dirname(__DIR__) . '/includes/session_guard.php';
    stridebr_validate_web_session($pdo);

} catch (PDOException $e) {
    error_log('StrideBR database connection failed: ' . $e->getMessage());
    if (defined('STRIDEBR_API_JSON') && STRIDEBR_API_JSON) throw $e;
    if (stridebr_request_expects_json()) stridebr_json_response(500, ['ok'=>false,'code'=>'server_error','error'=>'Serviço temporariamente indisponível.']);
    http_response_code(500);
    if (function_exists('stridebr_is_production') && stridebr_is_production()) {
        $errorPage = dirname(__DIR__, 2) . '/public/errors/500.php';
        if (is_file($errorPage)) {
            require $errorPage;
            exit;
        }
    }
    exit('Não foi possível conectar ao banco de dados.');
}

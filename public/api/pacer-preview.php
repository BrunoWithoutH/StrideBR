<?php

declare(strict_types=1);

require_once dirname(__DIR__, 2) . '/src/includes/errors.php';
require_once dirname(__DIR__, 2) . '/src/includes/app.php';
$idUsuario = stridebr_require_login();
require_once dirname(__DIR__, 2) . '/src/config/pg_config.php';
require_once dirname(__DIR__, 2) . '/src/includes/pacer_web.php';

try {
    if (($_SERVER['REQUEST_METHOD'] ?? 'GET') !== 'POST') {
        header('Allow: POST');
        stridebr_json_response(405, ['ok' => false, 'error' => stridebr_t('pacer.web.preview_method')]);
    }
    stridebr_verify_csrf();
    $payload = json_decode((string) ($_POST['payload'] ?? ''), true, 64, JSON_THROW_ON_ERROR);
    if (!is_array($payload)) throw new JsonException();
    $data = pacerBlueprint($pdo, $idUsuario, $payload);
    stridebr_json_response(200, ['ok' => true, 'data' => $data]);
} catch (InvalidArgumentException $e) {
    $error = stridebr_pacer_web_validation($e, is_string($payload['strategy'] ?? null) ? $payload['strategy'] : '');
    stridebr_json_response(422, ['ok' => false, 'error' => $error['error']]);
} catch (JsonException $e) {
    stridebr_json_response(422, ['ok' => false, 'error' => stridebr_t('pacer.web.preview_invalid')]);
} catch (Throwable $e) {
    error_log('StrideBR Pacer Web preview failed: ' . get_class($e) . ' [' . $e->getCode() . ']');
    stridebr_json_response(500, ['ok' => false, 'error' => stridebr_t('pacer.web.preview_error')]);
}

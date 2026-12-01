<?php
declare(strict_types=1);

function stridebr_persistent_policy(): array
{
    return [
        'idle' => max(1, min(365, (int) (getenv('STRIDEBR_WEB_LOGIN_IDLE_DAYS') ?: 90))) * 86400,
        'absolute' => max(1, min(730, (int) (getenv('STRIDEBR_WEB_LOGIN_ABSOLUTE_DAYS') ?: 365))) * 86400,
        'rotation' => max(300, min(604800, (int) (getenv('STRIDEBR_WEB_LOGIN_ROTATION_SECONDS') ?: 86400))),
        'grace' => 60,
    ];
}

function stridebr_persistent_cookie_name(): string
{
    return stridebr_secure_cookie() ? '__Host-stridebr_device' : 'stridebr_device_dev';
}

function stridebr_persistent_cookie(?string $value, int $expires = 0): void
{
    if (!stridebr_secure_cookie() && !stridebr_is_development()) return;
    if (!headers_sent()) setcookie(stridebr_persistent_cookie_name(), $value ?? '', [
        'expires' => $value === null ? time() - 3600 : $expires,
        'path' => '/', 'secure' => stridebr_secure_cookie(), 'httponly' => true, 'samesite' => 'Lax',
    ]);
}

function stridebr_persistent_parse(string $raw): ?array
{
    return preg_match('/^([a-f0-9]{48})\.([a-f0-9]{64})$/D', $raw, $m) ? [$m[1], $m[2]] : null;
}

function stridebr_persistent_issue(PDO $pdo, array $user): string
{
    if (($user['statususuario'] ?? '') !== 'Ativo') throw new RuntimeException('Inactive account');
    $policy = stridebr_persistent_policy();
    $selector = bin2hex(random_bytes(24));
    $secret = bin2hex(random_bytes(32));
    $now = time();
    $absolute = $now + $policy['absolute'];
    $idle = min($absolute, $now + $policy['idle']);
    $stmt = $pdo->prepare('INSERT INTO web_dispositivos_persistentes (selector,idusuario,segredo_hash,sessao_versao,sessao_hash,inativo_expira_em,absoluto_expira_em,user_agent) VALUES (?,?,?,?,?,?,?,?)');
    $stmt->execute([$selector, $user['idusuario'], hash('sha256', $secret), (int)($user['sessao_versao'] ?? 1), stridebr_session_hash(), date('c', $idle), date('c', $absolute), mb_substr((string)($_SERVER['HTTP_USER_AGENT'] ?? ''), 0, 500)]);
    $pdo->prepare('UPDATE sessoes_usuario SET dispositivo_persistente=? WHERE sessao_hash=? AND idusuario=?')->execute([$selector, stridebr_session_hash(), $user['idusuario']]);
    $_SESSION['PersistentDevice'] = $selector;
    stridebr_persistent_cookie($selector . '.' . $secret, $absolute);
    return $selector . '.' . $secret;
}

/** Row lock and bounded previous-token grace serialize rotation across independent PHP sessions. */
function stridebr_persistent_consume(PDO $pdo, string $raw, ?int $now = null): ?array
{
    $parts = stridebr_persistent_parse($raw);
    if ($parts === null) return null;
    [$selector, $secret] = $parts;
    $now ??= time();
    $policy = stridebr_persistent_policy();
    $pdo->beginTransaction();
    try {
        $q = $pdo->prepare('SELECT * FROM web_dispositivos_persistentes WHERE selector=? FOR UPDATE');
        $q->execute([$selector]);
        $device = $q->fetch();
        $result = null;
        if ($device) {
            $q = $pdo->prepare('SELECT * FROM usuarios WHERE idusuario=?');
            $q->execute([$device['idusuario']]);
            $user = $q->fetch();
            $hash = hash('sha256', $secret);
            $current = hash_equals($device['segredo_hash'], $hash);
            $previous = $device['anterior_hash'] !== null && hash_equals($device['anterior_hash'], $hash);
            $valid = $user && $user['statususuario'] === 'Ativo' && (int)$user['sessao_versao'] === (int)$device['sessao_versao']
                && $device['revogado_em'] === null && strtotime($device['inativo_expira_em']) > $now && strtotime($device['absoluto_expira_em']) > $now;
            if ($previous && strtotime((string)$device['anterior_ate']) <= $now) {
                $pdo->prepare('UPDATE web_dispositivos_persistentes SET revogado_em=NOW() WHERE selector=?')->execute([$selector]);
            } elseif ($valid && ($current || ($previous && strtotime((string)$device['anterior_ate']) > $now))) {
                $idle = min(strtotime($device['absoluto_expira_em']), $now + $policy['idle']);
                $cookie = null;
                if ($current && strtotime($device['rotacionado_em']) <= $now - $policy['rotation']) {
                    $next = bin2hex(random_bytes(32));
                    $pdo->prepare('UPDATE web_dispositivos_persistentes SET anterior_hash=segredo_hash, anterior_ate=?, segredo_hash=?, rotacionado_em=? WHERE selector=?')->execute([date('c', $now + $policy['grace']), hash('sha256', $next), date('c', $now), $selector]);
                    $cookie = $selector . '.' . $next;
                }
                $pdo->prepare('UPDATE web_dispositivos_persistentes SET ultimo_uso_em=?, inativo_expira_em=? WHERE selector=?')->execute([date('c', $now), date('c', $idle), $selector]);
                $result = ['user'=>$user, 'selector'=>$selector, 'cookie'=>$cookie, 'expires'=>strtotime($device['absoluto_expira_em'])];
            }
        }
        $pdo->commit();
        return $result;
    } catch (Throwable $e) {
        if ($pdo->inTransaction()) $pdo->rollBack();
        throw $e;
    }
}

function stridebr_persistent_restore(PDO $pdo): bool
{
    $raw = (string)($_COOKIE[stridebr_persistent_cookie_name()] ?? '');
    $result = stridebr_persistent_consume($pdo, $raw);
    if (!$result) { stridebr_persistent_cookie(null); return false; }
    require_once __DIR__ . '/auth.php';
    unset($_SESSION['csrf_token']);
    stridebr_auth_start_session($pdo, $result['user'], stridebr_client_ip());
    $pdo->prepare('UPDATE sessoes_usuario SET dispositivo_persistente=? WHERE sessao_hash=? AND idusuario=?')->execute([$result['selector'], stridebr_session_hash(), $result['user']['idusuario']]);
    $_SESSION['PersistentDevice'] = $result['selector'];
    $_SESSION['AuthRestoredAt'] = time();
    $_SESSION['AuthAuthenticatedAt'] = 0;
    $_SESSION['SessionGuardCheckedAt'] = 0;
    stridebr_csrf_token();
    $pdo->prepare('UPDATE web_dispositivos_persistentes SET sessao_hash=? WHERE selector=? AND revogado_em IS NULL')->execute([stridebr_session_hash(), $result['selector']]);
    if ($result['cookie'] !== null) stridebr_persistent_cookie($result['cookie'], $result['expires']);
    return true;
}

function stridebr_persistent_valid_session(PDO $pdo): bool
{
    $selector = (string)($_SESSION['PersistentDevice'] ?? '');
    if ($selector === '') return true;
    $q = $pdo->prepare('SELECT 1 FROM web_dispositivos_persistentes d JOIN usuarios u ON u.idusuario=d.idusuario WHERE d.selector=? AND d.idusuario=? AND d.revogado_em IS NULL AND d.sessao_versao=u.sessao_versao AND u.statususuario=\'Ativo\' AND d.inativo_expira_em>NOW() AND d.absoluto_expira_em>NOW()');
    $principal = (string)($_SESSION['OwnerImpersonation']['IdUsuario'] ?? stridebr_user_id());
    $q->execute([$selector, $principal]);
    if (!$q->fetchColumn()) return false;
    $raw = (string)($_COOKIE[stridebr_persistent_cookie_name()] ?? '');
    $parts = stridebr_persistent_parse($raw);
    if (!$parts || !hash_equals($selector, $parts[0])) return false;
    if ($parts) {
        $result = stridebr_persistent_consume($pdo, $raw);
        if (!$result) return false;
        if ($result['cookie'] !== null) stridebr_persistent_cookie($result['cookie'], $result['expires']);
    }
    return true;
}

function stridebr_persistent_revoke(PDO $pdo, string $userId, ?string $sessionHash = null, bool $others = false): void
{
    if (!stridebr_db_table_exists($pdo, 'web_dispositivos_persistentes')) return;
    $sql = 'UPDATE web_dispositivos_persistentes SET revogado_em=NOW() WHERE idusuario=? AND revogado_em IS NULL';
    $args = [$userId];
    if ($sessionHash !== null) {
        $q = $pdo->prepare('SELECT dispositivo_persistente FROM sessoes_usuario WHERE sessao_hash=? AND idusuario=?');
        $q->execute([$sessionHash, $userId]);
        $selector = $q->fetchColumn();
        $sql .= ' AND ' . ($selector ? 'selector' : 'sessao_hash') . ($others ? '<>' : '=') . ' ?';
        $args[] = $selector ?: $sessionHash;
    }
    $pdo->prepare($sql)->execute($args);
}

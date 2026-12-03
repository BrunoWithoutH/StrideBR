<?php
declare(strict_types=1);

function stridebr_persistent_policy(): array
{
    return [
        'idle' => max(1, min(365, (int) (getenv('STRIDEBR_WEB_LOGIN_IDLE_DAYS') ?: 90))) * 86400,
        'absolute' => max(1, min(730, (int) (getenv('STRIDEBR_WEB_LOGIN_ABSOLUTE_DAYS') ?: 365))) * 86400,
        'rotation' => max(300, min(604800, (int) (getenv('STRIDEBR_WEB_LOGIN_ROTATION_SECONDS') ?: 86400))),
        'grace' => 60,
        'touch' => max(30, min(900, (int) (getenv('STRIDEBR_WEB_LOGIN_TOUCH_SECONDS') ?: 300))),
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

/** Fresh database checks on every request; locks only for renewal, rotation or replay. */
function stridebr_persistent_consume(PDO $pdo, string $raw, ?int $now = null): ?array
{
    $parts = stridebr_persistent_parse($raw);
    if ($parts === null) return null;
    [$selector, $secret] = $parts;
    $policy = stridebr_persistent_policy();
    $sql = 'SELECT d.*, row_to_json(u) AS usuario FROM web_dispositivos_persistentes d JOIN usuarios u ON u.idusuario=d.idusuario WHERE d.selector=?';
    $read = static function (bool $lock) use ($pdo, $sql, $selector): array|false {
        $q = $pdo->prepare($sql . ($lock ? ' FOR UPDATE OF d' : ''));
        $q->execute([$selector]);
        return $q->fetch();
    };
    $inspect = static function (array $device, int $now) use ($secret, $policy): array {
        $user = json_decode($device['usuario'], true, 512, JSON_THROW_ON_ERROR);
        $hash = hash('sha256', $secret);
        $current = hash_equals($device['segredo_hash'], $hash);
        $previous = $device['anterior_hash'] !== null && hash_equals($device['anterior_hash'], $hash);
        $replay = $previous && strtotime((string)$device['anterior_ate']) <= $now;
        $valid = $user['statususuario'] === 'Ativo' && (int)$user['sessao_versao'] === (int)$device['sessao_versao']
            && $device['revogado_em'] === null && strtotime($device['inativo_expira_em']) > $now
            && strtotime($device['absoluto_expira_em']) > $now && ($current || ($previous && !$replay));
        $rotation = $current && strtotime($device['rotacionado_em']) <= $now - $policy['rotation'];
        $touch = strtotime($device['ultimo_uso_em']) <= $now - $policy['touch'];
        return [$user, $valid, $replay, $rotation, $touch];
    };
    $device = $read(false);
    if (!$device) return null;
    [$user, $valid, $replay, $rotation, $touch] = $inspect($device, $now ?? time());
    if (!$replay && !$valid) return null;
    $result = static fn(array $device, array $user, ?string $cookie): array => ['user'=>$user, 'selector'=>$selector, 'cookie'=>$cookie, 'expires'=>strtotime($device['absoluto_expira_em'])];
    if (!$replay && !$rotation && !$touch) return $result($device, $user, null);
    $pdo->beginTransaction();
    try {
        $device = $read(true);
        $lockedAt = $now ?? time();
        $answer = null;
        if ($device) {
            [$user, $valid, $replay, $rotation, $touch] = $inspect($device, $lockedAt);
            if ($replay) {
                $pdo->prepare('UPDATE web_dispositivos_persistentes SET revogado_em=COALESCE(revogado_em,?) WHERE selector=?')->execute([date('c', $lockedAt), $selector]);
            } elseif ($valid) {
                $cookie = null;
                if ($rotation) {
                    $next = bin2hex(random_bytes(32));
                    $pdo->prepare('UPDATE web_dispositivos_persistentes SET anterior_hash=segredo_hash, anterior_ate=?, segredo_hash=?, rotacionado_em=? WHERE selector=?')->execute([date('c', $lockedAt + $policy['grace']), hash('sha256', $next), date('c', $lockedAt), $selector]);
                    $cookie = $selector . '.' . $next;
                }
                if ($touch || $rotation) {
                    $idle = min(strtotime($device['absoluto_expira_em']), $lockedAt + $policy['idle']);
                    $pdo->prepare('UPDATE web_dispositivos_persistentes SET ultimo_uso_em=?, inativo_expira_em=? WHERE selector=?')->execute([date('c', $lockedAt), date('c', $idle), $selector]);
                }
                $answer = $result($device, $user, $cookie);
            }
        }
        $pdo->commit();
        return $answer;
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
    $principal = (string)($_SESSION['OwnerImpersonation']['IdUsuario'] ?? stridebr_user_id());
    $raw = (string)($_COOKIE[stridebr_persistent_cookie_name()] ?? '');
    $parts = stridebr_persistent_parse($raw);
    if (!$parts || !hash_equals($selector, $parts[0])) return false;
    if ($parts) {
        $result = stridebr_persistent_consume($pdo, $raw);
        if (!$result || !hash_equals($principal, (string)$result['user']['idusuario'])) return false;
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

function stridebr_persistent_prune(PDO $pdo, int $days = 90, int $limit = 1000, bool $apply = false): array
{
    if ($days < 90 || $days > 3650 || $limit < 1 || $limit > 10000) throw new InvalidArgumentException('Invalid retention or batch size');
    $cutoff = "CURRENT_TIMESTAMP - INTERVAL '{$days} days'";
    $sessionDays = max($days * 86400, (int)ini_get('session.gc_maxlifetime'));
    $lock = $apply ? ' FOR UPDATE SKIP LOCKED' : '';
    $pdo->beginTransaction();
    try {
        $q = $pdo->query("SELECT selector FROM web_dispositivos_persistentes WHERE COALESCE(revogado_em,LEAST(inativo_expira_em,absoluto_expira_em)) < $cutoff ORDER BY selector LIMIT $limit" . $lock);
        $devices = $q->fetchAll(PDO::FETCH_COLUMN);
        if ($apply && $devices) {
            $pdo->prepare('DELETE FROM web_dispositivos_persistentes WHERE selector IN (' . implode(',',array_fill(0,count($devices),'?')) . ')')->execute($devices);
        }
        $q = $pdo->query("SELECT sessao_hash FROM sessoes_usuario s WHERE ultimo_uso_em < CURRENT_TIMESTAMP - INTERVAL '{$sessionDays} seconds' AND (revogado_em IS NULL OR revogado_em < $cutoff) AND (dispositivo_persistente IS NULL OR dispositivo_persistente IN (SELECT selector FROM web_dispositivos_persistentes WHERE COALESCE(revogado_em,LEAST(inativo_expira_em,absoluto_expira_em)) < $cutoff)) ORDER BY sessao_hash LIMIT $limit" . $lock);
        $sessions = $q->fetchAll(PDO::FETCH_COLUMN);
        if ($apply && $sessions) {
            $pdo->prepare('DELETE FROM sessoes_usuario WHERE sessao_hash IN (' . implode(',',array_fill(0,count($sessions),'?')) . ')')->execute($sessions);
        }
        $pdo->commit();
        return ['mode'=>$apply ? 'apply' : 'dry-run', 'retention_days'=>$days, 'batch_limit'=>$limit, 'devices'=>count($devices), 'sessions'=>count($sessions)];
    } catch (Throwable $e) {
        if ($pdo->inTransaction()) $pdo->rollBack();
        throw $e;
    }
}

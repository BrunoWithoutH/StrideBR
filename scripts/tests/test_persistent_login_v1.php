<?php
declare(strict_types=1);
return function (PDO $pdo): void {
    $saved = $_SESSION;
    $savedCookies = $_COOKIE;
    try {
    $id = alphaTestUser($pdo, 'persistent_login');
    $user = stridebr_auth_load_user($pdo, $id);
    stridebr_auth_start_session($pdo, $user);
    $raw = stridebr_persistent_issue($pdo, $user);
    $parts = stridebr_persistent_parse($raw);
    AlphaTest::assert($parts !== null, 'Random persistent token');
    AlphaTest::same(90 * 86400, stridebr_persistent_policy()['idle'], 'Default idle policy');
    AlphaTest::same(365 * 86400, stridebr_persistent_policy()['absolute'], 'Default absolute policy');
    $q = $pdo->prepare('SELECT * FROM web_dispositivos_persistentes WHERE selector=?');
    $q->execute([$parts[0]]); $row = $q->fetch();
    AlphaTest::assert(!str_contains(json_encode($row), $parts[1]), 'Database never stores raw secret');
    AlphaTest::assert(stridebr_persistent_consume($pdo, $raw) !== null, 'Valid token');
    AlphaTest::assert(stridebr_persistent_consume($pdo, $parts[0] . '.' . str_repeat('0',64)) === null, 'Tampered token');
    AlphaTest::assert(stridebr_persistent_consume($pdo, '../token') === null, 'Malformed token');
    $pdo->prepare("UPDATE web_dispositivos_persistentes SET rotacionado_em=NOW()-INTERVAL '2 days' WHERE selector=?")->execute([$parts[0]]);
    $rotated = stridebr_persistent_consume($pdo, $raw);
    AlphaTest::assert($rotated !== null && $rotated['cookie'] !== null && $rotated['cookie'] !== $raw, 'Rotation');
    $parallel = stridebr_persistent_consume($pdo, $raw);
    AlphaTest::assert($parallel !== null && $parallel['cookie'] === null, 'Parallel old token allowed without overwriting new cookie');
    AlphaTest::assert(stridebr_persistent_consume($pdo, $rotated['cookie']) !== null, 'Rotated secret works');
    $pdo->prepare("UPDATE web_dispositivos_persistentes SET anterior_ate=NOW()-INTERVAL '1 second' WHERE selector=?")->execute([$parts[0]]);
    AlphaTest::assert(stridebr_persistent_consume($pdo, $raw) === null, 'Replay outside grace rejected');
    AlphaTest::assert(stridebr_persistent_consume($pdo, $rotated['cookie']) === null, 'Replay revokes device');
    foreach (['inativo_expira_em','absoluto_expira_em'] as $column) {
        $token = stridebr_persistent_issue($pdo, $user);
        $selector = stridebr_persistent_parse($token)[0];
        $expiration = "inativo_expira_em=NOW()-INTERVAL '1 second'" . ($column === 'absoluto_expira_em' ? ", absoluto_expira_em=NOW()-INTERVAL '1 second'" : '');
        $pdo->prepare("UPDATE web_dispositivos_persistentes SET $expiration WHERE selector=?")->execute([$selector]);
        AlphaTest::assert(stridebr_persistent_consume($pdo, $token) === null, 'Expired authorization');
    }
    $token = stridebr_persistent_issue($pdo, $user);
    $pdo->prepare("UPDATE usuarios SET statususuario='Desativado' WHERE idusuario=?")->execute([$id]);
    AlphaTest::assert(stridebr_persistent_consume($pdo, $token) === null, 'Blocked account');
    $pdo->prepare("UPDATE usuarios SET statususuario='Ativo', sessao_versao=sessao_versao+1 WHERE idusuario=?")->execute([$id]);
    AlphaTest::assert(stridebr_persistent_consume($pdo, $token) === null, 'Password/version change');
    $user = stridebr_auth_load_user($pdo,$id);
    $token = stridebr_persistent_issue($pdo,$user);
    stridebr_session_revoke_all($pdo,$id);
    AlphaTest::assert(stridebr_persistent_consume($pdo,$token) === null,'All-device logout');
    $user = stridebr_auth_load_user($pdo,$id);
    stridebr_auth_start_session($pdo,$user);
    $token = stridebr_persistent_issue($pdo,$user);
    $selector = stridebr_persistent_parse($token)[0];
    $_COOKIE[stridebr_persistent_cookie_name()]=$token;
    $xmin = static function (string $key) use ($pdo): string {
        $q=$pdo->prepare('SELECT xmin::text FROM web_dispositivos_persistentes WHERE selector=?');$q->execute([$key]);return (string)$q->fetchColumn();
    };
    $before=$xmin($selector);
    for ($n=0;$n<5;$n++) AlphaTest::assert(stridebr_persistent_valid_session($pdo),'Consecutive authenticated requests');
    AlphaTest::same($before,$xmin($selector),'Common validations do not write PostgreSQL row');
    $pdo->prepare("UPDATE web_dispositivos_persistentes SET ultimo_uso_em=NOW()-INTERVAL '10 minutes' WHERE selector=?")->execute([$selector]);
    $before=$xmin($selector);
    AlphaTest::assert(stridebr_persistent_valid_session($pdo),'Due touch accepted');
    AlphaTest::assert($before!==$xmin($selector),'Due touch persists activity');
    $_SESSION['OwnerImpersonation']=['IdUsuario'=>$id];$_SESSION['IdUsuario']='impersonated_target';
    AlphaTest::assert(stridebr_persistent_valid_session($pdo),'Impersonation validates original owner device');
    unset($_SESSION['OwnerImpersonation']);
    AlphaTest::assert(!stridebr_persistent_valid_session($pdo),'Another principal cannot reuse device');
    $_SESSION['IdUsuario']=$id;
    $consumeLocked = static function (string $raw, string $key, callable $release, ?int $fixedNow = null) use ($pdo, $id): string {
        $pdo->beginTransaction();
        $pdo->prepare('SELECT selector FROM web_dispositivos_persistentes WHERE selector=? FOR UPDATE')->execute([$key]);
        $child=proc_open([PHP_BINARY],[0=>['pipe','r'],1=>['pipe','w'],2=>['pipe','w']],$pipes,dirname(__DIR__,2));
        if (!is_resource($child)) { $pdo->rollBack(); throw new RuntimeException('Cannot launch concurrent validation'); }
        try {
            $code="<?php require 'src/includes/auth.php'; require 'src/config/pg_config.php'; ".
                '$pdo->exec('.var_export("SET application_name TO '".$id."'",true).');'.
                'echo stridebr_persistent_consume($pdo,'.var_export($raw,true).','.var_export($fixedNow,true).') === null ? "denied" : "allowed";';
            fwrite($pipes[0],$code);fclose($pipes[0]);
            $wait=$pdo->prepare("SELECT 1 FROM pg_stat_activity WHERE application_name=? AND wait_event_type='Lock'");
            $waiting=false;
            for ($attempt=0;$attempt<100;$attempt++) { $pdo->query('SELECT pg_stat_clear_snapshot()'); $wait->execute([$id]);if ($wait->fetchColumn()) { $waiting=true;break; } usleep(10000); }
            AlphaTest::assert($waiting,'Renewal waits for actual PostgreSQL device lock');
            $release();
            $pdo->commit();
            $decision=trim(stream_get_contents($pipes[1]));
            $errors=trim(stream_get_contents($pipes[2]));
        } finally {
            if ($pdo->inTransaction()) $pdo->rollBack();
            fclose($pipes[1]);fclose($pipes[2]);$exit=proc_close($child);
        }
        AlphaTest::same(0,$exit,'Concurrent validation worker exits successfully');
        $unexpected=preg_replace('/^.*\[StrideBR slow request\] GET \/ \d+ms\R?/m','',$errors);
        AlphaTest::same('',trim($unexpected),'Concurrent worker has no unexpected errors');
        return $decision;
    };
    $raceToken=stridebr_persistent_issue($pdo,$user);
    $raceKey=stridebr_persistent_parse($raceToken)[0];
    $pdo->prepare("UPDATE web_dispositivos_persistentes SET ultimo_uso_em=NOW()-INTERVAL '10 minutes' WHERE selector=?")->execute([$raceKey]);
    $decision=$consumeLocked($raceToken,$raceKey,static function () use ($pdo,$raceKey): void {
        $pdo->prepare('UPDATE web_dispositivos_persistentes SET revogado_em=NOW() WHERE selector=?')->execute([$raceKey]);
    });
    AlphaTest::same('denied',$decision,'Concurrent revocation wins over renewal under lock');
    foreach (['absolute','idle','previous','deterministic'] as $boundary) {
        $clockToken=stridebr_persistent_issue($pdo,$user);
        [$clockKey,$clockSecret]=stridebr_persistent_parse($clockToken);
        $fixedNow=time();$deadline=$fixedNow+3;
        $fields="ultimo_uso_em=NOW()-INTERVAL '10 minutes'";
        if ($boundary==='absolute') $fields.=',inativo_expira_em=to_timestamp(?),absoluto_expira_em=to_timestamp(?)';
        elseif ($boundary==='previous') $fields.=',anterior_ate=to_timestamp(?),anterior_hash=?,segredo_hash=?';
        else $fields.=',inativo_expira_em=to_timestamp(?)';
        $args=match($boundary) {
            'absolute'=>[$deadline,$deadline],
            'previous'=>[$deadline,hash('sha256',$clockSecret),hash('sha256',bin2hex(random_bytes(32)))],
            default=>[$deadline],
        };
        $pdo->prepare("UPDATE web_dispositivos_persistentes SET $fields WHERE selector=?")->execute([...$args,$clockKey]);
        $before=$xmin($clockKey);
        $decision=$consumeLocked($clockToken,$clockKey,static function () use ($deadline): void {
            AlphaTest::assert(time()<$deadline,'Worker holds a valid pre-expiration authorization while waiting');
            while (time()<$deadline) usleep(20000);
        },$boundary==='deterministic' ? $fixedNow : null);
        AlphaTest::same($boundary==='deterministic' ? 'allowed' : 'denied',$decision,'Lock-time boundary: '.$boundary);
        $q->execute([$clockKey]);$clockRow=$q->fetch();
        if ($boundary==='previous') AlphaTest::assert($clockRow['revogado_em']!==null && strtotime($clockRow['revogado_em']) >= $deadline,'Grace ending during lock wait records replay revocation at the refreshed clock');
        elseif ($boundary==='deterministic') AlphaTest::same($fixedNow,strtotime($clockRow['ultimo_uso_em']),'Injected timestamp also controls locked renewal writes');
        else AlphaTest::same($before,$xmin($clockKey),'Expiration during lock wait cannot renew or rotate device');
    }
    $old=[];
    foreach (['revoked','idle','absolute'] as $kind) {
        $raw=stridebr_persistent_issue($pdo,$user);$key=stridebr_persistent_parse($raw)[0];$old[]=$key;
        $set=match($kind) {
            'revoked'=>"revogado_em=NOW()-INTERVAL '91 days'",
            'idle'=>"inativo_expira_em=NOW()-INTERVAL '91 days'",
            'absolute'=>"inativo_expira_em=NOW()-INTERVAL '91 days',absoluto_expira_em=NOW()-INTERVAL '91 days'",
        };
        $pdo->prepare("UPDATE web_dispositivos_persistentes SET $set WHERE selector=?")->execute([$key]);
    }
    $freshRaw=stridebr_persistent_issue($pdo,$user);$freshKey=stridebr_persistent_parse($freshRaw)[0];
    $pdo->prepare('UPDATE web_dispositivos_persistentes SET revogado_em=NOW() WHERE selector=?')->execute([$freshKey]);
    $hash=hash('sha256',$id.'retention');
    $pdo->prepare('INSERT INTO sessoes_usuario (sessao_hash,idusuario,dispositivo_persistente) VALUES (?,?,?)')->execute([$hash,$id,$old[0]]);
    $activeHash=hash('sha256',$id.'active_history');
    $staleHash=hash('sha256',$id.'stale_history');
    $recentRevokeHash=hash('sha256',$id.'recent_revoke');
    $pdo->prepare("INSERT INTO sessoes_usuario (sessao_hash,idusuario,dispositivo_persistente,ultimo_uso_em) VALUES (?,?,?,NOW()-INTERVAL '200 days')")->execute([$activeHash,$id,$selector]);
    $pdo->prepare("INSERT INTO sessoes_usuario (sessao_hash,idusuario,ultimo_uso_em) VALUES (?,?,NOW()-INTERVAL '200 days')")->execute([$staleHash,$id]);
    $pdo->prepare("INSERT INTO sessoes_usuario (sessao_hash,idusuario,ultimo_uso_em,revogado_em) VALUES (?,?,NOW()-INTERVAL '200 days',NOW())")->execute([$recentRevokeHash,$id]);
    $dry=stridebr_persistent_prune($pdo);
    AlphaTest::assert($dry['devices']>=3,'Dry-run detects terminal old records');
    $q->execute([$old[0]]);AlphaTest::assert($q->fetch()!==false,'Dry-run preserves records');
    AlphaTest::throws(fn()=>stridebr_persistent_prune($pdo,89),'Retention shorter than audit window rejected');
    stridebr_persistent_prune($pdo,90,1000,true);
    foreach ($old as $key) { $q->execute([$key]);AlphaTest::assert($q->fetch()===false,'Old terminal device removed'); }
    $q->execute([$selector]);AlphaTest::assert($q->fetch()!==false,'Valid device kept');
    $q->execute([$freshKey]);AlphaTest::assert($q->fetch()!==false,'Recent revocation retained for replay/audit');
    $linked=$pdo->prepare('SELECT dispositivo_persistente FROM sessoes_usuario WHERE sessao_hash=?');$linked->execute([$hash]);
    AlphaTest::same(null,$linked->fetchColumn(),'Foreign key detaches history without deleting fresh session');
    $linked->execute([$activeHash]);AlphaTest::same($selector,$linked->fetchColumn(),'Old session of valid persistent device retained');
    $linked->execute([$staleHash]);AlphaTest::same(false,$linked->fetchColumn(),'Ancient unbound expired session removed');
    $linked->execute([$recentRevokeHash]);AlphaTest::assert($linked->fetch()!==false,'Recent session revocation retained despite ancient last use');

    } finally { $_SESSION = $saved; $_COOKIE = $savedCookies; }
};

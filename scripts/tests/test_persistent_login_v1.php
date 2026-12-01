<?php
declare(strict_types=1);
return function (PDO $pdo): void {
    $saved = $_SESSION;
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
    } finally { $_SESSION = $saved; }
};

<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') exit(2);
require_once __DIR__.'/../../src/includes/auth.php';
require __DIR__.'/../../src/config/pg_config.php';
if (!stridebr_is_development()) exit(2);
class SessionMeasureStatement extends PDOStatement {
    protected function __construct(private SessionMeasurePDO $owner) {}
    public function execute(?array $params = null): bool {
        $this->owner->queries++;
        if (preg_match('/^\s*(UPDATE|INSERT|DELETE)/i', $this->queryString)) $this->owner->writes++;
        return parent::execute($params);
    }
}
class SessionMeasurePDO extends PDO {
    public int $queries=0, $writes=0, $transactions=0;
    public function beginTransaction(): bool { $this->transactions++; return parent::beginTransaction(); }
}
$measured=new SessionMeasurePDO($dsn,$dbuser,$dbpassword,[PDO::ATTR_ERRMODE=>PDO::ERRMODE_EXCEPTION,PDO::ATTR_DEFAULT_FETCH_MODE=>PDO::FETCH_ASSOC,PDO::ATTR_EMULATE_PREPARES=>false]);
$measured->exec('SET search_path TO stridebr,public');
$measured->setAttribute(PDO::ATTR_STATEMENT_CLASS,[SessionMeasureStatement::class,[$measured]]);
$id='measure_'.bin2hex(random_bytes(5));
try {
    $pdo->prepare("INSERT INTO usuarios (idusuario,nomeusuario,emailusuario,senhausuario,username,statususuario) VALUES (?,'Session measure',?,'unused',?,'Ativo')")->execute([$id,$id.'@alpha-test.invalid',$id]);
    $user=stridebr_auth_load_user($pdo,$id);
    stridebr_auth_start_session($pdo,$user);
    $token=stridebr_persistent_issue($pdo,$user);
    $_COOKIE[stridebr_persistent_cookie_name()]=$token;
    $samples=[];
    for ($n=0;$n<30;$n++) {
        $start=hrtime(true);
        if (!stridebr_persistent_valid_session($measured)) throw new RuntimeException('Validation failed');
        $samples[]=(hrtime(true)-$start)/1e6;
    }
    sort($samples);
    $pidBefore=$pdo->query('SELECT pg_backend_pid()')->fetchColumn();
    stridebr_persistent_restore($pdo);
    require __DIR__.'/../../src/config/pg_config.php';
    $pidAfter=$pdo->query('SELECT pg_backend_pid()')->fetchColumn();
    echo json_encode(['distinct_restore_backends'=>count(array_unique([$pidBefore,$pidAfter])), 'scope'=>'persistent device validation only; same PostgreSQL, 30 consecutive calls, fresh token','requests'=>30,'queries'=>$measured->queries,'writes'=>$measured->writes,'transactions'=>$measured->transactions,'median_ms'=>$samples[15],'max_ms'=>max($samples)],JSON_PRETTY_PRINT),PHP_EOL;
} finally { $pdo->prepare('DELETE FROM usuarios WHERE idusuario=?')->execute([$id]); }

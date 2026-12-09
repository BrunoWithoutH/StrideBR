<?php

declare(strict_types=1);

$root = dirname(__DIR__, 2);
$read = static fn(string $path): string => (string) file_get_contents($root . '/' . $path);
$n = 0;
$assert = static function (bool $ok, string $message) use (&$n): void {
    $n++;
    if (!$ok) throw new RuntimeException($message);
};

$build = $read('src/function/build_identifier.php');
$app = $read('src/includes/app.php');
$api = $read('src/function/api_v1.php');
$footer = $read('src/layout/footer.php');
$diagnostics = $read('public/admin/diagnostics.php');
$home = $read('public/home.php');
$homeCss = $read('public/assets/css/dashboard-v2.css');
$competitions = $read('public/user/competicoes.php');
$routes = $read('public/user/rotas.php');
$pacer = $read('public/user/pacer.php');
$pacerCss = $read('public/assets/css/pacer-web.css');
$dockerfile = $read('Dockerfile');
$dockerignore = $read('.dockerignore');
$deploy = $read('docs/DEPLOY_DOKPLOY.md');

$assert(str_contains($build, '.stridebr-revision') && !str_contains($build, 'getenv('), 'A revisão servida precisa vir do artefato.');
$assert(str_contains($app, 'stridebr_build_identifier()') && str_contains($api, 'stridebr_build_identifier()'), 'Web e API precisam compartilhar a mesma fonte de build.');
$assert(!str_contains($app, '20260825-daily-use-polish'), 'Web não pode fingir build hardcoded quando identificador está ausente.');
$assert(str_contains($footer, '$footerBuild !==') && str_contains($diagnostics, 'build não informado'), 'Footer/admin precisam lidar com build ausente sem mostrar identificador stale.');
$assert(str_contains($dockerfile, 'write-build-revision.php') && str_contains($dockerfile, 'COPY --exclude=.git') && str_contains($dockerignore, "\n.stridebr-revision\n"), 'Build deve gerar um arquivo próprio e manter .git fora da imagem.');
$assert(str_contains($deploy, 'durante o build da imagem') && str_contains($deploy, 'pode ser removido'), 'Deploy precisa documentar que a revisão vem da imagem.');

$assert(str_contains($home, 'data-dashboard-module="recent"') && str_contains($home, 'activity.import_activity') && !str_contains($home, '>Última atividade<'), 'Home PT-BR precisa usar lista de atividades recentes, não card isolado de última atividade.');
$assert(str_contains($homeCss, '.dashboard-home-layout') && str_contains($homeCss, 'minmax(280px,320px)') && str_contains($homeCss, '.dashboard-period-strip'), 'Home precisa usar composição principal com rail e faixa compacta de 28 dias.');
$assert(str_contains($home, 'dashboard-button-primary') && str_contains($home, 'home.log_activity') && str_contains($home, 'home.record_gps'), 'Gravar com GPS e registrar atividade precisam liderar o topo.');

$assert(str_contains($competitions, '$all === [] && !$isFormOpen') && str_contains($competitions, "stridebr_t('competitions.empty')") && str_contains($competitions, "stridebr_t('competitions.empty_help')"), 'Competições vazias precisam de uma única superfície de empty state.');
$assert(str_contains($competitions, "stridebr_t('competitions.upcoming')") && str_contains($competitions, "stridebr_t('competitions.history')"), 'Competições com dados precisam separar próximas e histórico.');
$assert(!str_contains($competitions, "stridebr_t('competitions.recent')"), 'Título genérico Recentes não deve comandar a lista pessoal.');

$assert(str_contains($routes, 'if ($routeTotal === 0 && $detail === null)') && str_contains($routes, "stridebr_t('routes.empty')"), 'Rotas vazias precisam evitar split pane sem conteúdo.');
$assert(str_contains($routes, "stridebr_t('routes.new')") && str_contains($routes, 'data-route-detail-map'), 'Rotas precisa manter CTA útil e detail com mapa quando houver dados.');

$assert(str_contains($pacer, '$hasAnyPlans') && str_contains($pacer, 'is-first-use'), 'Pacer zero-state precisa priorizar o editor real.');
$assert(str_contains($pacer, 'Estratégias de ritmo para treinos e provas.') && str_contains($pacerCss, '.pacer-layout.is-first-use'), 'Pacer precisa ter descoberta e layout de primeiro uso próprios.');


$fixture = sys_get_temp_dir() . '/stridebr-revision-' . bin2hex(random_bytes(8));
mkdir($fixture . '/src/function', 0700, true);
mkdir($fixture . '/git/refs/heads', 0700, true);
$stamp = $fixture . '/.stridebr-revision';
$gitDir = $fixture . '/git';
$head = $gitDir . '/HEAD';
$ref = $gitDir . '/refs/heads/main';
$packed = $gitDir . '/packed-refs';
$legacy = $fixture . '/.stridebr-build';
$helper = $fixture . '/src/function/build_identifier.php';
copy($root . '/src/function/build_identifier.php', $helper);
require $helper;
$capture = static function (string $gitDir) use ($root): string {
    $argv = ['write-build-revision.php', $gitDir];
    ob_start();
    require $root . '/docker/write-build-revision.php';
    return trim((string) ob_get_clean());
};

try {
    putenv('STRIDEBR_BUILD=84351be');
    putenv('STRIDEBR_BUILD_FILE_FALLBACK=true');
    file_put_contents($legacy, '84351be');
    $assert($capture($gitDir) === '' && stridebr_build_identifier() === null, 'Ausência de metadados deve ignorar o build antigo do ambiente e do checkout.');

    $first = str_repeat('a', 40);
    $second = str_repeat('b', 40);
    file_put_contents($head, $first . PHP_EOL);
    file_put_contents($stamp, $capture($gitDir));
    $assert(stridebr_build_identifier() === $first, 'Artefato com HEAD destacado deve expor a própria revisão.');

    file_put_contents($head, "ref: refs/heads/main\n");
    file_put_contents($packed, "# pack-refs\n" . $first . " refs/heads/main\n");
    file_put_contents($ref, $second . PHP_EOL);
    file_put_contents($stamp, $capture($gitDir));
    $assert(stridebr_build_identifier() === $second, 'Referência solta mais nova precisa vencer o valor empacotado anterior.');

    unlink($ref);
    file_put_contents($stamp, $capture($gitDir));
    $assert(stridebr_build_identifier() === $first, 'Checkout com referência empacotada deve resolver o próprio HEAD.');

    file_put_contents($head, 'ref: refs/heads/../../outside');
    file_put_contents($stamp, $capture($gitDir));
    $assert(stridebr_build_identifier() === null, 'Referência inválida deve produzir revisão desconhecida.');
} finally {
    foreach ([$stamp, $legacy, $head, $packed, $helper] as $file) {
        if (is_file($file)) unlink($file);
    }
    foreach (['src/function', 'src', 'git/refs/heads', 'git/refs', 'git'] as $directory) {
        rmdir($fixture . '/' . $directory);
    }
    rmdir($fixture);
}

printf("✓ production stabilization/web polish static: %d assertions\n", $n);

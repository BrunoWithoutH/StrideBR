<?php

declare(strict_types=1);

function stridebr_navigation_area(string $path, string $ownProfile): ?string
{
    return match ($path) {
        '/home.php' => 'home',
        '/user/cronogramatreinos.php', '/user/agenda-mensal.php', '/user/biblioteca.php',
        '/user/exercicioscronograma.php', '/user/exerciciostreinomodelo.php', '/user/treinador.php' => 'training',
        '/user/atividades.php', '/user/editatividade.php', '/user/importar-exportar.php',
        '/user/gravar-atividade.php' => 'activities',
        '/user/progresso.php', '/user/metas.php', '/user/comparar-atividades.php' => 'progress',
        '/user/pacer.php', '/user/rotas.php', '/user/zonas.php', '/user/ferramentastreino.php' => 'tools',
        '/calendario.php', '/evento.php' => 'events',
        $ownProfile, '/user/perfil.php', '/user/edit-profile.php', '/user/settings.php',
        '/user/account.php', '/user/equipamentos.php' => 'account',
        default => null,
    };
}

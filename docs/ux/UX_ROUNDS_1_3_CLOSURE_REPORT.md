# StrideBR Core/Web · Fechamento das Rodadas 1–3

**Validação parcial.** Gate estático, integração nativa e regressões de navegador aprovados. A etapa Docker e a validação em dispositivo físico continuam pendentes. A Rodada 4 permanece planejada.

## Base e preservação

O trabalho partiu de `main`, HEAD `ec9a0d0`, no checkout real `/srv/http/stridebr`. O `git diff --check` inicial passou. Havia 61 arquivos rastreados alterados, com 1.208 inserções e 318 remoções, e sete arquivos locais novos. O HEAD já contém a implementação da Rodada 1. A geometria do Layout Standard V1, a Rodada 2 e a Rodada 3 estavam no conjunto local. Capturamos o estado pré-reparo para comparar o conteúdo por etapa.

A implementação preserva as 68 alterações locais iniciais. Os testes com escrita usaram PostgreSQL de QA por socket local, fixtures sintéticas e HTTP em loopback. O ambiente de QA já dispunha das ferramentas nativas em diretórios privados. Nenhuma migration nova, edição de `.env`, alteração da API Mobile, Android ou Teams, operação no banco de produção, commit, push ou deploy.

## Causas e correções

| Caso | Causa reproduzida | Correção e verificação |
| --- | --- | --- |
| Raio CSS | O cartão `.support-project-method`, na página de apoio, declarava `border-radius: 12px` diretamente. | Aplica `--radius-card`, raio semântico de 14 px. O Chromium confirmou 12 → 14 px nos dois temas com os mesmos dados. O auditor de 23 folhas CSS passou. |
| Perfil → Preferências | O PHP embutido sem roteador entregava `302` para `/u/{username}` e o navegador voltava à Home. O template de Perfil já oferecia o link de Preferências. Com a regra de `public/.htaccess` reproduzida em QA, a mesma suíte e o mesmo código do baseline passaram. | Mantive o link e a interface. A suíte verifica HTTP, a rota efetivamente carregada e o nome acessível de Preferências antes de navegar. A regressão passou em desktop, tablet e mobile. A checagem dedicada abriu Perfil → Preferências → Privacidade em 390 e 1366 px, PT-BR e EN. |
| i18n da cópia | Sucesso e seleção manual estavam escritos em português no JavaScript, inclusive com runtime em inglês. Os rótulos iniciais dos dois botões também estavam fixos em português. | A cópia usa `common.copied` e a seleção manual tem chave bilingue. Botões e região de estado usam o idioma efetivo da interface. A cópia nativa da chave e do código, o retorno do rótulo e o fallback foram verificados em PT-BR/EN, claro/escuro. |
| Scripts locais | `scripts/test_static.sh` e `scripts/test_all.sh` estavam em modo `0660`, apesar de `100755` no índice. O ext4 está montado com execução permitida. O checkout fica sob o compartilhamento Samba `Homelab`, cuja máscara e modo forçado de criação são `0660`. A ACL observada também refletia `rw`, e `core.filemode=false` ocultava a diferença no status. O histórico disponível permite identificar a perda local do bit, sem atribuir uma operação específica. | Restaurei somente o bit de execução do proprietário nos dois scripts, para `0760`. As permissões dos demais arquivos, a configuração do Git e o Samba permanecem como estavam. Os gates passaram a iniciar com `./scripts/…` no próprio checkout. |

Após o primeiro reparo, o gate revelou dois contratos da Rodada 3 que a falha inicial impedia de alcançar. O chip e o contador de filtros já usavam `--radius-full` e passaram a declarar `corner-shape: round`. O estilo da orientação do compositor foi movido de `atividades.css` para `activity-sharing.css`, com as mesmas declarações. A checagem i18n também passou a exigir explicitamente `nav.account` no `aria-label` do acionador desktop, o rótulo de conta adotado na Rodada 1. As outras asserções de i18n e do sistema de raios foram preservadas.

## Antes e depois

As quatro combinações de tema e idioma da página de apoio estão em `antes` e `depois`, dentro de `UX - Fechamento Rodadas 1–3` no StrideBRDocs. Nos dois idiomas o cartão manteve a estrutura, e em inglês a confirmação mudou de **Copiado** para **Copied**. A chave e o QR das imagens são sintéticos. Há quatro capturas da ação de Preferências no Perfil e cinco capturas adicionais da regressão da Rodada 3, guardadas na pasta deste fechamento.

## Testes

| Verificação | Antes | Fechamento |
| --- | --- | --- |
| `git diff --check` e `composer validate --strict` | PASS | **PASS** |
| `./scripts/test_static.sh` | Sem bit de execução. Via `sh`, falhava no raio de 12 px. | **PASS** diretamente no checkout real. |
| Sistema de raios | FAIL no cartão de apoio | **PASS**, 23 folhas CSS. |
| Cobertura i18n | FAIL na confirmação de cópia | **PASS**, 4.502 asserções e 4.408 chaves por idioma. |
| Apoio em Chromium | Inglês reproduzia o texto em português. | **PASS**, 64 verificações em cada fase da comparação. Usa clipboard real para o caminho de sucesso e falha induzida para o fallback. |
| Integração nativa | 42 suítes, 1.671 asserções no baseline da Rodada 3 | **PASS**, 42 suítes, 1.671 asserções, zero falhas, em PostgreSQL 16 descartável. O runner nativo registrou as 35 migrations existentes e a segunda aplicação reconheceu as já registradas. |
| Gate oficial `./scripts/test_all.sh` | Parava na etapa estática quando executado com modo corrigido em cópia | **PASS** na etapa estática. **BLOQUEADO** ao acessar o socket na etapa Docker. A integração pelo wrapper ficou **NOT VERIFIED**. |
| Layout Standard V1 | PASS na Rodada 3 | **PASS** em Chromium, dez dimensões e PT-BR/EN. |
| UX Rodada 1 | FAIL em PHP embutido sem rewrite. PASS com rewrite, sobre o código anterior ao reparo. | **PASS** em Chromium com rewrite, com e sem as flags de planejamento. |
| UX Rodada 2 | PASS na Rodada 3 | **PASS** em Chromium com as flags ligadas e desligadas. |
| UX Rodada 3 | PASS | **PASS** em Chromium, incluindo importação, GPS offline, nova autenticação e reenvio idempotente. |
| Perfil e Preferências | Link funcional ao servir o rewrite | **PASS** no percurso desktop/mobile em PT-BR/EN. |
| Product UX Round estático, executado isoladamente | FAIL, nove divergências de Progresso e Comparar atividades | **FAIL herdada**, saída idêntica. Está fora do gate oficial. A suíte `Product UX Consolidation`, que faz parte dele, passou com 48 asserções. |
| Activity Mobile Density V1 | Dependente de Docker | **NOT VERIFIED**. O fixture exige um app no Compose e o navegador usa a porta 8080. |
| Dispositivo físico | Pendente | **NOT VERIFIED** para toque real, teclado nativo, tela bloqueada, operação de PWA, localização em campo e leitor de tela. |

## Ambiente Docker e execução posterior

O cliente e o plugin Compose estão disponíveis. O socket local tem modo `0660`, proprietário `root` e grupo `docker`. A conta desta sessão não pertence a esse grupo. `docker info` e a etapa Docker do gate confirmaram `permission denied`. As permissões do socket, grupos e serviços permaneceram como estavam.

Em um host de QA com Docker autorizado, sem os contêineres StrideBR ativos e com as portas 8080 e 5434 livres, executar no checkout descartável contendo as mudanças revisadas, sem `.env` ou credenciais de produção. Os passos pressupõem PHP, Node, Composer e Playwright com Chromium disponíveis.

```sh
chmod u+x scripts/test_all.sh scripts/test_static.sh
STRIDEBR_TEST_DB_NAME=stridebr_alpha_integration_test TERM=xterm ./scripts/test_all.sh
```

Para a suíte de densidade nesse checkout descartável, depois do gate e com um volume exclusivo de QA:

```sh
export STRIDEBR_DB_NAME=stridebr_mobile_density_test
docker compose up -d --build app
export STRIDEBR_BROWSER_ARTIFACTS='/srv/storage/usuarios/Bruno/Arquivos/StrideBR/StrideBRDocs/UX - Fechamento Rodadas 1–3/densidade-mobile'
python3 scripts/tests/browser_activity_mobile_density_v1.py
```

## Arquivos deste fechamento

| Grupo | Arquivos |
| --- | --- |
| Raio e estilos | `public/assets/css/ui-refresh.css`, `atividades.css`, `activity-sharing.css` |
| Cópia de apoio | `public/pages/about/support-project.php`, `public/assets/js/support-project.js`, `src/i18n/pt-BR.php`, `src/i18n/en.php` |
| Cobertura | `scripts/tests/browser_ux_navigation_round1.py`, `scripts/tests/test_i18n_coverage.php` |
| Documentação | Roadmap, relatório de navegação, relatórios das Rodadas 2/3 e este fechamento em `docs/ux` |
| Modo local | `scripts/test_static.sh` e `scripts/test_all.sh`, sem alteração do conteúdo ou do índice |

## Inventário e proposta de commits

O diretório `/srv/storage/usuarios/Bruno/Arquivos/StrideBR/StrideBRDocs/UX - Fechamento Rodadas 1–3` contém `INVENTARIO_WORKING_TREE.md`, `GIT_DIFF_STAT.txt` com o diff acumulado e o delta deste fechamento, e `RESULTADOS_QA.txt`. O inventário compara o HEAD, a cópia de QA anterior à Rodada 2, a anterior à Rodada 3, a anterior ao fechamento e o checkout final. Cada coluna indica alteração de conteúdo naquele período.

1. **Manter a Rodada 1 como base.** A navegação já está em `ec9a0d0`. O diagnóstico do ambiente e o teste de Preferências pertencem ao fechamento.
2. **Layout Standard V1.** Versionar primeiro os eixos comuns, as classes de layout dos templates, o ajuste de abas em Minha conta, os testes e a documentação. A adaptação do teste de compartilhamento compacto aos eixos e gutters é parte do Layout. As mudanças em Home, Biblioteca, Progresso e páginas institucionais presentes nesse primeiro delta são de layout exterior.
3. **Rodada 2.** Aplicar o delta de planejamento após o Layout. Incluir os testes e o relatório. Os mesmos arquivos de Cronogramas e Agenda também têm hunks do Layout.
4. **Rodada 3.** Aplicar o delta de registro e atividades após planejamento. Inclui a correção de GPS em PT-BR, a leitura do contexto de sessão e as regressões correspondentes. O estilo de Compartilhar e o contrato do chip podem ser incorporados à Rodada 3 durante a preparação de um histórico com gates verdes.
5. **Fechamento.** Agrupar o reparo do apoio, a verificação Profile → Preferências, a asserção do menu Minha conta e a documentação final. Para uma série em que cada commit precise passar no gate, adiantar os reparos de apoio e da asserção do menu antes das rodadas, e incorporar os dois ajustes de CSS da Rodada 3 ao commit dela.

É viável manter commits incrementais porque os checkpoints registram deltas mesmo em arquivos compartilhados. Conferir cada patch e executar o gate em um worktree descartável antes de preparar o índice real. `ui-refresh.css`, `atividades.css`, os catálogos PT/EN, o roadmap, as páginas de planejamento e o fixture de navegação exigem revisão por hunk ou aplicação ordenada dos deltas. Se o histórico intermediário não puder ser reproduzido no ambiente de revisão, um commit consolidado das mudanças locais preserva a ordem funcional, com menor precisão no histórico.

Os arquivos de código preexistentes na base e as nove divergências estáticas isoladas de Progresso/Comparação ficam fora do fechamento. Aquelas divergências já existiam ao iniciar a Rodada 2 e permanecem registradas. Nenhum hunk de produto sem atribuição foi identificado no conjunto local inspecionado. O inventário exclui `.env`, credenciais, JSON de fixtures temporárias, caches, logs locais e artefatos pessoais. O código versionável dos fixtures sintéticos permanece listado com a rodada correspondente.

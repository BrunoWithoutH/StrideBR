# StrideBR Core/Web · Fechamento técnico V1 da Evolução de UX

**Implementação encerrada · Validação parcial**

## Estado do checkout

A tarefa começou na branch `main`, com a árvore limpa, em `244a791fb8a4a391be701a03c1894862d513977d`. A baseline usou uma cópia dessa revisão. O candidato foi executado em loopback no checkout real `/srv/http/stridebr`, com contas fictícias e PostgreSQL descartável. O commit do fechamento reúne o código, a cobertura de regressão e os documentos. As evidências externas incluem o hash final, o inventário de arquivos e o diff.

## Pacer Web

Na baseline, uma estratégia com lacuna entre segmentos era rejeitada pelo serviço. A prévia ocultava o motivo na sessão EN. O formulário voltava à estratégia e aos campos anteriores com a mensagem em português. O salvamento gravava um aviso de sucesso na sessão, mas a página do Pacer não o exibia.

A validação canônica passou a fornecer um identificador estável de motivo e, quando aplicável, a posição do segmento. A camada Web traduz o motivo por meio dos catálogos PT-BR e EN e associa a mensagem ao campo acionável. Os textos e tipos de erro consumidos pela API canônica continuam disponíveis. As fórmulas, unidades, limites e persistência permanecem no serviço existente.

- A prévia e o salvamento exibem detalhes de validação no idioma ativo. Validação, falha de gravação, perda de resposta e sessão inválida têm tratamentos distintos.
- O envio via navegador mantém o formulário no lugar. Uma rejeição em HTML também repõe os valores enviados, inclusive segmentos, estratégia, opções avançadas e o indicador de que elas foram alteradas. A mensagem recebe foco, o campo relacionado ganha indicação acessível e o contraste do alerta usa o token de texto de perigo em ambos os temas.
- Uma gravação com falha confirmada libera a correção e o reenvio. Uma resposta incerta mantém a chave de idempotência original. O teste de perda de resposta após commit verificou que a nova tentativa retornou HTTP 409 e que havia uma única estratégia salva.
- Um token de sessão recusado preserva o formulário. A nova tentativa consulta a sessão existente e renova o token se a identidade continuar a mesma. Uma gravação concluída abre a estratégia salva e mostra a confirmação no idioma ativo.

As capturas usam uma lacuna fictícia de 1 km e o mesmo formulário de edição. As verificações de HTTP 500 dispararam uma falha de gravação no PostgreSQL de QA por um gatilho temporário restrito a nomes fictícios com prefixo de teste. O gatilho não faz parte do produto. O teste interrompeu respostas no Playwright para reproduzir falha de transporte e confirmação perdida. O banco real e o schema do produto não foram alterados.

## Resultados de QA

| Verificação | Resultado | Alcance |
|---|---|---|
| Composer, sintaxe e diff | **PASS** | composer validate --strict, php -l nos arquivos alterados, node --check e git diff --check. |
| Gate estático oficial | **PASS** | TERM=xterm ./scripts/test_static.sh, incluindo os testes do Pacer, do design system e a cobertura i18n. |
| Cobertura i18n | **PASS** | 4.950 asserções e 4.856 chaves por idioma. Referência da Rodada 5 de 4.920 asserções. |
| Integração PostgreSQL nativa | **PASS** | 42 suítes, 1.673 asserções e zero falhas. scripts/migrate_product.sh apply executado duas vezes no banco descartável, com 35 versões registradas. |
| Layout Standard V1 | **PASS** | browser_layout_standard_v1.py, geometria e interações em PT-BR e EN. |
| Rodadas 1 e 2 | **PASS** | browser_ux_navigation_round1.py e browser_ux_training_round2.py, desktop/mobile, navegação, agenda, papéis, agendamento e treino ativo. |
| Rodada 3 | **PASS** | browser_ux_activities_round3.py, registro, Histórico, prévia, detalhe, compartilhamento, importação, exportação e GPS retomado. |
| Rodada 4 | **PASS** | browser_ux_home_library_progress_round4.py, Home, Biblioteca e Progresso em dez larguras. |
| Rodada 5 e PWA emulado | **PASS** | browser_ux_accessibility_round5.py em 1600 px claro/PT-BR e 390 px escuro/EN. PWA standalone simulado, 12 asserções da suíte adicional. |
| Verificação consolidada de superfícies | **PASS** | Pessoas, Treinador, Rotas, Zonas, Perfil, Preferências, Equipamentos e Pacer. 16 variações representativas sem overflow global. |
| Product UX, Progresso e Biblioteca/lote | **PASS** | Product UX estático (29), consolidação em navegador (31), Progresso e comparação (47) e Biblioteca/seleção em lote (49). |
| Pacer específico | **PASS** | Chromium e Firefox em PT-BR/EN. Rejeição 422, gravação 500 induzida em QA, sessão 403, recuperação nativa e falha de conexão. Prévia, foco, contraste do erro, correção e nova tentativa até a confirmação. |
| Contratos estáticos do Pacer | **PASS** | 42 asserções da suíte Web e 29 do serviço canônico V2. |
| Activity Mobile Density V1 com QA nativo | **PASS** | Mesmas asserções da suíte, com fixture em QA nativo e recorte em 320, 390, 768 e 1366 px. 807 asserções, ambos os idiomas e os temas. |
| Integração oficial via Docker | **BLOQUEADO** | scripts/test_all.sh concluiu a etapa estática. O Compose ficou inacessível na baseline e no candidato. |
| Activity Mobile Density V1 via Compose | **BLOQUEADO** | browser_activity_mobile_density_v1.py parou ao tentar iniciar a fixture pelo socket Docker. |
| Dispositivos físicos, leitores de tela e participantes | **NÃO VERIFICADO** | Mantidos no protocolo permanente. |

As suítes das Rodadas 4 e 5 receberam esperas por estados observáveis da mesma jornada. A Rodada 4 aguarda a inicialização do popover de toque e confere o período na URL antes de medir os resultados atualizados. A Rodada 5 espera o desbloqueio de rolagem processado por quadro de renderização. As asserções sobre os resultados foram preservadas.

O comando da regressão do Pacer usa uma fixture descartável criada por `fixture_ux_home_library_progress_round4.php` e um servidor local com o parâmetro `STRIDEBR_BROWSER_URL`.

```bash
python3 scripts/tests/browser_pacer_web_recovery.py fixture.json
python3 scripts/tests/browser_pacer_web_recovery.py fixture.json --engine firefox
```

A opção `--database-failure` inclui o HTTP 500 real. Para reproduzi-lo, aplique `QA_FALHA_PACER.sql` somente no banco descartável indicado pelo próprio script. Remova o gatilho e a função temporária ao terminar. O ZIP inclui capturas em `Antes`, `Depois` e `Regressões`, duas montagens (uma por idioma), o diff e os resultados resumidos. A suíte da Rodada 3 tem saída fixa na pasta histórica de percursos. As capturas desta execução também estão em `Regressões/Rodada 3`.

## Docker e validações pendentes

O contexto Docker disponível foi `default` em `unix:///var/run/docker.sock`. O socket pertencia a `root:docker`, com modo `0660`. A sessão não tinha acesso ao grupo do socket, e não foi localizado um contexto rootless ou um alias do StrideBR para executar o gate com outra autorização. O alias `sbczip` serve para exportar código. O Compose retornou `permission denied while trying to connect to the docker API at unix:///var/run/docker.sock`. Nenhuma permissão foi alterada.

Em um ambiente de **QA isolado** e com acesso ao Compose, execute os dois percursos oficiais.

```bash
cd /srv/http/stridebr
STRIDEBR_TEST_DB_NAME=stridebr_alpha_integration_test TERM=xterm ./scripts/test_all.sh
docker compose up -d app
python3 scripts/tests/browser_activity_mobile_density_v1.py
```

O Pacer mantém o rascunho no formulário durante a falha. Fechar a aba ou recarregar manualmente fora do fluxo de correção exige preencher novamente. Os testes em aparelhos físicos, com leitores de tela e com participantes seguem pendentes. A verificação de conformidade integral com a WCAG continua aberta.

## Encerramento do programa

As cinco rodadas permanecem **IMPLEMENTADO**. O desenvolvimento do programa de UX 2026/2027 está encerrado. A homologação com pessoas, dispositivos e Compose segue aberta. Os padrões continuam como requisitos de Core/Web para entregas futuras. [Roadmap](UX_EVOLUTION_ROADMAP_2026_2027.md) · [Padrão Global de Interface](GLOBAL_INTERFACE_STANDARD_V1.md) · [Layout Standard V1](LAYOUT_STANDARD_V1.md) · [Protocolo de validação](UX_GLOBAL_VALIDATION_PROTOCOL.md)

Os arquivos de entrega ficam em `StrideBR/Versionamento` e `StrideBR/StrideBRDocs`, nos Arquivos acessíveis por SSH. O ZIP de evidências inclui o diff, o inventário, os resultados e as capturas.

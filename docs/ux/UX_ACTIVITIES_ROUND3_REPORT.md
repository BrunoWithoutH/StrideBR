# StrideBR UX Evolution · Rodada 3

## Activities & Recording UX

**IMPLEMENTADO · PARTIAL VALIDATION — EXPLICIT PENDING ITEMS**

## A. Working tree e baseline

A rodada começou na branch `main`, HEAD `ec9a0d0`, no checkout real em `/srv/http/stridebr`. Havia 52 arquivos rastreados modificados, com 853 linhas adicionadas e 266 removidas, além de quatro arquivos locais novos do Layout Standard V1 e da Rodada 2. O `git diff --check` inicial passou. Uma cópia descartável desse estado local serviu aos testes e às imagens de referência. O ZIP informado ficou fora do processo.

## B. Rodadas anteriores e Layout Standard V1

A documentação, o código e o teste de navegador do [Layout Standard V1](LAYOUT_STANDARD_V1.md) estavam presentes. A geometria passou em Chromium, incluindo os eixos de cabeçalho e abas, 1440 px no conteúdo comum, respiro móvel de 16 px e calendários expandidos. A suíte de planejamento da [Rodada 2](UX_TRAINING_ROUND2_REPORT.md) passou. A navegação da Rodada 1 preserva as entradas existentes. A suíte completa dessa rodada esbarra no ponto de Perfil indicado na seção P.

O inventário confirmou as implementações Web de Workout Builder V2, Workout Execution V2, Training Platform Consistency V1, Activity Detail V3, Shared Activity, GPS com IndexedDB, login persistente e Mobile API. As mudanças de apresentação e confirmação são locais à Web.

## C. Fechamento visual da Rodada 2

| Controle no tema escuro | Texto / fundo antes e depois | Borda / fundo antes | Borda / fundo depois |
| --- | ---: | ---: | ---: |
| Seletor de cronograma | 12,60:1 | 1,51:1 | 8,78:1 |
| Chip flutuante do Timer | 15,21:1 | 1,51:1 | 8,78:1 |

Medição a partir dos valores RGB calculados pelo Chromium no estado normal, em 390 × 844, nos dois idiomas. A borda pouco visível foi reproduzida em ambos. Ajustei borda, hover e indicação de foco com os tokens escuros existentes e preservei a indicação de desabilitado. O tema claro manteve a aparência anterior. A medição da tabela cobre o estado normal.

## D. Mapa dos percursos originais

Passos abaixo contam ações principais depois de abrir Atividades ou o atalho correspondente. Esforço, observações, equipamento, rota e outras opções dependem da modalidade e das regras já existentes.

| Percurso | Passos e decisões no baseline | Ambiguidade e contexto |
| --- | --- | --- |
| Registrar corrida de ontem | Abrir cadastro → escolher modalidade → informar data e resultado → salvar. O título sugerido vinha da modalidade. | Comandos de registro manual e GPS ficavam próximos. A confirmação destacava a visibilidade e oferecia acesso ao detalhe. |
| Registrar musculação | Escolher modalidade → adicionar exercícios e séries → preencher resultados → salvar. Vínculo ao treino é opcional onde o modelo oferece. | Métricas seguem o modelo da modalidade. O vínculo podia exigir abrir opções. |
| Começar gravação | Abrir GPS → escolher modalidade e meta, se desejada → iniciar e autorizar localização. Corrida rápida usa modalidade pronta. | Aquisição e precisão da posição dividiam atenção com o avanço da gravação e a conectividade. |
| Encerrar e recuperar GPS | Finalizar → revisar → enviar. Caso pendente, reabrir e recuperar ou reenviar após regularizar a conexão e a sessão. | Arquivo local, estado da gravação e retorno do servidor exigem mensagens distintas. |
| Importar relógio | Escolher arquivo → revisar análise → confirmar → abrir a atividade. Possível duplicata exige autorização explícita. | Precisava ficar evidente que selecionar e analisar o arquivo são ações anteriores à gravação no Histórico. |
| Encontrar e analisar | Abrir Histórico → pesquisar ou filtrar → selecionar linha → abrir detalhe completo quando necessário. | Filtros adicionais fechados podiam permanecer ativos. Desktop oferece lista e prévia lado a lado. Mobile abre a prévia em fluxo próprio. |
| Corrigir registro | Selecionar → editar → alterar valor → salvar ou cancelar. Campos recuperam dados do registro. | Grupos de cadastro/edição tinham pouca orientação comum. Retorno e preservação são mais importantes ao editar dados importados ou vinculados. |
| Compartilhar | Selecionar atividade → abrir compartilhamento → escolher formato/métricas → revisar → exportar imagem. | Data, rota e métricas escolhidas aparecem na prévia. O escopo de compartilhamento depende das permissões e opções existentes. |
| Exportar dados | Selecionar → abrir exportação → escolher formato habilitado → baixar. | GPX depende de rota exportável. O original depende de arquivo de origem. |

## E. Entrada de registro

**Registrar atividade feita** comunica o objetivo do formulário. **Gravar com GPS** abre o gravador, e a corrida rápida conserva seu atalho com início direto. **Importar arquivo** leva à seleção e análise. Os quatro caminhos ficam acessíveis pela barra atual de Atividades, inclusive no mobile.

## F. Formulário manual e edição

Cadastro e edição usam Identificação, Resultado e Complementos. O título fica com modalidade e data. O painel dinâmico existente continua mostrando distância e duração na corrida e exercícios, séries, repetições e cargas na musculação. Rota, esforço, equipamento, privacidade e demais campos conservam a exibição e os requisitos do modelo. O recibo manual inclui nome, modalidade, data e visibilidade, com ação que abre o detalhe completo. O navegador verificou edição de duração e observações de um registro com rota, persistência da rota e cancelamento.

## G. Histórico, filtros e seleção

Busca e modalidade ficam na entrada do Histórico, com período no painel de filtros. Cada filtro aplicado tem indicação e remoção individual. A contagem e a ação **Limpar filtros** funcionam também para filtros adicionais. No celular a partir de 360 px, datas e limites ficam lado a lado. O vazio por combinação de filtros orienta a ajustar a busca. No primeiro uso, o convite é registrar uma atividade. O modo em lote continua dedicado à seleção e suas ações, com saída explícita e retorno ao histórico.

## H. Prévia e detalhe completo

A prévia conserva identificação e métricas do registro, com ações de detalhe, edição, compartilhamento e exportação. Detalhe V3 reutiliza a mesma identificação de origem e mostra a seção de contexto quando há dados. Mapas, séries, parciais e análises continuam dependentes de dados disponíveis. A ordem de ações e a camada do menu Exportar permanecem as do componente existente.

## I. Planejado × realizado

O contexto mostra o treino associado, a data planejada armazenada e a data real em linhas próprias. Na execução de sessão, a origem e o nome do treino vêm da sessão concluída, inclusive para ocorrências editadas. Quando a atividade pertence ao usuário e o cronograma também está sob seu acesso de proprietário, há um link para a lista do cronograma na data gravada. Participantes compartilhados ficam sem essa data de planejamento e sem o atalho. A comparação avançada mantém as colunas originais e omite ritmo ou velocidade ausentes. A integração nativa cobre atividade gerada pela execução. O navegador verificou resultado de musculação registrado com vínculo e destino do atalho.

## J. GPS Web e recuperação

O gravador identifica **Aguardando localização**, **Gravando** e **Gravação pausada**. Precisão e conectividade aparecem como indicadores independentes. A revisão preenche o campo numérico com um valor que o navegador aceita em qualquer idioma. Antes, o separador decimal formatado em PT-BR esvaziava esse campo e o servidor recebia distância zero. O teste usa posições fictícias, perde a conexão durante a atividade, mantém pontos em IndexedDB, reencontra o envio pendente e exercita autenticação e repetição da requisição. Persistência local, renovação de sessão e proteção contra duplicidade seguem as rotinas existentes. A cobertura em navegador emulado tem os limites descritos na seção R.

## K. Importação e exportação

A página indica a sequência selecionar, revisar e confirmar. A análise e o sucesso têm anúncio acessível. O sucesso mantém acesso à atividade importada. A importação aceita FIT, TCX e GPX conforme o [contrato de intercâmbio](../ACTIVITY_IMPORT_EXPORT.md). A exportação usa os formatos existentes e explica o requisito de percurso para GPX. O percurso de navegador enviou TCX válido, rejeitou GPX inválido e confirmou que possível duplicata exige decisão explícita. Validou download JSON e conferiu a ausência de opção GPX quando o registro está sem rota.

## L. Compartilhamento e privacidade

A ação Compartilhar abre o compositor existente. A orientação pede uma revisão do formato e dos dados visíveis. O estado de exportação é anunciado na interface. Story, retrato, quadrado, compacto, remoção de elementos da prévia e recorte configurado da rota continuam nos componentes existentes. O teste abriu a prévia de atividade privada e conferiu a data desmarcada por padrão. A suíte complementar validou a arquitetura de exportação visual em modos padrão e compacto.

## M. Desktop, tablet e mobile

O Histórico usa o mesmo eixo de largura do restante da página. A prévia pode ficar ao lado da lista em desktop e passa a uma visualização própria em mobile. A matriz foi executada em Chromium em 320 × 720, 360 × 800, 390 × 844, 430 × 932, 768 × 1024, 1366 × 768, 1600 × 900 e 1920 × 1080. A checagem de geometria procurou rolagem horizontal global. A suíte de salvamento móvel também conferiu a visibilidade da ação em quatro larguras.

## N. Acessibilidade e i18n

Rótulos de grupos, chips, estados do GPS e mensagens acrescentadas usam PT-BR e EN. Os campos numéricos preservam o valor em ambos os idiomas. O navegador verificou foco após salvar e Escape com retorno ao acionador de filtros. A confirmação de salvamento e as etapas de importação são regiões de estado. A matriz visual inclui claro e escuro nos dois idiomas. Uma revisão completa com leitor de tela permanece pendente.

## O. Capturas e comparação

As imagens ficam em `/srv/storage/usuarios/Bruno/Arquivos/StrideBR/StrideBRDocs/UX - Rodada 3`. São 113 pares com os mesmos dados, idiomas, temas e dimensões nos diretórios `antes` e `depois`. A matriz inclui Histórico, formulários de corrida e musculação, complementos, edição, filtros, busca vazia, prévia, detalhe, GPS inicial, em pausa e pendente, importação, compartilhamento, exportação e contraste. `percursos-qa` guarda capturas adicionais de confirmação manual, análise de importação, compartilhamento e GPS. Essas capturas registram os percursos com gravação e importação de dados sintéticos próprios do teste, sem par de baseline.

## P. Testes e gates

| Verificação | Resultado |
| --- | --- |
| `git diff --check` e `composer validate --strict` | **PASS** no baseline e na entrega. |
| Integração nativa em PostgreSQL descartável | **PASS** · 42 suítes, 1.667 asserções no baseline e 1.671 na entrega, com zero falhas. Inclui atividades, GPS, compartilhamento, execução V2, planejado/realizado e consistência. |
| Gate estático | **FAIL herdada** · a regra de raios rejeita `ui-refresh.css:12px`. A mesma linha apareceu no baseline. |
| Gate oficial `test_all.sh` | **FAIL herdada** na etapa estática. O checkout local está sem o bit de execução dos scripts, embora o Git registre modo `100755`. O comando foi executado em uma cópia de QA com esse modo. A etapa Docker ficou **NOT VERIFIED**. O gate parou antes dela e a consulta ao socket confirmou acesso negado. |
| Layout Standard V1 e Rodada 2 | **PASS** em Chromium. |
| Rodada 1 completa | **FAIL herdada** · o teste de Perfil aguarda o link de preferências em `.profile-primary-action`. A falha já consta no relatório da Rodada 2. |
| Cobertura i18n estática isolada | **FAIL herdada** · confirmação de cópia na página de apoio, com saída idêntica antes e depois. |
| Product UX, salvamento mobile, paridade de editor, histórico/detalhe, edit bridge e contexto esportivo | **PASS** · respectivamente 27, 96, 89, 55, 6 e 26 asserções. |
| Activity Detail V3 e compartilhamento V2 estáticos | **PASS** · 44 e 32 asserções. |
| Activity Mobile Density V1 | **NOT VERIFIED** · seu fixture depende do Docker. A matriz própria da rodada e a suíte de salvamento móvel usam a infraestrutura nativa de QA. |
| GPS robustness, compartilhamento e PWA | **PASS** · respectivamente 14, 89 e 12 asserções. GPS validado em ambiente simulado. |
| Intercâmbio de atividades | **PASS** · importação em lote, filtros preservados, exportação, duplicatas, análise do TCX e navegação por teclado em PT-BR/EN. |
| Atividades e registro · Rodada 3 | **PASS** em Chromium local com fixture descartável. Inclui confirmação, filtros, edição e cancelamento, detalhe, compartilhamento, exportação, importação, envio GPS pós-autenticação e histórico vazio. |

Os registros de teste sem credenciais ficam junto das evidências. A verificação estrutural do recibo e o fixture de origem Android passaram a refletir o novo comportamento e as fontes canônicas.

## Q. Arquivos, diff e migrations

| Área | Arquivos |
| --- | --- |
| Telas | `public/user/{atividades,editatividade,gravar-atividade,importar-exportar}.php` |
| Comportamento e estilo | `public/assets/js/{atividades,activity-detail-v3,activity-exchange,gps-recorder}.js`, `public/assets/css/{atividades,ui-refresh}.css` |
| Contexto Web e traduções | `src/function/atividade_presenter.php`, `src/i18n/{pt-BR,en}.php` |
| Navegador e contratos | `scripts/tests/browser_ux_activities_round3.py`, `fixture_ux_activities_round3.php`, `browser_activity_history_detail.py`, `test_manual_strength_ui_static.php`, `test_pacer_activity_density_polish_static.php`, `test_workout_session.php` no mesmo diretório |
| Documentação | `docs/ux/UX_EVOLUTION_ROADMAP_2026_2027.md` e este relatório |

O arquivo `DIFF_STAT.txt` nas evidências registra o delta contra o estado encontrado ao iniciar a rodada. Nenhuma migration, mudança de contrato Mobile, alteração em Android/Teams ou operação sobre o banco de produção. Nenhum commit, push ou deploy.

## R. Decisões e pendências

A entrega reaproveita os formulários por modalidade, Activity Detail V3, o compositor de compartilhamento e a recuperação do gravador. As alternativas de criar um assistente obrigatório de registro, uma classificação de origem baseada em existência de rota ou uma nova engine de importação foram descartadas. Origem usa provedor e metadados reais. O Histórico exibe **GPS** para registros antigos sem indicação de cliente.

- **Implementado e validado em navegador.** Registro de corrida e força, recibo e detalhe, filtros e seleção múltipla, edição, consulta a planejamento próprio, importação e exportação compatível, compartilhamento e cenários de GPS descritos acima.
- **Validado em integração nativa.** As 42 suítes contra banco novo, incluindo execução planejada, compatibilidade de atividade e compartilhamento.
- **Não verificado em dispositivo físico.** Teclado virtual, comportamento com tela bloqueada, retomada de PWA pelo sistema, pausa prolongada do navegador e teste de campo com localização real. Também ficam pendentes auditoria completa com leitor de tela, teste em WebKit e pesquisa de compreensão com pessoas novas.
- **Cobertura complementar pendente.** O percurso dedicado conferiu rota por importação e GPS. Desenho manual da rota, todas as combinações de recorte para compartilhamento e todos os formatos de arquivo em navegador seguem cobertos apenas quando exercitados pelas suítes de componente e integração.
- **Falhas herdadas.** Raio CSS no gate estático, teste de Perfil da Rodada 1 e cobertura i18n da página de apoio. Execução Docker indisponível.
- **Falhas novas.** Nenhuma confirmada nas verificações concluídas.
- **Rodadas seguintes.** Home, Biblioteca e Progresso permanecem na Rodada 4. Verificação global de acessibilidade, ergonomia de teclado e pesquisa de compreensão permanecem no trabalho de qualidade visual e acessibilidade. A Rodada 4 permanece planejada.

## Revalidação no fechamento das Rodadas 1–3

O gate estático e a cobertura i18n agora passam. O raio do cartão de Apoio usa o token do design system. Os chips de filtro declaram a geometria prevista para pills, e o estilo da nota de compartilhamento fica na folha do compositor. A suíte da Rodada 3 e a integração nativa passaram novamente, com 42 suítes e 1.671 asserções. Perfil → Preferências também passou com o rewrite de QA. A validação física e a etapa Docker continuam pendentes. Os resultados originais acima ficam como histórico. Consulte o [fechamento de QA](UX_ROUNDS_1_3_CLOSURE_REPORT.md).

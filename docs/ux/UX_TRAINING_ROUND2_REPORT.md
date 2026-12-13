# StrideBR Core/Web · UX Evolution · Rodada 2

**PARTIAL VALIDATION — EXPLICIT PENDING ITEMS**

A Rodada 2 está implementada no working tree real de `/srv/http/stridebr`. O patch inicial foi preparado quando o mount estava somente para leitura e aplicado depois que o acesso de escrita voltou. A implementação inclui os ajustes encontrados nos testes de navegador. O servidor de QA rodou em loopback com PostgreSQL descartável e dados fictícios.

## A. Baseline e working tree

| Item | Estado observado |
| --- | --- |
| Caminho solicitado | `/srv/http/stridebr` |
| Caminho resolvido | `/srv/storage/usuarios/Bruno/projetos/stridebr` |
| Branch | `main` |
| HEAD | `ec9a0d094d9b8d21708248dec9f78ecd0be047a4` |
| Alterações iniciais | 44 arquivos rastreados modificados, 245 inserções e 142 remoções. Dois arquivos não rastreados do Layout Standard V1. |
| Rodada 1 | HEAD contém o commit da rodada. Os atalhos de planejamento, o menu Criar, a navegação contextual e a suíte dedicada continuam no working tree. |
| Conferência final | `git diff --check` do working tree real passou. O patch incremental preserva as alterações anteriores. |

O ZIP citado não foi usado. A implementação é incremental sobre o conteúdo local mais recente, incluindo as modificações não commitadas do Layout Standard V1.

## B. Layout Standard V1

`docs/ux/LAYOUT_STANDARD_V1.md` e `scripts/tests/browser_layout_standard_v1.py` estão presentes como arquivos não rastreados. A implementação efetiva no código usa `layout-frame layout-expanded` para Cronogramas e Agenda, `layout-frame layout-standard` para Biblioteca e editores e `layout-context` para a navegação compartilhada. O CSS declara a largura comum de 1440 px e as margens móveis de 16 px. A suíte existente testa as dez dimensões solicitadas. As classes e os tokens de largura foram preservados. A suíte Layout Standard V1 passou antes e depois no Chromium, incluindo os dois temas, PT-BR/EN e as dez dimensões.

## C. Percursos originais

Os passos contam as ações principais e indicam a faixa quando o fluxo depende do estado. O mapa usa os pontos de entrada, formulários e handlers do baseline. A rodada confirmou telas e interações do baseline em QA, incluindo planejamento, agenda, biblioteca, editor, preview, escopo e reagendamento.

| Percurso | Entrada e passos originais | Decisões e campos | Ambiguidade, contexto e celular |
| --- | --- | --- | --- |
| Criar para amanhã | Home ou Criar → Planejar treino → preencher formulário → salvar. Três ações principais após acessar Home. | Nome e data no formulário rápido. Horários iniciais preenchidos com 18:00–19:00. Modalidade automática, origem salva, complementos e exercícios disponíveis. | Data inicial é hoje. O cronograma vem da área atual, em campo oculto. Sem cronograma, o pedido de criar treino não retomava ao criar a primeira rotina. No celular, a criação usa o menu global e abre uma folha. |
| Criar treino recorrente | Cronogramas → Adicionar treino → escolher repetição semanal → salvar. Quatro ações principais. | Nome, data e horários. Fim da repetição opcional. O formulário expõe a data final após escolher semanal. | O significado de deixar a data final vazia fica separado da escolha. O rascunho preserva os campos na ida ao editor de exercícios. |
| Criar reutilizável | Biblioteca → Criar treino reutilizável → preencher → salvar → reencontrar cartão → Editar exercícios. Cinco ações principais. | Nome obrigatório. Modalidade, código, foco e descrição opcionais. | A primeira gravação volta para a lista. O editor canônico já aceita o identificador do treino salvo e um destino de retorno. |
| Agendar treino salvo | Biblioteca → Agendar treino salvo → escolher fonte → informar quando → salvar. Quatro ações principais. | Treino salvo, data e horários. O cronograma aparece fora do formulário e é enviado por campo oculto. | O cartão oferece editar detalhes e exercícios. O cabeçalho abre um formulário genérico. A confirmação anterior é um toast, geralmente sem deslocar o período exibido. |
| Editar ocorrência | Calendário → preview → Editar → alterar → salvar → escolher escopo quando necessário. Quatro ou cinco ações. | Campos existentes do treino, com escolha de somente esta, esta e próximas ou todas quando a origem é recorrente. | Os campos gerais, temporais e de complemento competem visualmente. O diálogo de escopo traz explicações genéricas, com retorno ao planejamento. |
| Reagendar ocorrência | Mês → menu do treino, ou preview → Mais → Reagendar → informar data/horário → confirmar. Três a cinco ações. | Nova data e horário planejados, com escopo quando recorrente. A opção inicial é somente esta. | O formulário já conhece a data planejada e a original. No celular, chegar ao cartão depende da visualização e da rolagem interna. |
| Executar | Home ou cartão → preview → iniciar. Duas ações após localizar o treino. | Identificação da ocorrência e possibilidade de sessão, de acordo com o estado e as capacidades. | O controle global permite reabrir a sessão. O preview não distinguia claramente a ocorrência já em andamento. |
| Finalizar | Sessão ativa → informar resultados → finalizar → conferir tempos reais → confirmar. Quatro ações, além dos lançamentos por série. | Campos realizados conforme a prescrição. Intensidade, sensação e observações opcionais. Início e fim reais são revisáveis. | O resumo informa a criação da atividade. O vínculo com o cronograma existe na sessão mas não aparece na confirmação. |
| Consultar resultado | Resumo → Ver atividade, ou Histórico → atividade. Uma ou duas ações. | Identidade do registro gerado. | O preview realizado usa dados reais quando disponíveis. Faltava um acesso primário à atividade nesse preview. |

## D. Cronogramas

A implementação mantém o seletor como contexto da rotina, o seletor Semana/Mês/Lista como controle de visualização e Adicionar treino como ação principal. Novo cronograma fica secundário quando há uma rotina. As ações de compartilhamento, importação, exportação, impressão, privacidade e exclusão continuam no menu. Em tela estreita, as três visualizações ocupam uma linha e as ações ficam juntas. O zoom conserva seus controles e sua preferência.

Identificação e modalidade vêm primeiro no editor. Dia, início, fim e vigência ficam em Quando. Código, foco, rota, Pacer e descrição ficam em Mais detalhes. O fluxo de criação continua usando o rascunho do editor de exercícios, agora com uma ação explícita para adicionar exercícios antes de agendar.

Semana, Mês e Lista conservam os renderizadores e navegação temporal atuais. O link pós-agendamento abre o mês da data escolhida e realça a ocorrência, com preservação da preferência de visualização ao abrir esse link. Semana, Mês e Lista passaram no percurso funcional e na matriz sem overflow global. Títulos longos e calendários excepcionalmente densos ainda merecem validação com uma amostra maior.

## E. Agenda

A implementação mantém `Agenda mensal` como título quando há um cronograma filtrado. A escolha fica explícita no filtro e o atalho do cronograma selecionado permanece. No calendário desktop, o dia pode abrir o formulário de treino pessoal com a data preenchida. No celular, a lista do dia divulga o cronograma de origem junto do estado quando o usuário pode ver o acompanhamento. Treinos recebidos mostram a ação de início na lista móvel para o atleta quando a flag de sessões está ativa.

A Agenda conserva o agendamento pessoal por data e sua relação com o plano. A rodada preserva o escopo da Agenda e deixa fora novos tipos de compromisso. Criar a partir de um dia vazio na lista móvel continua dependente do formulário do cabeçalho.

## F. Biblioteca e agendamento

A ação geral abre a seleção de treinos salvos. Agendar no cartão leva o identificador já selecionado. A seleção é resolvida apenas entre os modelos carregados para o usuário, e o backend continua autorizando usuário, cronograma e treino. A ação de editar a prescrição fica no cartão e no editor do treino salvo. Se a pessoa precisa criar o primeiro cronograma, o formulário preserva a intenção de agendamento ao terminar.

O formulário permite confirmar o cronograma que vai receber o treino. A confirmação persistente mostra treino, data, hora e cronograma com link para o mês correspondente. Falha ao atualizar a visualização atual não apaga a confirmação de gravação.

O formulário bloqueia envios simultâneos e reutiliza a chave de idempotência existente quando o envio é repetido após uma resposta inconclusiva enquanto o formulário continua aberto. Em caso de status incerto, orienta a conferir o calendário. Reabrir um formulário depois de fechar ou recarregar a página ainda inicia uma nova operação. Esse limite precisa entrar na validação de recuperação de conexão.

Criar um treino reutilizável oferece Salvar e adicionar exercícios e Salvar treino. O primeiro caminho usa a gravação atual para abrir o editor com o ID retornado, com volta à Biblioteca.

## G. Workout Builder

A implementação explicita a seção de prescrição no editor do exercício. Os membros de superset e circuito ganham separação visual do cabeçalho com rounds e descansos. Os rótulos do menu de ações acompanham o nome do exercício. Adicionar minissérie tem nome acessível, e mover para cima e para baixo continua disponível no menu.

Foram preservados os renderizadores e contratos de séries, tempo, distância, carga, repetições, AMRAP, intervalos, cluster, drop set, circuitos e supersets. O percurso de navegador verificou abrir o editor ao criar um treino reutilizável e conferiu musculação e tempo/distância na prescrição. A reordenação de grupos em cada largura fica como validação adicional.

## H. Recorrência e reagendamento

O diálogo de escopo informa a data do treino a partir do qual a edição foi aberta. O reagendamento informa a data planejada atual antes de pedir a nova. A alternativa mais restrita permanece padrão. Treino de dia único segue sem escolha desnecessária de escopo. Os contratos de ocorrência, remarcação, exceção, histórico e divisão de séries ficam nos serviços existentes. A suíte de navegador passou nos casos de mudança individual, edição futura e verificação da data original após reagendar.

## I. Planejado e realizado

O preview identifica a sessão ativa pelo ID da origem e pela data original da ocorrência. Nesse caso, Continuar treino reabre a sessão, usando o mesmo armazenamento e sem iniciar outra. Um preview realizado com registro vinculado oferece Ver atividade. O resumo da sessão usa o nome do cronograma que já vem nos dados da sessão quando disponível.

O patch não promove datas ou métricas de planejamento para resultados. No Chromium, a suíte verificou a ausência de registro antes da execução, lançou uma carga real, concluiu em data diferente da planejada, abriu a atividade pelo link e confirmou as datas após editar o treino concluído. Com a flag de sessões desativada, o preview oculta ações de início e registro rápido, e a rota de sessão responde com indisponibilidade.

## J. Treinador

A Agenda continua exigindo o vínculo aceito e a permissão de calendário para abrir a agenda de outra pessoa. As ações de inclusão diária e início no celular continuam limitadas ao próprio atleta. A exibição do acompanhamento usa a permissão existente de atividades. O navegador verificou a prescrição recebida e a agenda do treinador autorizado. O fixture vincula treinador e atleta com acesso ao cronograma e sem acesso aos dados de atividades. A visão do treinador não oferece ações reservadas ao atleta. Nenhum contrato do Teams mudou.

## K. Web Mobile

A implementação mantém as margens exteriores do Layout Standard V1, a rolagem interna do calendário e a preferência existente de visualização. Organiza os horários lado a lado quando há espaço. A folha de criação acompanha a área visível informada por `visualViewport`, com redução da altura e ajuste de base durante teclado virtual. A matriz de 320, 360, 375, 390, 430 e 768 px passou para geometria e ausência de overflow global. Em 320–430 px, o Chromium emulou a área visível reduzida a 460 px e confirmou acesso ao botão de salvar, contenção de Tab e retorno de foco ao cancelar. Validação de teclado nativo, áreas seguras e toque em aparelho físico continua pendente.

## L. Desktop e tablet

A implementação reutiliza os eixos e a expansão existentes. A suíte de geometria passou em 768, 1024, 1366, 1600 e 1920 px, incluindo o eixo comum de 80 px e a área expandida de aproximadamente 1552 px em 1600.

## M. Acessibilidade e i18n

A folha de criação tem retorno de foco, tratamento de Tab e Escape, alerta para erro e região de status para confirmação. O seletor de cronograma tem rótulo explícito. O modal da Biblioteca devolve o foco ao botão que o abriu. A data selecionada tem nome acessível no calendário e o escopo da edição informa o dia. A comparação estática confirmou 22 pares PT-BR/EN com parâmetros correspondentes. O Chromium verificou os dois temas, PT-BR/EN, Escape, Tab e retorno de foco nos caminhos cobertos. Auditoria abrangente de contraste e navegação com leitor de tela ainda está pendente.

As decisões de hierarquia, divulgação progressiva e feedback se apoiam nas referências de interface. [Nielsen Norman Group](https://www.nngroup.com/articles/ten-usability-heuristics/) · [Material Design 3](https://m3.material.io/components/toolbars/guidelines) · [Apple HIG](https://developer.apple.com/design/human-interface-guidelines/buttons) · [GOV.UK Design System](https://design-system.service.gov.uk/components/details/) · [WCAG 2.2](https://www.w3.org/TR/WCAG22/)

## N. Screenshots antes e depois

Capturas em `/srv/storage/usuarios/Bruno/Arquivos/StrideBR/StrideBRDocs/UX - Rodada 2`, com dados fictícios. Semana, Mês, Lista, Agenda e Biblioteca foram pareados em 390 × 844 e 1600 × 900, em claro/escuro e PT-BR/EN. A matriz completa de larguras também rodou no navegador. A série soma 56 pares e inclui Biblioteca vazia, criação, edição, editor de exercícios, preview, escopo e reagendamento. Sessão ativa e finalização foram comparadas com os mesmos dados e horário fixado no navegador. A pasta `execucao-qa` reúne três capturas da execução, finalização e resultado de uma sessão da suíte funcional. `calendar-mobile` contém as capturas da regressão Calendar Mobile/PWA.

## O. Testes e gates

| Verificação | Baseline | Depois |
| --- | --- | --- |
| `git diff --check`, aplicação e sintaxe PHP/JS | PASS | PASS |
| `composer validate --strict` | PASS | PASS |
| Integração nativa com PostgreSQL 16 descartável, `scripts/tests/run.php` | PASS, 42 suítes e 1667 asserções | PASS, 42 suítes e 1667 asserções |
| Workout Builder, execução, preview, treinamento, biblioteca, Coach Workspace e atividade planejada/realizada | PASS nos checks direcionados e na integração | PASS nos checks direcionados e na integração |
| Layout Standard V1 no Chromium | PASS em PT-BR/EN | PASS em PT-BR/EN, ambos os temas, dez dimensões |
| Round 2, flags ligadas e desligadas | Não se aplica ao baseline | PASS nas duas configurações |
| Calendar Mobile/PWA e componente de execução | PASS Calendar Mobile/PWA, 63 checks | PASS Calendar Mobile/PWA, 63 checks. PASS componente de execução, 26 asserções. |
| Navegação Round 1 em Treinos e agendamento | Fluxo existente no baseline | PASS no percurso direcionado |
| Suíte completa de navegação da Round 1 | FAIL, acesso a Preferências a partir do perfil no móvel | FAIL no mesmo ponto |
| `scripts/test_static.sh` | FAIL em `test_radius_system_static.php`, `ui-refresh.css:12px` | FAIL no mesmo ponto |
| Cobertura i18n do repositório, executada separadamente | FAIL na confirmação de cópia da página de apoio | FAIL no mesmo ponto |
| Product UX estático, executado separadamente | FAIL em nove asserções de Progresso e Comparar atividades | FAIL nas mesmas nove asserções |
| Gate oficial `scripts/test_all.sh` com `stridebr_alpha_integration_test` | Etapa estática falha no raio | FAIL na mesma etapa em cópia de QA com modo executável do Git. Docker indisponível para esta sessão. |
| Teclado virtual emulado e retorno de foco | Não medido nessa rodada | PASS em cinco larguras de 320–430 px |
| Validação com teclado nativo, leitor de tela e aparelho físico | NOT VERIFIED | NOT VERIFIED |

A suíte de integração nativa reproduziu migrations em bancos descartáveis e executou Persistent Login V1, Workout Preview Stability V1 e Shared Activity V1. As três suítes passaram com as extensões PHP de QA e a configuração correta dos subprocessos. Os erros vistos no primeiro ambiente não se repetiram nessa configuração. Nenhuma suite foi retocada para transformar falha conhecida em PASS.

A suíte de navegador da Rodada 2 cobriu cronograma vazio, treino para amanhã, recorrência, treino reutilizável, agendamento geral e por cartão, repetição do envio, cancelamento, edição de ocorrência individual e futura, reagendamento, sessão planejada, registro real, Histórico, edição preservando o registro, Semana/Mês/Lista, Agenda, treinador e flags. Os percursos incluíram execução de musculação e agendamento e prévia de treino baseado em tempo/distância. O teste de componente também verificou a entrada de tempo e distância na sessão.

## P. Arquivos alterados na Rodada 2

| Área | Arquivos |
| --- | --- |
| Planejamento | `public/user/cronogramatreinos.php`, `public/user/agenda-mensal.php`, `public/assets/js/cronogramas.js`, `public/assets/js/agenda-mensal.js` |
| Biblioteca | `public/user/biblioteca.php`, `public/assets/js/library.js` |
| Builder e sessão | `src/layout/workout_builder.php`, `public/assets/js/workout-builder.js`, `public/assets/js/workout-session.js` |
| Estilo e idiomas | `public/assets/css/cronogramas.css`, `public/assets/css/ui-refresh.css`, `src/i18n/pt-BR.php`, `src/i18n/en.php` |
| QA e documentação | `scripts/tests/browser_ux_training_round2.py`, `scripts/tests/fixture_ux_navigation_round1.php`, `docs/ux/UX_TRAINING_ROUND2_REPORT.md`, `docs/ux/UX_EVOLUTION_ROADMAP_2026_2027.md` |

O diff stat incremental acompanha as evidências e exclui as alterações preexistentes do Layout Standard V1.

## Q. Migrations e compatibilidade

Nenhuma migration da Rodada 2. A implementação reutiliza as rotas web e os serviços canônicos existentes. Flags e dados foram modificados somente no PostgreSQL descartável. Nenhum commit, push, deploy ou alteração de `.env`, Android ou Teams foi realizado.

## R. Roadmap e próximos passos

O roadmap registra **IMPLEMENTADO**. A validação permanece parcial devido às falhas herdadas da suíte estática e da navegação completa, à ausência de validação em aparelho físico e à cobertura adicional de acessibilidade e estados densos.

A rodada manteve três destinos de planejamento, os serviços atuais e o Workout Builder canônico. Foram descartados um assistente para perguntar a intenção quando a origem já a indica e um novo objeto para ligar ocorrências e modelos. Ainda cabe validar recuperação de conexão depois de recarregar um formulário com envio inconclusivo.

A Rodada 3 permanece planejada. Registro manual, GPS, importação, filtros, edição e análise do Histórico seguem no escopo dela.

## Revalidação no fechamento das Rodadas 1–3

A regressão de navegador da Rodada 2 e o Layout Standard V1 passaram novamente. O gate estático passou com o raio de Apoio corrigido, e a cobertura i18n passou após localizar a cópia. O percurso de Perfil da Rodada 1 também passou com o rewrite de QA. As falhas isoladas de Progresso/Comparação mantiveram a mesma saída. O [fechamento de QA](UX_ROUNDS_1_3_CLOSURE_REPORT.md) registra os resultados atuais e a etapa Docker pendente. A tabela acima preserva o resultado histórico da entrega.

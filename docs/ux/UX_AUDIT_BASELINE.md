# Rodada 1 · Auditoria, mudanças e validação

## A. Working tree e método

Checkout solicitado em `/srv/http/stridebr`, resolvido em `/srv/storage/usuarios/Bruno/projetos/stridebr`. Branch `main`. Linha de base `b33adc33228739bbc15e197357f6e24be162abb8`, sem mudanças rastreadas ou arquivos novos em `git status --short`. `git diff --check` e `git diff --stat` iniciais sem saída.

A auditoria combinou rotas, templates, catálogos PT/EN, scripts e CSS reais com browser autenticado em banco descartável. As capturas mostram o estado efetivamente disponível ao perfil sintético. O escopo da rodada foi navegação e descoberta no Core/Web.

## B. Mapa original

**Desktop.** Início, Treinos (Cronogramas, Agenda, Biblioteca, Treinador), Atividades, Progresso, Ferramentas (Pacer, Rotas, Zonas, ferramentas rápidas) e Eventos. Logado, há notificações, botão `+` e menu do avatar com conta, Pessoas e recursos.

**Mobile.** Início, Treinos, Atividades, Progresso e Perfil na barra inferior. Em largura de celular, o cabeçalho logado usa o menu global e oculta `+` e o dropdown principal. A ferramenta rápida flutua acima da barra. O treino ativo aparece condicionalmente com ação de retomar. Em 768 px os controles disponíveis podem diferir do celular de 390 px, conforme os breakpoints do shell.

| Destino original · caminho | Entrada desktop / mobile | Público, tarefa principal e retorno | Ativo, dependência e duplicidade |
|---|---|---|---|
| Início · `/home.php` | Principal / barra | Logado. Ler contexto do dia, registrar ou iniciar a próxima tarefa. Marca leva à Home. | Item ativo exato. Marca e menu também levam à Home. |
| Cronogramas · `/user/cronogramatreinos.php` | Treinos / barra Treinos | Organizar rotina, escolher cronograma, adicionar treino e inspecionar Semana, Mês ou Lista. Liga à Agenda e Biblioteca. | Treinos ativo. Agenda contextual depende de `monthly_calendar.enabled`. |
| Agenda · `/user/agenda-mensal.php` | Treinos / via Cronogramas | Ver recorrências, compromissos, recebidos e datas específicas no calendário. Pode agendar pessoalmente. Retorno ao cronograma selecionado quando aplicável. | Flag de calendário mensal. Vista de atleta por terceiro depende de autorização do treinador. |
| Biblioteca · `/user/biblioteca.php` | Treinos / botão em Cronogramas | Buscar e criar treinos reutilizáveis e exercícios. Editar treino ou gerenciar exercícios. Uso de um salvo ocorre no planejador. | Treinos ativo. Abas por tipo. Sem navegação contextual equivalente ao Cronograma. |
| Treinador · `/user/treinador.php` | Treinos e Pessoas / Pessoas | Como atleta, consultar vínculos e treinos recebidos. Como treinador, gerenciar atletas e planejar. Retorna a Treinos e Agenda. | `trainer.enabled`; modo e permissões condicionam ações. Origem dupla intencional. Mobile não marcava Treinos nesta tela. |
| Atividades · `/user/atividades.php` | Principal, Home e Criar / barra e Home | Registrar manualmente, abrir Histórico, pesquisar, detalhar. Abre GPS e Importar/Exportar. Detalhe retorna à lista. | Ativo. Entrada de criação duplica a opção contextual para acesso rápido. |
| GPS · `/user/gravar-atividade.php` | Criar, Home, Atividades / Home e Atividades | Selecionar modalidade, iniciar gravação. Requer geolocalização para gravar. Voltar para Atividades. | Área Atividades. A ação rápida de corrida é separada. |
| Importar/Exportar · `/user/importar-exportar.php` | Atividades / Atividades | Importar arquivo ou baixar atividade. Modal retorna ao Histórico e há página direta com retorno. | Ativo mobile, associação ausente no header desktop na página direta. |
| Progresso e Metas · `/user/progresso.php`, `/user/metas.php` | Progresso e navegação contextual / barra e navegação contextual | Interpretar dados por modalidade e período, consultar marcas, gerir metas. Comparação também parte de Atividades. | Grupo Progresso. Disponibilidade de certos dados depende do esporte, período e histórico. |
| Pacer · `/user/pacer.php` | Ferramentas / links contextuais | Montar estratégia de ritmo. Link para Treinos. | Header desktop ativo em Ferramentas. Sem entrada direta equivalente no menu mobile. |
| Rotas · `/user/rotas.php` | Ferramentas / links contextuais | Criar rota a partir de atividade com percurso. Retorno e alternativas pela seleção de GPS. | Header desktop ativo em Ferramentas. No mobile, não havia entrada direta no menu global. |
| Zonas · `/user/zonas.php` | Ferramentas / detalhes de atividade | Configurar faixas para análise. Pode retornar ao detalhe de origem. | Header desktop ativo em Ferramentas. Sem entrada direta equivalente no mobile. |
| Ferramentas rápidas · `/user/ferramentastreino.php` | Ferramentas / Menu e acionador flutuante | Abrir timer, cronômetro ou séries. Acionador flutuante volta à tela de origem. | O menu mobile apresentava a página rápida sob o nome genérico Ferramentas. A página não era índice das outras ferramentas. |
| Eventos · `/calendario.php`, `/evento.php` | Principal / menu global | Consultar eventos. Voltar à listagem a partir de um evento. | Desktop da categoria Eventos. Sem tab própria no mobile. |
| Meu perfil e editar · `/user/perfil.php`, `/u/{username}`, `/user/edit-profile.php` | Avatar / barra Perfil | Ver o próprio perfil ou editá-lo. Visibilidade para terceiros depende de regras de privacidade. Sem @, o próprio perfil ainda abre. | Barra só refletia o perfil, com Preferências escondido em reticências. |
| Preferências e Conexões · `/user/settings.php`, `?view=connections` | Avatar / Menu | Modalidades, privacidade e integrações. Abas de configuração e retorno ao perfil. | Abas locais ativas. Disponibilidade dos provedores é individual. |
| Segurança e Equipamentos · `/user/account.php`, `/user/equipamentos.php` | Avatar / Menu via configurações ou link de Equipamentos | Segurança, sessões e dispositivos, ou inventário esportivo. | Aba Segurança existente. Sem continuidade visual da barra Perfil nestes destinos. |
| Onboarding · `/user/onboarding.php` | First-use / first-use | Seis etapas, introdução, esportes, objetivos, experiência, preferências, integrações e fechamento distribuídos no fluxo. Pode pular. Concluir ou pular leva à Home. | Condicional. Sem tab pública dedicada. |
| Pessoas e recursos | Avatar / menu global | Amigos, Treinador, Novidades e, quando habilitado, Equipes. Administração e moderação dependem do papel. | Dupla entrada de Treinador. A existência de uma página não concede acesso. |

## C. Diagnóstico e decisões · antes e depois

| Superfície | Fato observado e gravidade | Princípio e decisão implementada | Hipótese a testar com pessoas |
|---|---|---|---|
| Header e criação | Média. O botão `+` tinha nome acessível, mas o texto visível aparecia só depois de abrir. Algumas ações nomeavam um objeto. | Reconhecimento e verbos de ação. **Criar** aparece junto de `+` em desktop amplo. Planejar treino, Registrar atividade, Gravar com GPS e Novo cronograma mantêm seus destinos. | Os verbos reduzem cliques em Biblioteca quando a pessoa quer marcar uma data. |
| Cronogramas, Agenda, Biblioteca | Alta. A Home dizia “Ver agenda” para Cronogramas. A Biblioteca ficava fora da subnavegação das demais telas. Havia duas noções de mês. | Correspondência com a tarefa. Nome da Home segue o destino. A subnavegação apresenta Cronogramas, Agenda, Biblioteca e Treinador conforme contexto. As descrições separam rotina selecionada de calendário mensal agregado. Na Biblioteca, o atalho de agendar usa o seletor existente. | Menos trocas entre Agenda e Cronogramas ao escolher data e rotina. |
| Treinador | Média. Dois pontos de entrada e uma barra mobile sem área ativa. | Flexibilidade e estado visível. Acesso por Treinos e Pessoas mantido. Como atleta e Como treinador têm estado semântico. O texto do menu explicita treino recebido e acompanhamento. | Atletas e treinadores vão usar entradas diferentes sem considerar as áreas duplicadas. |
| Mobile | Alta. Criar sumia no celular e Pacer, Rotas e Zonas ficavam fora do menu direto. | Mesma organização em espaços distintos. Criar e Ferramentas passam ao menu existente em celular. Cinco destinos frequentes são mantidos. Ferramentas rápidas e treino ativo conservam seus controles. | Pessoas encontrarão Pacer pelo menu secundário. Medir se a ordem das seções funciona no toque. |
| Perfil e configurações | Média. Preferências ficava sob reticências no perfil e a barra perdia a área ativa em Segurança. | Continuidade. Conta continua levando ao perfil próprio. A partir dele, Preferências aparece ao lado de Editar perfil e as abas agrupam os destinos. O menu móvel expõe Segurança e Conexões. | “Conta” será entendido como porta para perfil e preferências. |
| Foco e retorno | Média. Fechar via backdrop podia deixar foco em elemento oculto. Sair do header por Tab não fechava todo menu. | Controle e liberdade. Escape e backdrop devolvem foco ao acionador. Sair do menu por foco fecha o painel. O destino atual recebe `aria-current` nas superfícies alteradas. | Leitores de tela e teclado físico no mobile ainda precisam de sessão real. |
| Onboarding | Baixa. A Home já era o retorno, mas faltava indicar o primeiro passo no fechamento. | Ajuda no contexto. Uma frase aponta para Criar na Home, sem nova etapa. | A indicação será reconhecida também por quem encontra Criar dentro do menu mobile. |

Decisão de IA. **Planejar** usa Cronogramas, Agenda e Biblioteca. **Executar** parte da próxima sessão ou da gravação. **Registrar** usa Atividades. **Entender** usa Histórico e Progresso. **Gerenciar** começa em Conta. Ferramentas e Pessoas complementam essas tarefas. O modelo canônico, as permissões, a API Mobile e as URLs continuam sendo os existentes. O contexto delegado de um atleta fica fora do atalho para a Biblioteca pessoal na Agenda.

Referências aplicadas à auditoria. [Nielsen Norman Group](https://www.nngroup.com/articles/ten-usability-heuristics/) · [Material e layouts adaptativos](https://developer.android.com/develop/ui/compose/layouts/adaptive/use-window-size-classes) · [Apple HIG · Tab bars](https://developer.apple.com/design/human-interface-guidelines/tab-bars) · [GOV.UK · Buttons](https://design-system.service.gov.uk/components/button/) · [WCAG 2.2](https://www.w3.org/TR/WCAG22/).

## F. Cenários de tarefa

Mínimo estimado em interações de navegação desde Início. Abreviação **D/M** corresponde a desktop e celular, respectivamente. Preenchimento, permissões do navegador e confirmação final ficam fora da contagem.

| Tarefa e destino esperado | Desktop | Celular | D/M | Possível desvio e avaliação |
|---|---|---|---|---|
| 1. Registrar corrida de ontem, chegando ao editor manual | Início → Registrar atividade | Início → Registrar atividade, ou Menu → Criar | 1/1 | Confundir Gravar com GPS com atividade passada. Deep link ao editor tem regressão. A data de ontem deve ser confirmada na tarefa humana. |
| 2. Iniciar GPS de caminhada | Início → Gravar com GPS → modalidade → iniciar | Mesmo caminho, ou Menu → Criar → GPS | 3/3 | Atalho de corrida pode ser confundido com GPS genérico. Teste em aparelho deve observar permissão e primeira ação. |
| 3. Planejar treino de amanhã | Criar → Planejar treino → data | Menu → Planejar treino → data | 3/3 | A interface também permite plano por rotina. O teste técnico abre pelo menu Criar e agenda um treino salvo para o dia seguinte no celular. |
| 4. Criar treino reutilizável | Treinos → Biblioteca → Criar treino reutilizável | Treinos → Biblioteca → Criar treino reutilizável | 3/3 | “Novo treino” podia parecer um agendamento. Regressão abre e fecha o modal. |
| 5. Adicionar treino salvo a um cronograma | Treinos → Biblioteca → Agendar treino salvo → selecionar | Treinos → Biblioteca → Agendar treino salvo → selecionar | 4/4 | Escolher Editar em vez de Agendar. A regressão confirma a seleção e o salvamento no cronograma. |
| 6. Encontrar a atividade mais recente | Atividades → primeira linha do Histórico | Mesmo caminho pela barra inferior | 2/2 | Confundir resumo com linha selecionável. Regressão de Histórico é independente da interpretação da ordem. |
| 7. Ver melhora numa distância | Progresso → Corrida → testes/marcas da distância | Mesmo caminho pela barra | 3/3 | Confundir média do período com melhor tempo da distância. Auditado em código. Compreensão depende de histórico e pesquisa. |
| 8. Encontrar privacidade | Minha conta → Preferências → seção de privacidade | Conta → Preferências → seção de privacidade | 3/3 | Perfil público versus padrão de atividade. Regressão confirma acesso à seção. Validação humana deve identificar o controle correto. |
| 9. Encontrar Pacer | Ferramentas → Pacer | Menu → Pacer | 2/2 | Confundir Pacer com cronômetro flutuante. Regressão desktop abre o Pacer e verifica ativo. Mobile verifica link e rótulo. |
| 10. Encontrar treino do treinador | Treinos → Treinador → Como atleta → treinos recebidos, ou Agenda se o treino tem data | Menu → Pessoas → Treinador → Como atleta, ou Treinos → Agenda | 3/3 | Ir ao modo treinador ou confundir treino próprio e recebido. A regressão existente publicou o treino, encontrou-o na Agenda, concluiu e conferiu o Histórico. |

Percursos de planejamento adicionais. Semana, Mês e Lista partem do cronograma selecionado. A Agenda mensal abre com a visão conjunta e permite filtrar um cronograma. A criação de um treino para data específica pela Agenda e a recorrência em Cronogramas continuam disponíveis. O atalho na Biblioteca abre o seletor de uso, mantendo a seleção da data e do cronograma pelo usuário.

### Protocolo futuro com cinco participantes

Convidar aproximadamente cinco pessoas sem uso prévio. Alternar desktop e celular e usar contas fictícias com atividades, treinos salvos e vínculo QA. Apresentar as dez tarefas em linguagem cotidiana, alternar a ordem entre participantes e evitar citar o nome do menu antes da primeira escolha. Para cada tarefa registrar primeiro clique, sucesso sem ajuda, caminho e desvios, tempo até o destino, momento em que foi necessária ajuda e termos que geraram dúvida. Usar o mesmo critério de sucesso nos dois tamanhos de tela. Registrar bloqueios e observações com consentimento. Revisar padrões recorrentes antes de alterar os destinos da barra ou remodelar os formulários.

## G–J. Mobile, acessibilidade, PT/EN e evidências

A inspeção compara o shell nas larguras 390, 768, 1366 e 1920. A regressão inclui 320, 360, 375, 390 e 430 px, janela curta, temas claro e escuro, nomes em inglês, limites do painel, foco por teclado, fechamento por Escape, estado ativo e links de conta. Janela curta simula área disponível reduzida. Áreas seguras e teclado virtual em dispositivo físico permanecem pendentes. Inspeção de contraste do shell e foco automatizado não certificam WCAG 2.2 AA.

Os catálogos contêm os novos nomes e descrições de navegação. Páginas legadas com outros textos fixos seguem o escopo de i18n das futuras rodadas.

As pastas de evidência `antes/` e `depois/` contêm capturas PNG autenticadas de Home, Cronogramas, Agenda, Biblioteca, Treinador, Atividades, Progresso, Perfil, Preferências, Segurança e menus visíveis, por largura. Cada fase tem 52 PNGs, incluindo a última etapa do onboarding a 390 px. Exemplos para comparar: `390-menu-mobile.png`, `390-biblioteca.png`, `1366-criar.png`, `1366-treinos.png`, `1366-conta.png` e `1920-cronogramas.png`. As capturas foram feitas fora do Git com conta sintética e recursos externos bloqueados. Os temas das capturas de páginas são escuro nas duas larguras menores e claro nas duas maiores.

## K–L. Testes e gates

| Verificação | Resultado |
|---|---|
| `composer validate --strict` | PASS. Composer oficial executado com PHP local e extensão Phar. |
| `git diff --check`, sintaxe PHP e JavaScript | PASS. |
| Navegação autenticada no Firefox | PASS com flags ligadas e desligadas. Layouts desktop, tablet e celular. Teclado, foco, PT/EN, deep link, retorno após login, visibilidade por papel, Biblioteca, agendamento para amanhã, Conta e estado ativo. |
| Regressão existente de navegação e treinador no Firefox | PASS. Perfil próprio com e sem @, acesso de terceiros, ativação e aceite do vínculo, treino prescrito publicado na Agenda, concluído e registrado no Histórico. |
| Criar e contraste em Chrome | PASS. 52 asserções do teste existente de Criar em claro e escuro, com estados normal, hover, foco e aberto. É um teste de componentes, não certificação WCAG. |
| Estáticos pertinentes independentes | PASS nos contratos de navegação, GPS/PWA, onboarding, Pacer, contraste escuro, planejamento, Treinador, consistência visual e consolidação das preferências. |
| `scripts/test_static.sh` | FAIL ao executar por `sh`. O raio literal `12px` em `ui-refresh.css` falha também em `b33adc3`. A suíte i18n executada isoladamente falhou na confirmação de cópia da página de apoio tanto antes quanto depois. |
| Gate oficial `scripts/test_all.sh` | NOT VERIFIED via Compose. Os scripts estão sem permissão de execução e o socket Docker está indisponível para a sessão. A suíte PHP foi executada à parte com PostgreSQL local descartável. |
| Suíte PHP completa e controle em `b33adc3` | FAIL nas duas versões com o mesmo resultado, 39 suítes passaram, 3 falharam e 1.579 asserções. As falhas foram Persistent Login V1 (lock de dispositivo), Workout Preview Stability V1 (preview com guard) e Shared Activity V1 (resposta do endpoint de CSRF). O comparativo foi feito em bancos separados. |

**PARTIAL VALIDATION — EXPLICIT PENDING ITEMS.** O comportamento técnico dos componentes alterados foi demonstrado localmente. Faltam o gate integral verde, teste em dispositivos físicos com teclado virtual e safe areas, leitura assistiva e avaliação da compreensão com pessoas novas.

A regressão principal é `scripts/tests/browser_ux_navigation_round1.py`. Gere o JSON de cenário com `fixture_ux_navigation_round1.php` em banco descartável chamado `stridebr_navigation_test`. A opção `--flags-off` cobre indisponibilidade de Agenda e Treinador. Rode o browser apontando para um servidor local com as rotas Web normais, inclusive `/u/{username}`. O JSON temporário contém acesso sintético da execução. Ele fica fora dos artefatos e do Git.

## M–O. Arquivos e diff

- Shell e contexto. `src/layout/header.php`, `footer.php`, `navigation.php`, `planning_navigation.php` e `settings_workspace.php`.
- Páginas. `public/home.php`, `public/user/cronogramatreinos.php`, `agenda-mensal.php`, `biblioteca.php`, `treinador.php`, `perfil.php` e `onboarding.php`.
- Estilos, comportamento e rótulos. `public/assets/css/ui-refresh.css`, `public/assets/js/scripts.js`, `src/i18n/pt-BR.php` e `src/i18n/en.php`.
- Testes. `scripts/tests/browser_ux_navigation_round1.py`, `fixture_ux_navigation_round1.php` e contratos existentes de navegação desktop, GPS, i18n, Biblioteca, ferramentas e Pacer.
- Documentação. Este relatório e o roadmap de UX. PNGs e arquivo de evidências ficam fora do Git.

Diff incluindo novos arquivos · 26 arquivos, +637 / −98 linhas. Nenhuma migration. Sem commit, push ou deploy.

## P–R. Continuidade e decisões

[Roadmap permanente](UX_EVOLUTION_ROADMAP_2026_2027.md). A Rodada 2 começa pela distinção entre planejar para uma data e criar para reutilizar, seguida pela transição Biblioteca → cronograma e clareza dos estados planejado e realizado. A arquitetura definitiva da barra, o nome Conta e a duplicidade de Treinador devem ser revistos após o primeiro teste humano. Nenhuma migration nesta rodada.

## Revalidação no fechamento das Rodadas 1–3

A falha registrada posteriormente em Perfil → Preferências ocorreu no PHP embutido sem o rewrite de `/u/`. A mesma versão do Perfil passou quando o ambiente nativo reproduziu a regra do Apache. A suíte atual verifica a rota carregada e o nome acessível de Preferências. As regressões Chromium e o percurso dedicado em desktop e mobile passaram. O [fechamento de QA](UX_ROUNDS_1_3_CLOSURE_REPORT.md) reúne as evidências e pendências.

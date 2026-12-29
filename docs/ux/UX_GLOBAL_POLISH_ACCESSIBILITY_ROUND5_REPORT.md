# StrideBR Core/Web · Rodada 5 · Global UX Polish & Accessibility

**IMPLEMENTADO · VALIDAÇÃO PARCIAL**

A rodada encerra a implementação do escopo global de UX 2026/2027. A homologação ainda depende de dispositivos físicos, leitores de tela, pesquisa com pessoas e da execução em Docker. [Padrão global de interface V1](GLOBAL_INTERFACE_STANDARD_V1.md) · [Protocolo de validação](UX_GLOBAL_VALIDATION_PROTOCOL.md)

## Baseline e método

- Checkout real `/srv/http/stridebr`, branch `main`, inicialmente limpo em `a465aab9aecc4975a11a960c509d3622e4656e5c`. A baseline em navegador foi servida de uma cópia desse commit. O candidato foi servido do checkout real, em outra porta, com as mesmas fixtures fictícias.
- QA em servidores PHP de loopback e PostgreSQL descartável fora da configuração da aplicação. Capturas e montagens ficam na pasta de arquivos do Bruno, fora do Git. Tudo que aparece nas imagens veio das contas QA.
- Desenho e verificação orientados por WCAG 2.2 AA. Foco visível, ordem de foco, bypass de blocos, conteúdo sob foco, contraste, dimensões de alvo e mensagens de status guiados pelos critérios aplicáveis. [WCAG 2.2](https://www.w3.org/TR/WCAG22/) · [WAI-ARIA APG, diálogos modais](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/)

## Inventário e decisões

| Superfície ou contrato | Evidência na baseline | Implementação e verificação |
|---|---|---|
| Shell, Home e ferramentas | Cabeçalho precede todas as tarefas na sequência de Tab. Alguns links no texto dependiam da cor e alguns rótulos de estado tinham baixo contraste. Alternância do Timer, cronômetro e séries era visual. | Atalho inicial localizado para o marco principal, links da semana sublinhados, estado do dia com token de texto e ferramentas com `aria-pressed`. Teclado fecha e retorna ao acionador. Barra mobile e alinhamento V1 mantidos. |
| Design system | O mesmo azul era usado como preenchimento e texto sobre superfícies escuras. Branco sobre `#687DB3` mede aproximadamente 4,05:1. Textos auxiliares claros tinham contraste baixo sobre superfícies cinza. | Tokens de preenchimento base/hover e de texto de link por tema. Branco sobre `#52699A` mede cerca de 5,46:1 e sobre o hover `#5B70A4` cerca de 4,87:1. Textos auxiliares usam tokens semânticos revisados. Ajustes específicos em Agenda, Perfil, Home e Comparar. |
| Atividades, Histórico, GPS e prévia | A rota de detalhe completo já usava rolagem natural. A prévia móvel ocupa a viewport mas deixava o foco fora do painel e a rolagem de fundo disponível. A entrada de seleção em lote escondia o acionador sob foco. | Prévia móvel com nome de diálogo e Tab contido. Fundo travado e rolagem interna com safe area. Prévia desktop e detalhe completo continuam com rolagem da página. Seleção em lote tem foco no primeiro comando, contagem anunciável e cancelamento independente das alterações pendentes. Contagem inicial do histórico usa plural e idioma do catálogo. GPS offline e retomada cobertos pela R3. |
| Diálogos e confirmações | Diálogos de confirmação criados pelo shell não tinham nome associado ao título. A confirmação destrutiva focava Confirmar. Um diálogo nativo aberto sem modalidade também era considerado bloqueante. | Confirmações com título, descrição curta opcional, Cancelar inicialmente focado quando destrutivo e retorno de foco. Rolagem interna em viewport curta. O bloqueio global distingue diálogos nativos modais de painéis não modais. Redução de movimento para ferramentas e transições do shell. |
| Cronogramas, Agenda e Workout Builder | Legendas e detalhes da Agenda com cinza fixo de baixo contraste. Controles de ação no escuro reproduziam o contraste do design system. | Legendas, filtros e status de eventos usam tokens. Mesma estrutura de planejamento, cinco destinos mobile, editor e estado de treino ativo. |
| Biblioteca | Botões de criação, agendamento e abas ativas tinham problemas de contraste no escuro. | Contraste de preenchimento e texto revisado nos controles compartilhados. Sem mudança no agendamento, filtros e edição da R4. |
| Progresso e Comparar | Três corridas QA exibiam 10 km, 74 min e 5:24/km. Duas tinham distância e as três tinham duração. A base do ritmo ficava implícita no resumo. Alguns cabeçalhos da tabela de comparação tinham cinza fixo incompatível com escuro. | Notas no resumo mostram 2/3 para distância, 3/3 para tempo e 2/3 com as duas medidas para ritmo. Só aparecem quando alguma métrica tem cobertura parcial. Cálculo ponderado, período e fontes preservados. Tabelas usam token de texto. |
| Pacer | Interface e validações locais misturavam português com uma sessão EN. O gráfico era explorável por ponteiro, e a tabela com overflow não era alcançável pelo teclado. | Textos do editor, ajuda, prévia e rótulos no catálogo. Distâncias no idioma selecionado. Seletor de distância por teclado/toque, descrição do gráfico, tabela semântica focável e valores de segmento preservados. Sem alteração no motor de prescrição de ritmo. |
| Rotas, Zonas, Treinador e Pessoas | Auditados cabeçalhos, ações, estados vazios, nomes e apresentação em idiomas/temas diferentes. Controles compartilhados dos formulários eram afetados pelos mesmos problemas de contraste. | Benefício dos ajustes globais. Mantidos mapa, regras de zonas, permissões, ações e navegação entre ferramentas. |
| Perfil, Preferências, Segurança, Conexões e Equipamentos | Alguns chips, links e ações primárias do escuro falhavam no contraste; os espaços e agrupamentos permaneciam reconhecíveis. | Fundo semântico do chip de cronograma, tokens de ações e ajuste de links de conta. Mesmas rotas do Perfil e preferências. |
| Metas, Competições, autenticação, onboarding e página pública | A página pública excedia a viewport em 20 px a 768 px, reproduzido nos dois motores. Links em frase e par de superfícies fixas da prévia pública perdiam contraste. | Landing se reorganiza até 820 px com os 16 px laterais do padrão. Superfícies e texto da prévia seguem o tema. Links de entrada sublinhados e ações primárias compartilhadas com contraste revisado. |

### Fechamento das duas regressões herdadas

- **`browser_library_batch_regressions.py`.** A baseline falha com `batch action missing from layout`. A fixture ainda esperava Aplicar no formulário único da barra. A interface separa a barra Conferir/Editar/Excluir do diálogo Aplicar. A fixture passou a verificar ambas as superfícies, geometria, alteração válida, Esc e cancelamento. O defeito real de foco foi corrigido no produto e coberto também na página servida.
- **`browser_product_ux_consolidation.py`.** A baseline falha na expectativa de `overflowY === hidden` ao injetar uma classe obsoleta. A fixture agora usa os contêineres de prévia e de detalhe do produto, mede a rolagem interna na prévia móvel, preserva a rolagem externa desktop e comprova desbloqueio no detalhe completo. A suíte da Rodada 5 abre a prévia real e verifica papel, Escape, rolagem e foco.
- **Regressão de Calendário durante a implementação.** O seletor da Rodada 2 supunha que `model` era o último parâmetro do link. O retorno à Biblioteca introduzido pela Rodada 4 já alterava essa posição. O teste passou a encontrar o link pelo nome acessível e conferir o valor de `model`. A execução também expôs um bloqueio de rolagem do candidato quando o menu de ações estava fechado. A detecção ignora o conteúdo recolhido de `details` e preserva o acesso ao `summary`.
- Mudanças de texto verificadas por testes estáticos do Pacer passaram de strings portuguesas fixas a chaves efetivamente usadas e presentes nos dois catálogos. Os testes de regras, inputs, modal e cálculo continuam operando sobre os mesmos contratos.

## Evidências e resultados

- **128 pares antes/depois** e **5 montagens**. As 28 superfícies foram registradas nos dois navegadores em 1600×900 PT-BR/claro e 390×844 EN/escuro. Os pares incluem estados vazios a 320 px e edição em lote. Firefox e Chromium mediram overflow nas larguras 320, 360, 375, 390, 430, 768, 1024, 1280, 1366 e 1600 px. A página pública excedia 20 px a 768 px nos dois temas, em cada navegador. O candidato apresentou 0 combinações com overflow global na mesma matriz. A leitura manual das montagens conferiu o eixo do conteúdo, a densidade, rótulos e foco visível.
- axe-core 4.10.3 no Chromium. Ocorrências por elemento e variação de tela, de 292 para 0 em contraste, 4 para 0 em links no texto e 1 para 0 em áreas roláveis sem foco. Os JSONs permitem conferir a regra e o elemento. O axe rodou nos estados de auditoria, e as interações de teclado tiveram suíte própria.
- Pasta `StrideBR/StrideBRDocs/UX - Rodada 5` nos Arquivos, com os subdiretórios `Antes`, `Depois`, `Montagens` e `Regressões`. O ZIP da rodada contém os mesmos arquivos, resultados, diff e inventário. O ZIP de código fica em `StrideBR/Versionamento`. O diff completo por arquivo está em `GIT_DIFF_STAT.txt`. A rodada não introduz migration.

| Verificação | Resultado | Alcance |
|---|---|---|
| Composer `validate --strict` e `git diff --check` | **PASS** | Composer validou o manifesto. A árvore passou no diff check. |
| Gate estático oficial | **PASS** | Inclui contrato visual, raios, sintaxe, focos e regressões estáticas de domínio. |
| Cobertura i18n | **PASS** | 4.920 asserções e 4.826 chaves por idioma. |
| Integração PostgreSQL nativa | **PASS** | Baseline e candidato com 42 suítes, 1.673 asserções e zero falhas. |
| Gate completo `scripts/test_all.sh` | **BLOQUEADO · Docker** | A etapa estática passou. A conexão com o socket Docker impede a etapa Compose e a verificação de idempotência por esse gate. |
| Layout Standard V1 e Rodada 1 | **PASS** | Geometria, navegação, foco, PT-BR/EN, papéis e flags principais ligadas e desligadas. |
| Rodada 2 e Workout Builder | **PASS** | Biblioteca → agendamento → prévia, treino ativo, recorrência e flags. O Builder também passou nos checks do gate e na integração nativa. |
| Rodada 3 | **PASS** | Corrida, musculação, vínculo, Histórico, edição, prévia, detalhe, compartilhamento, importação/exportação e GPS offline. |
| Rodada 4 | **PASS** | Home, Biblioteca, Progresso e atalhos cruzados em PT-BR/EN. |
| Biblioteca e seleção em lote | **PASS** | 49 verificações. A baseline falhava na ação ausente da fixture desatualizada. |
| Consolidação Product UX | **PASS** | 31 verificações. Inclui o caso de um disclosure fechado causar bloqueio indevido de rolagem. |
| Progresso e comparação | **PASS** | Browser Progress B1 (53), B2 (67), B3 (62), B5 (62) e Product UX (47). B4 foi exercitado pelos checks estáticos e pela integração PostgreSQL. Suite isolada de dados com 46 asserções e Product UX static com 29. |
| Rodada 5 · jornadas por teclado e PWA emulado | **PASS** | Chromium e Firefox. Atalho de conteúdo, ferramentas, seleção, diálogo destrutivo, prévia e detalhe, cobertura, exploração e ajuda do Pacer. No mobile, modo standalone simulado, cinco destinos, redução de movimento e foco das ferramentas. A suíte isolada de modo de exibição fez 12 asserções. |
| Activity Mobile Density V1 | **PASS · fixture nativa recortada** | 807 asserções em 320, 390, 768 e 1366 px, PT-BR/EN e claro/escuro. Mesmas asserções do teste original e transporte de fixture adaptado para o QA nativo. Execução oficial via Docker bloqueada. |
| Sessões com pessoas, leitores de tela e dispositivos físicos | **NÃO VERIFICADO** | Roteiros e checklists entregues. |

O Docker só ofereceu o contexto `default` e retornou `permission denied while trying to connect to the docker API at unix:///var/run/docker.sock`. O ambiente do teste nativo usou um cluster separado e fixtures descartáveis. Em um checkout de QA com Compose autorizado, reproduza com:

```bash
cd /srv/http/stridebr
STRIDEBR_TEST_DB_NAME=stridebr_alpha_integration_test TERM=xterm ./scripts/test_all.sh
docker compose up -d app
python3 scripts/tests/browser_activity_mobile_density_v1.py
```

## Pendências e estado do programa

- Testes em Android/iOS reais, leitores de tela, PWA instalado, permissões no aparelho e teclado virtual real seguem pendentes. Viewport reduzida e modo standalone emulado cobrem apenas parte desses cenários.
- Entrevistas e observação de tarefas com cinco pessoas novas seguem pendentes. O protocolo contém tarefas, critérios de sucesso, instrumentação e checklist.
- A auditoria axe não sinalizou ocorrências nos estados finais amostrados. Estados avançados, ampliação no sistema e preferências assistivas exigem revisão manual para a validação WCAG 2.2 AA. A rejeição do Pacer podia mostrar o erro em português e descartar o rascunho na época desta rodada. A correção e a validação posterior estão no [fechamento técnico V1](UX_EVOLUTION_FINAL_CLOSURE_REPORT.md).
- Rodadas 1–5 permanecem **IMPLEMENTADO**. Os resultados e pendências anteriores seguem registrados nos relatórios de cada rodada. A implementação do programa termina aqui e a validação formal permanece aberta. [Roadmap](UX_EVOLUTION_ROADMAP_2026_2027.md)

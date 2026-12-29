# StrideBR Core/Web · Evolução de UX 2026/2027

O programa cobre Core/Web, Web Mobile e PWA. O ciclo de uso é **Planejar → Executar → Registrar → Entender → Ajustar → Repetir**. Durante a prática, a interface prioriza a execução. Na análise, dá contexto para a pessoa decidir o que ajustar. A arquitetura se orienta por tarefas e conserva os controles que atletas e treinadores experientes usam.

| Estado | Critério |
|---|---|
| PLANEJADO | Escopo registrado, com implementação futura. |
| EM EXECUÇÃO | Auditoria ou implementação em andamento. |
| IMPLEMENTADO | Mudança entregue, com validação ainda incompleta ou pendente. |
| VALIDADO | Critérios definidos para o item demonstrados com evidência. Automação verifica comportamento técnico. Pesquisa com pessoas verifica compreensão. |
| BLOQUEADO | Dependência externa ou decisão que impede prosseguir. Registrar a condição para retomar. |

## Rodada 1 · Information Architecture, Navigation & Feature Discoverability

A rodada começou **EM EXECUÇÃO** e chega a **IMPLEMENTADO** nesta entrega. Consulte o [relatório da rodada](UX_AUDIT_BASELINE.md) para o alcance da validação.

O [Layout Standard V1](LAYOUT_STANDARD_V1.md) estabelece o alinhamento de cabeçalhos, abas e conteúdo comum e reserva uma área mais larga para calendários e outros componentes densos. A Rodada 2 pode reaproveitar esse contrato para tratar o calendário e a criação de treinos.

- Organização por tarefas, menus desktop e mobile, nomes, estados ativos e retorno.
- Percursos entre Treinos, Cronogramas, Agenda, Biblioteca e Treinador.
- Descoberta de criar, registrar, analisar atividades e acessar ferramentas.
- Agrupamento de Perfil, Preferências, Segurança, Conexões e Equipamentos em Minha conta.
- Conexão entre a última etapa do onboarding e a primeira ação na Home.
- Fechamento visual com atalhos rápidos fora dos títulos no celular, aba ativa visível, ações compactas no perfil e acesso a Sair durante a rolagem do menu.
- Confirmar compreensão dos rótulos com pessoas novas e repetir a validação em dispositivos físicos. Os próximos trabalhos de UX ficam nas rodadas previstas abaixo.

## Rodada 2 · Training Planning & Workout Creation

**IMPLEMENTADO.** A Rodada 2 reorganiza Cronogramas e o editor, liga treinos salvos da Biblioteca ao planejamento e torna explícitos o escopo de recorrência e a continuidade da execução. O [relatório da rodada](UX_TRAINING_ROUND2_REPORT.md) registra a validação e as pendências. Avaliar a hierarquia dos controles, a densidade do calendário e as visões Semana, Mês e Lista. Tornar claros planejado × realizado, recorrência, reagendamento e conclusão.

Primeiro comparar criar para amanhã com criar para reutilizar. Depois reduzir decisões no uso de treino salvo, revisar a confirmação da data e do cronograma e distinguir o plano de uma ocorrência executada. Preservar o modelo canônico de treinos, as prescrições e os estados existentes.

## Rodada 3 · Activities & Recording UX

**IMPLEMENTADO.** Cadastro e edição seguem a mesma hierarquia por modalidade. O recibo abre o detalhe da atividade, o Histórico mostra filtros ativos e a prévia usa a origem do registro. O detalhe liga resultado e data planejada ao cronograma próprio. O GPS informa aquisição, gravação, pausa e conectividade e mantém a distância da revisão em PT-BR. Importação e compartilhamento receberam orientações próximas às decisões.

O [relatório da rodada](UX_ACTIVITIES_ROUND3_REPORT.md) registra os percursos, o fechamento de contraste da Rodada 2, os pares de imagens e a validação parcial.

## Fechamento de QA das Rodadas 1–3

O gate estático e a cobertura i18n passaram. As suítes de navegador das três rodadas e do Layout Standard V1 passaram em Chromium. A falha de Perfil vinha da ausência do rewrite de `/u/` no servidor PHP de QA. A integração nativa passou com 42 suítes e 1.671 asserções. A etapa Docker, a densidade móvel que depende de Compose, a validação física e a auditoria com leitor de tela continuam pendentes. As três rodadas mantêm o estado **IMPLEMENTADO**. O [relatório de fechamento](UX_ROUNDS_1_3_CLOSURE_REPORT.md) reúne resultados, evidências e inventário para revisão.

## Rodada 4 · Home, Library & Progress UX

**IMPLEMENTADO.** A rodada começou em execução a partir de `515d668`. O [relatório da Rodada 4](UX_HOME_LIBRARY_PROGRESS_ROUND4_REPORT.md) registra a classificação das nove divergências da suíte isolada de Product UX, as evidências e as validações ainda pendentes.

- Home. A ação de Hoje segue o estado do treino. O próximo compromisso abre o cronograma na data, a semana identifica atividades registradas e as recentes abrem a prévia. Metas, competições e Pacer ganham destaque quando há conteúdo.
- Biblioteca. Busca com contagem, filtros adicionais recolhíveis, revisão de nomes com comparação explícita e retorno da edição ou do agendamento com a pesquisa preservada.
- Progresso. A leitura do período usa janelas e contagens explícitas. Gráficos mantêm lacunas, exibem cobertura e oferecem os valores em texto. Histórico, marcas e comparação abrem com o contexto disponível.

## Rodada 5 · Global UX Polish & Accessibility

**IMPLEMENTADO.** Acabamento do sistema visual, navegação por teclado, diálogos, seleção em lote, prévia móvel, cobertura de métricas e exploração acessível do Pacer. O [relatório da Rodada 5](UX_GLOBAL_POLISH_ACCESSIBILITY_ROUND5_REPORT.md) registra a comparação e as pendências. O [Padrão Global de Interface V1](GLOBAL_INTERFACE_STANDARD_V1.md) complementa o Layout Standard V1.

As cinco rodadas chegaram a **IMPLEMENTADO** e encerram a fase de implementação. A validação do programa permanece aberta para dispositivos físicos, leitores de tela, participantes e cenários dependentes do Docker. O [protocolo permanente](UX_GLOBAL_VALIDATION_PROTOCOL.md) reúne as tarefas e os critérios de aceite.

## Fechamento técnico · V1

**Implementação encerrada.** O Pacer Web localiza a validação e preserva campos, segmentos e opções após rejeições. O [relatório de fechamento](UX_EVOLUTION_FINAL_CLOSURE_REPORT.md) registra as regressões executadas, o resultado nativo e a limitação do Compose. As cinco rodadas continuam **IMPLEMENTADO**, com homologação humana, física e assistiva pendente. O [Padrão Global de Interface V1](GLOBAL_INTERFACE_STANDARD_V1.md) e o [Layout Standard V1](LAYOUT_STANDARD_V1.md) continuam como requisitos de entregas futuras.

## Decisões e alternativas descartadas

| Decisão | Justificativa |
|---|---|
| Preservar os cinco destinos da barra mobile | A barra cobre tarefas frequentes. O menu existente agora oferece criação e ferramentas secundárias. Reavaliar os rótulos com participantes. |
| Preservar Cronogramas, Agenda e Biblioteca | Cada superfície responde a uma pergunta distinta sobre rotina, data e reaproveitamento. Uma fusão exigiria evidência de benefício e estudo do planejamento na Rodada 2. |
| Manter Treinador em Treinos e Pessoas | Os acessos representam duas intenções plausíveis, encontrar treino recebido e gerenciar o vínculo. O destino e os modos continuam os mesmos. |
| Usar perfil próprio e páginas de conta existentes | Preferências, conexões e segurança já têm destinos e navegação local. Uma página intermediária acrescentaria um clique. |
| Manter análise por modalidade | Um score universal de desempenho esconderia diferenças entre modalidades, períodos e disponibilidade de dados. |
| Retomar mudanças maiores na rodada correspondente | Redesenho de calendário, Workout Builder, onboarding e hierarquia global exigem evidência própria. |

Iniciar cada rodada a partir do working tree real. Registrar evidências, limitações e decisões.

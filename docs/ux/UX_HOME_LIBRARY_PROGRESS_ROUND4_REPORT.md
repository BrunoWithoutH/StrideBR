# StrideBR Core/Web · Rodada 4 — Home, Biblioteca e Progresso

**Estado no roadmap · IMPLEMENTADO**

**PARTIAL VALIDATION — EXPLICIT PENDING ITEMS**

## A. Baseline

O checkout real em `/srv/http/stridebr` começou limpo, na `main`, em `515d668e2e4ed7cf03a521bdba22193e58c7c7ef`. A baseline foi testada nesse checkout. Para manter os pares visuais após a virada do dia, o código original desse mesmo HEAD também foi servido em uma cópia privada de QA, com o mesmo banco descartável, contas fictícias e datas da captura final. A implementação foi feita no working tree real.

## B. Auditoria original

- Na Home mobile, os botões genéricos de registro apareciam antes e competiam com a ação do treino atual. Amanhã ocupava espaço mesmo sem ocorrência. O atalho de uma atividade levava ao Histórico com destaque, e a métrica derivada usava ritmo por km para qualquer atividade com distância e tempo.
- A Biblioteca deixava o contador estático durante a busca e podia continuar exibindo cartões filtrados por causa do `display` definido em CSS. Faltava uma ação para recuperar uma busca sem correspondência. Cancelar o agendamento deixava a pessoa em Cronogramas. Em 390 px, códigos como `RUN-5` sobrepunham o título.
- A distância e a duração de intervalos sem medição apareciam como zero no gráfico de Progresso. O texto de mudança de volume podia usar totais com cobertura diferente. Em 320 px, as abas por modalidade podiam ultrapassar a largura.
- Em Comparar, `Number(null)` causava pontos falsos em zero. A série podia atravessar amostras ausentes, e a unidade de velocidade era rotulada como km/h mesmo com amostras em m/s. O texto da interface misturava idiomas.

## C. Home

Hoje vem primeiro no fluxo. Mantém Continuar, Iniciar ou Ver atividade conforme o estado. Quando a conta ainda está vazia, o primeiro registro é a ação contextual. A conclusão mostra o nome do treino e o resultado vinculado, quando disponível. Treinos adicionais aparecem sem repetir a ocorrência que já ocupa o título. Amanhã só aparece quando existe ocorrência e o link abre a data e o cronograma correspondentes. Se o compromisso seguinte estiver mais distante, mantém o atalho já existente. O rótulo de treinador usa a autoria do agendamento.

## D. Semana

Os marcadores identificam atividades registradas, com título, modalidade e dados disponíveis no popover. O link para a Agenda usa o mês da semana exibida. O planejamento fica acessível sem duplicar o calendário. Foram usados os controles existentes para semana anterior, seguinte, foco e Escape. O dia atual permanece identificado.

## E. Atividades recentes e contexto complementar

Atividades recentes abrem a prévia do resultado e conservam o destaque no Histórico. A distância e o tempo usam o apresentador compartilhado. Ritmo e velocidade dependem da métrica derivada da modalidade. Metas, provas previstas e planos de ritmo utilizam seus cartões quando há conteúdo. As superfícies vazias viraram atalhos compactos, com criação de meta e plano quando aplicável. O contexto institucional continua sujeito às permissões e flags existentes.

## F. Biblioteca de treinos

O filtro responde a nome, código, foco e modalidade em PT-BR ou EN, com normalização de acentos. O contador atualiza a cada busca. Busca sem correspondência, acervo vazio e indisponibilidade da biblioteca de treinos têm saídas distintas. A pesquisa fica na URL ao editar e ao voltar do agendamento. Agendar é a ação de maior destaque do cartão. Editar detalhes e editar exercícios continuam separados. Depois de salvar, a confirmação oferece o planejamento ou o retorno à Biblioteca.

## G. Biblioteca de exercícios

Busca e origem ficam abertas. Grupo muscular, equipamento e acompanhamento ficam em Mais filtros, com seleção e remoção por filtro na linha de resultados. O catálogo canônico continua pesquisando nomes e aliases. A lista mantém indicação de origem, detalhe e edição pessoal. A ausência de exercícios próprios orienta a criar, e a ausência de correspondência oferece limpar filtros.

## H. Revisão de nomes

A revisão mostra em pares o nome encontrado e a referência do catálogo. A ação em lote aparece quando há correspondência segura. Sugestões mantêm escolha explícita e a opção de conservar o nome. O modal devolve foco ao botão de abertura. O serviço de correspondência, os identificadores e o histórico concluído seguem o contrato existente.

## I. Progresso geral

Resumo, atalhos de contexto e leitura do período aparecem antes dos controles secundários. Todo o histórico mantém sua trajetória sem inventar uma janela para comparação. Por modalidade, o gráfico do recorte fica antes de temporada, marcas, análises de sensores e outros controles. O filtro desce para a próxima linha quando necessário e mantém as abas e o menu Mais.

## J. Progresso por modalidade

Corrida e caminhada mostram volume e ritmo calculável. Ciclismo usa distância, tempo e a análise existente de sensores disponíveis. Musculação mostra séries registradas e volume calculável em kg·rep, com melhor carga e e1RM por exercício. A leitura entre períodos compara registros de prática e evita inferir ganho de força do volume agregado. Atletismo preserva prova, unidade, condições, elegibilidade e temporada. Natação distingue falta de registros no recorte de falta de dados na métrica. Esportes coletivos e lutas preservam os dados existentes.

## K. Comparações

O bloco entre períodos explicita a janela anterior e o número de atividades dos dois lados. Distância ou duração entram na comparação quando há medição em todas as atividades de ambos os períodos. A comparação abre uma seleção do mesmo esporte, priorizando atividades com medição de distância e duração para cardio. O retorno preserva modalidade e intervalo. Uma atividade não autorizada fica indisponível sem troca silenciosa no resultado. A tabela usa cabeçalhos por coluna. Nos trechos completos da mesma modalidade, a diferença exibida é o tempo de B menos o de A. A tela explica o sentido de ritmo e apresenta a FC como dados de esforço, sem uma classificação de desempenho.

## L. Gráficos e ausência de dados

O gráfico por intervalo apresenta o que foi medido, mantém o zero das contagens e marca a métrica ausente separadamente do intervalo sem registros. A cobertura mostra o número de atividades com medição. Séries esparsas usam barras independentes e texto de contexto. Os botões abrem o valor por foco ou toque, e uma lista permite ler todos os valores. A consistência usa símbolos e textos por semana ou mês. Na comparação, pontos ausentes interrompem a curva. A e B usam traçados diferentes, intervalos descritivos e unidades explícitas. A escala de velocidade usa km/h a partir da série canônica em m/s.

## M. Marcas e testes

Atalhos levam ao bloco de marcas e testes para corrida, ciclismo e natação, aos resultados por prova no atletismo e ao progresso por exercício na musculação. Marcas existentes continuam vinculadas às regras de PB e SB, histórico e elegibilidade. O cenário de QA registra tempos de 5 km e de 100 m e uma temporada fictícia para distinguir referências de recorte e de temporada.

## N. Nove divergências da suíte Product UX

| Verificação que falhou na baseline | Classificação | Resultado |
|---|---|---|
| `progress sport filter from available data` | Teste desatualizado | O inventário canônico usa modalidades ativas, com atividades ou com marcas, inclusive fora do recorte. A verificação passa a proteger esse contrato. |
| `progress binary consistency` | Teste desatualizado | A granularidade aprovada é semanal ou mensal. Além do resumo, cada intervalo agora tem símbolo e contagem em texto. |
| `progress missing data breaks line` | Bug real em Comparar, teste antigo em Progresso | O gráfico de volume já usava barras. As curvas individuais agora interrompem a linha em amostras ausentes e nas lacunas da série. |
| `progress sparse trend fallback` | Diferença intencional de UX | Barras independentes seguem a forma aprovada. Um aviso explica o alcance da leitura quando poucas barras têm medição. |
| `progress comparison neutral` | Bug real de leitura | O atalho anterior usava mudanças percentuais sem dar a base de observações. Agora a janela, as contagens e a cobertura ficam explícitas. |
| `progress small multiples disclosed` | Diferença intencional de UX | A aba de modalidade e o gráfico selecionável substituíram as pequenas múltiplas simultâneas. O detalhamento que permanece útil fica em Ver valores do gráfico. |
| `progress small multiples preserve missing metrics` | Bug real | Os valores conhecidos do serviço canônico são preservados. Lacunas sem duração ou distância recebem indicação própria. |
| `progress small multiples expose text alternative` | Bug real de acessibilidade | O texto antigo podia apresentar zero sem medição. Botão, tooltip e lista textual agora apresentam as mesmas informações, inclusive ausências. |
| `activities compare is action in detail header` | Teste desatualizado | A ação está no menu de opções do cabeçalho do detalhe e usa o ID da atividade selecionada. Os seletores atuais preservam essa passagem. |

A suíte original falhou com os nove nomes acima. As verificações foram atualizadas em conjunto com asserções de valores ausentes, cobertura, navegação e interação com os gráficos. As duas suítes antigas de HTML sintético que falham em Biblioteca/seleção em lote e rolagem do diálogo de Atividades foram comparadas separadamente na baseline.

## O. Evidências visuais

Os 45 pares usam registros fictícios idênticos em 1600 × 900 claro PT-BR e 390 × 844 escuro EN. Incluem os estados principais de Hoje, semana, acervo e filtros, revisão de nomes, seleção do treino no agendamento, comparação e curvas com lacuna de FC, ausência de dados e recortes por modalidade.

As capturas, os resultados e a cópia deste relatório estão em `/srv/storage/usuarios/Bruno/Arquivos/StrideBR/StrideBRDocs/UX Evolution - Rodada 4`. O arquivo `INDICE_EVIDENCIAS.md` liga cada par nas pastas `Antes` e `Depois`.

## P. Verificações

Baseline e execução final da integração nativa em PostgreSQL descartável registraram 42 suítes, 1.673 asserções e zero falhas. A etapa estática do wrapper oficial passou. O acesso negado ao socket impediu a etapa Docker. Composer e `git diff --check` passaram. A suíte isolada de Product UX passou com 29 asserções após reproduzir as nove falhas na baseline.

A suíte da Rodada 4 passou nas jornadas de Home, Biblioteca e Progresso em PT-BR e EN, incluindo salvar um treino no planejamento e retornar à busca. A matriz mede overflow nas dez larguras pedidas em Home, Biblioteca de treinos e exercícios, Progresso e Comparar. Houve teste de toque emulado em popover e tooltip, além de foco e teclado. Layout Standard, Rodadas 1–3 e as suítes isoladas de Progresso por fase estão detalhadas em `RESULTADOS_QA.txt`. A superfície institucional foi coberta pela integração nativa.

As suítes sintéticas `browser_library_batch_regressions.py` e `browser_product_ux_consolidation.py` falharam nos mesmos pontos da baseline, respectivamente na ação do lote de Atividades e no travamento de rolagem do diálogo. Validação em dispositivo físico, avaliação com participantes e auditoria integral com leitores de tela continuam pendentes.

## Q. Arquivos, dados e publicação

Mudanças em Home e dashboard, Biblioteca, ligação de agendamento em Cronogramas, Progresso e Comparar, traduções e testes desses contratos. O inventário e os totais do diff estão em `GIT_DIFF_STAT.txt` junto às evidências. A rodada usa as tabelas e serviços existentes. Nenhuma migration foi criada. As alterações ficam no working tree para revisão.

## R. Roadmap e protocolo com participantes

As Rodadas 1–3 mantêm suas decisões e pendências documentadas. A Rodada 5 permanece planejada para polimento global, acessibilidade e validação física.

Usar cerca de cinco pessoas novas, com contas fictícias equivalentes e roteiro sem explicar previamente os rótulos. Em cada tarefa, registrar primeiro clique, tempo, sucesso sem ajuda, desvios, pedidos de ajuda e o que a pessoa acredita que o resultado mede.

1. Descobrir o treino de hoje, continuar uma sessão, encontrar a corrida mais recente e ver o que registrou na semana.
2. Encontrar um treino salvo de força, agendá-lo para amanhã e localizar um exercício por nome alternativo.
3. Encontrar a melhor marca de 5 km, dizer se registrou mais corrida no período e localizar a evolução de carga em um exercício.
4. Comparar duas corridas, explicar o sinal da diferença de um trecho e apontar por que um gráfico deixou um intervalo vazio.

Ao fim, verificar se cada pessoa distinguiu volume de desempenho, treino planejado de atividade registrada, e ausência de medição de valor zero. Alternar início em desktop ou celular. Esta rodada preparou o protocolo. A sessão com participantes fica pendente.

As referências orientaram a hierarquia de ações, a revelação de filtros avançados, a manutenção de contexto e as opções de leitura por teclado e texto. [Nielsen Norman Group](https://www.nngroup.com/articles/ten-usability-heuristics/), [Material Design](https://developer.android.com/codelabs/adaptive-material-guidance?hl=en), [Apple Human Interface Guidelines](https://developer.apple.com/design/human-interface-guidelines/design-principles), [GOV.UK Design System](https://design-system.service.gov.uk/components/details/), [WCAG 2.2](https://www.w3.org/TR/WCAG22/).

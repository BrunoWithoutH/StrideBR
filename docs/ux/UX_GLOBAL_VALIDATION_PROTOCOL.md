# StrideBR Core/Web · Protocolo de validação global

Estado **pendente de aplicação**. A rodada entrega o roteiro. O recrutamento e a coleta são etapas distintas da automação.

## Sessões com pessoas

Recrute cerca de cinco pessoas que ainda não conheçam o StrideBR. Distribua desktop e mobile e, quando possível, pelo menos uma sessão EN. Use contas QA com dados fictícios e condições conhecidas. Explique que a interface está em teste. Peça consentimento para anotações. Registre apenas identificadores P1 a P5 e dados da tarefa.

| Tarefa enunciada à pessoa | Evidência de sucesso |
|---|---|
| Encontre o que está previsto para hoje e continue um treino iniciado. | Localizou o contexto de Hoje e retomou o treino esperado. |
| Planeje um treino para amanhã e mova uma ocorrência recorrente. | Chegou à data correta e entendeu o escopo da alteração. |
| Encontre um treino de força salvo e agende-o. Localize um exercício pelo nome. | Escolheu o treino existente, reconheceu a data e encontrou o exercício. |
| Registre uma corrida e encontre o resultado. Encontre como gravaria uma caminhada agora. | Confirmou o recibo no Histórico e distinguiu registro prévio de GPS. |
| Ache sua última corrida, edite uma informação complementar e compartilhe uma prévia. | Preservou medições, identificou detalhes e escolheu o conteúdo da prévia. |
| Descubra o melhor 5 km, compare duas corridas e explique o resumo de distância, tempo e ritmo. | Interpretou período, cobertura de 2/3 e base do ritmo sem inferir melhora de condicionamento. |
| Navegue até o Pacer, explique a curva usando teclado ou toque e volte ao treino. | Explorou um ponto, leu a faixa e voltou ao contexto. |
| Corrija uma estratégia do Pacer com uma lacuna entre segmentos e salve. | Identificou o erro, corrigiu o segmento indicado e confirmou a gravação com os demais campos mantidos. |
| Encontre Rotas, Zonas, Preferências e o vínculo de treinador. | Identificou os destinos e distinguiu as responsabilidades e papéis. |

Para cada tarefa registre pessoa, ambiente, primeiro clique, caminho, tempo até concluir, conclusão sem ajuda, ajuda oferecida, desvios, rótulos que exigiram explicação e interpretação das métricas. Pergunte em quais telas os mesmos controles parecem ter significados diferentes. Pare a tarefa com cinco minutos ou após pedido explícito de ajuda e anote o motivo. Consolide sucessos por tarefa e problemas recorrentes. Registre observações em vez de generalizar para toda a base.

## Android e iOS em dispositivos

- [ ] Chrome Android e Safari iOS, retrato e paisagem. Confira links, menus, gesto de voltar, barra inferior, Timer e ferramentas.
- [ ] Instale o PWA e repita em standalone. Abra de um link profundo e retorne ao Histórico, aos filtros e ao contexto do treino.
- [ ] Abra digitação com teclado nativo em modal longo e formulário. Alterne foco, role até a ação, feche o teclado e gire o dispositivo. Confira safe areas e voltar ao acionador.
- [ ] Confira 200% de zoom ou tamanho ampliado do sistema, com leitura e rolagem em eixo único onde possível.
- [ ] Inicie treino e gravação em conta QA. Alterne aplicativo, pause, retome, perca rede controladamente e confira a recuperação. Observe permissões e telas bloqueadas.
- [ ] Verifique alvos, estados e texto nos dois temas e compare PT-BR/EN nas jornadas principais.
- [ ] Abra seleção em lote, cancele uma alteração e retorne. Expanda prévia para detalhe, volte e confirme que a página rola e mantém contexto.

## Leitores de tela e teclado

- [ ] NVDA com Firefox ou Chromium, VoiceOver com Safari iOS e TalkBack no Android.
- [ ] Percorra cabeçalho e atalho de conteúdo. Confirme títulos, marcos, idioma, nomes dos botões com ícone e indicação do destino ativo.
- [ ] Confira leitura de modais, confirmação destrutiva com Cancelar em foco, Tab/Shift+Tab e retorno após Escape.
- [ ] Confira anúncio de contagem na seleção em lote, erro associado ao campo, salvamento e fallback de conexão.
- [ ] Leia gráfico por texto no Progresso. Explore Pacer pelo seletor de distância e compare os valores com a tabela de segmentos.
- [ ] Valide se filtros, mudanças de estado e tabelas são anunciados uma vez e se seleção e erro continuam compreensíveis sem cor.

Registre navegador, sistema, versão assistiva, idioma, tema, etapa, evidência e resultado **PASS**, **FAIL** ou **NÃO VERIFICADO** separadamente.

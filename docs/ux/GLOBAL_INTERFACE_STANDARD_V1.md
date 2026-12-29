# StrideBR Core/Web · Padrão global de interface V1

Este padrão complementa o [Layout Standard V1](LAYOUT_STANDARD_V1.md). Aplica-se ao Core/Web, Web Mobile e PWA.

## Espaço, leitura e ações

- Alinhe título, abas e conteúdo comum no container de até 1440 px. Use os 16 px laterais do contrato no celular. Expanda calendários, mapas e tabelas quando a densidade justificar. Controle a expansão e a rolagem no componente.
- Preserve os cinco destinos da barra mobile. Mantenha Timer, ferramentas rápidas e treino em andamento acessíveis ao rolar e ao voltar a uma tarefa. Associe o título da página à ação principal de cada contexto. Use ações secundárias compactas e dê espaço à ação destrutiva sem confundi-la com a primária.
- Use os tokens de raio, borda, superfície, texto, tipografia e camada existentes. Reserve `--ui-action-fill`, `--ui-action-fill-hover` e `--ui-action-text` para ações preenchidas. Use `--ui-link` para links de texto. Use `--ui-muted` e `--ui-faint` para conteúdo auxiliar legível.
- Em ambos os temas, confira texto comum com contraste de 4,5:1 e texto grande com 3:1. Confira limites, indicadores e gráficos necessários à interação com 3:1. Identifique seleção, erro e série de gráfico também por texto, forma, ícone ou indicação semântica. Sublinhe links que fazem parte de uma frase.
- Use `--control-touch` para alvos de 44 px onde o espaço e a frequência de toque justificarem, como fechar, confirmar ou ajustar um controle. A WCAG 2.2 AA admite 24 × 24 CSS px ou exceções de espaçamento e equivalência. Confira o critério aplicável em cada caso.

## Teclado, foco e sobreposições

- Use o salto para conteúdo do cabeçalho. Garanta um marco principal com `main` e hierarquia semântica de títulos. Verifique Tab, Shift+Tab, Enter, Espaço e Escape com foco visível e sem recorte por barras fixas.
- Use `button` para operar e `a[href]` para navegar. Nomeie botões com ícone e rotule inputs por `label`. Mantenha `aria-expanded`, `aria-current` e `aria-pressed` sincronizados com o estado apresentado. Use `details` e `summary` para divulgação simples.
- Prefira `dialog.showModal()` em novos diálogos modais. Dê nome com `aria-labelledby`, escolha foco inicial seguro e devolva ao acionador ao fechar. Use uma saída visível. Em confirmação destrutiva, posicione o foco inicial em Cancelar. Nunca inclua um backdrop na sequência de tabulação.
- Em modais customizados existentes, mantenha semântica, foco contido e página de fundo sem rolagem enquanto o diálogo estiver aberto. Com modais aninhados, Escape atua no que está por cima. Painéis laterais desktop e detalhes que ocupam a página usam rolagem natural. Quando houver conteúdo longo, a rolagem fica dentro do diálogo aberto e a ação final permanece alcançável.
- Verifique área visível com viewport curta, orientação horizontal, safe areas e teclado virtual. Respeite `prefers-reduced-motion`, inclusive nas transições acionadas por JS.

## Formulários, estados e dados

- Coloque instruções perto do campo. Use `aria-describedby` para dicas e mensagens associadas, `aria-invalid` após a rejeição e foco no primeiro erro quando a validação exigir nova ação. Preserve o preenchimento se a operação falhar.
- Use status para confirmar uma operação ou comunicar contagem e alertas para erros que exigem ação. Mantenha o contexto de busca, seleção ou navegação ao cancelar ou editar. Dê um próximo passo nos estados vazios e diferencie carregamento, ausência de medição e valor zero.
- Ofereça tabela ou lista textual para gráficos. Use um controle de foco ou toque para explorar pontos quando o gráfico depende deles. Informe unidade, período e cobertura quando métricas se apoiam em grupos diferentes. Preserve fontes e fórmulas canônicas.
- Use os catálogos i18n existentes em PHP e no runtime JS. Use formatadores da localidade e preserve nomes definidos pelas pessoas. Valide PT-BR e EN, incluindo confirmações e rótulos anunciados.

## Evidência de entrega

Inclua claro/escuro, PT-BR/EN, layout estreito/largo e jornadas por teclado no QA. Combine análise automatizada, leitura manual e validação em dispositivo. Registre que a verificação automatizada tem alcance parcial. Para testar comportamento em pessoas, use o [protocolo do programa](UX_GLOBAL_VALIDATION_PROTOCOL.md).

[WCAG 2.2](https://www.w3.org/TR/WCAG22/) · [WAI-ARIA APG, diálogos modais](https://www.w3.org/WAI/ARIA/apg/patterns/dialog-modal/) · [WAI-ARIA APG, disclosure](https://www.w3.org/WAI/ARIA/apg/patterns/disclosure/)

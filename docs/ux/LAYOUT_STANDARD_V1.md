# StrideBR Core/Web · Layout Standard V1

O padrão misto alinha cabeçalhos, navegação contextual e conteúdo comum. Calendários, mapas e comparações com dados preservam o espaço horizontal necessário à interação.

## Inventário do baseline

Branch `main`, commit `ec9a0d0`, árvore limpa. Inventário por ponto de entrada PHP. As larguras são as declarações encontradas no CSS. A cascata e as mídias mudam o valor efetivo em algumas páginas.

| Página ou conjunto | Container e origem no baseline | Cabeçalho, navegação e ação | Classe de layout |
| --- | --- | --- | --- |
| Home | dashboard-shell em dashboard.css, 1460 px, 12 px de respiro e ajuste a 720 px | Saudação e ações no cabeçalho, cartões abaixo | Standard |
| Atividades e Equipamentos | activities-page em atividades.css e ui-refresh.css, regras concorrentes e máximo de 1380 px em desktop amplo | Toolbar, ações, histórico e detalhes | Standard, detalhe amplo Expanded |
| Editar atividade | Shell de atividades e regras de modo embutido | Cabeçalho e editor ou formulário embutido sem cabeçalho | Standard / Special shell no modal |
| GPS | gps-recorder-page em gps-recorder.css, com largura por modo | Configuração e revisão com título, mapa e controles durante a sessão | Standard / Special shell durante gravação |
| Importar e exportar | exchange-page, 1180 px e 22 px internos | Título, ações e painéis | Standard |
| Cronogramas | schedule-shell, regras de 1500–1560 px e 6–16 px laterais, com importantes em ui-refresh | Título, novo cronograma, navegação, toolbar com seletor e grade | Expanded na área de trabalho |
| Agenda mensal | monthly-shell, largura de até 1420 px e máximo global de 1380 px | Título, navegação, seleção do mês, grade e agenda móvel | Expanded na área de trabalho |
| Biblioteca e aliases bibliotecatreinos/bibliotecaexercicios | workout-library-page, 1260 px e regras mobile no ui-refresh | Título, ações, navegação de planejamento, abas e busca | Standard |
| Treinador | page-shell.trainer-shell, até 1380 px, modos com margens próprias | Título, navegação de planejamento, modos e painéis | Standard |
| Progresso | progress-page em sport-hub.css, 1236 px incluindo padding e variações a 820 px | Título, abas de esportes e provas, painéis | Standard |
| Comparar atividades | product-page.comparison-v2, 1240/1380 px e padding de 24 px | Título, seleção, curvas e tabela de parciais | Standard ou Expanded com comparação |
| Rotas | routes-page em routes.css, 1500 px e padding de 28 px | Título, filtros, abas e detalhes com mapa | Standard ou Expanded com mapa em detalhe |
| Pacer | pacer-page em pacer-web.css, 1380 px e padding de 22 px | Título, entrada, prévia e parciais | Standard |
| Zonas | zones-page em zones.css, 1180 px, padding e gap próprios | Título, ações, configuração e prévia | Standard |
| Preferências, Editar perfil e Conta | settings-shell, máximo de 1180 px imposto em ui-refresh | Título e volta ao perfil, abas de conta e integrações | Standard com formulários Narrow |
| Perfil | profile-shell.profile-page-v2, capa e identidade próprias | Nome junto ao avatar, ações dentro da capa | Standard exterior, identidade própria |
| Exercícios de cronograma, rascunho e treino salvo | exercise-shell, draft-exercise-page e model-exercise-page em cronogramas.css e ui-refresh | Título e editor existente com controles próprios | Standard exterior |
| Revisão de exercícios planejados | planned-name-shell em cronogramas.css | Título, ações e comparações de nomes | Standard |
| Ferramentas rápidas | page-shell com largura própria em ui-refresh | Título e três ferramentas | Standard |
| Amigos, Metas, Notificações, Cronograma sincronizado e Feedback | page-shell ou product-page em ui-refresh, dashboard.css e product-insights.css | Título e ações de cada página, filtros e cartões internos | Standard |
| Calendário de eventos e Detalhe de evento | events-page e event-detail-page em events.css | Título da listagem ou composição de evento com mídia e ações | Standard exterior |
| Competições pessoais | competitions-page, 1180 px com padding variável | Título, ações, formulários e resultados | Standard exterior |
| Equipes, Equipe, Competição e Treino institucional | institutional-shell em institutional.css, 1120 px com padding interno | Título e ações, listas e tabelas internas | Standard exterior do Core |
| Exclusão de conta | account-delete-shell, composição de confirmação | Título, consequências e confirmação | Narrow |
| Login, cadastro, recuperação, redefinição, reenvio/verificação, aceite legal e onboarding | Shells auth/onboarding | Entrada e assistentes centralizados | Narrow / Special shell |
| Landing, sobre, contato, apoio, equipe, changelog, créditos, roadmap, FAQ, ajuda e legais | index.css ou template static_page.php | Capa editorial ou coluna de leitura | Special shell / Narrow |
| Administração e erros | admin.css e errors.css | Hierarquia administrativa ou recuperação de erro | Special shell |

Foram inspecionadas as entradas em `public/`, `public/user/` e `public/pages/`. APIs, callbacks, ações, downloads, health, sitemap e robots não renderizam páginas de navegação. Cabeçalho global e rodapé mantêm sua composição e seus controles.

## Contrato

| Faixa | Respiro comum por lado | Respiro da área expandida por lado | Topo da página | Título → abas | Abas → conteúdo |
| --- | ---: | ---: | ---: | ---: | ---: |
| A partir de 1025 px | 32 px ou o espaço resultante da centralização de 1440 px | 24 px | 24 px | 16 px | 24 px |
| 721–1024 px | 24 px | 16 px | 24 px | 16 px | 24 px |
| Até 720 px | 16 px, ampliados pelas áreas seguras quando necessário | Mesmo respiro | 16 px | 12 px | 16 px |

Os espaçamentos usam os tokens existentes de 8, 12, 16, 24 e 32 px. Entre duas barras contextuais consecutivas há 8 px. Sem abas, o cabeçalho deixa o espaço de seção diretamente para o conteúdo. O topo mobile é medido após os controles rápidos quando presentes. A largura útil comum é de 1440 px em 1600 e 1920 px, com eixos em 80 e 240 px respectivamente.

### Aplicação

- Use `layout-frame layout-standard` no container existente. Use `layout-heading` no título com ações e `layout-context` nas abas. Cartões e filtros comuns alinham pelo container pai.
- Use `layout-frame layout-expanded` no workspace que precisa de densidade. Um bloco filho `layout-standard` centraliza o cabeçalho e a navegação no mesmo eixo das demais páginas. A toolbar do calendário acompanha a grade.
- Use `layout-narrow` no formulário de configurações ou nos painéis de conta para limitar a leitura a 1180 px, partindo do eixo comum. Login, cadastro e onboarding mantêm sua centralização própria.
- Em telas estreitas, abas roláveis e grades mantêm rolagem interna. O CSS comum preserva as áreas seguras. Evite padding lateral externo em cartões que já estão dentro de um frame.

### Exceções

- Cronogramas e Agenda expandem a grade e os controles associados para servir as sete colunas. A composição existente de calendário, lista mobile e zoom é preservada.
- Rotas expande o workspace quando há mapa em detalhe. O detalhe de Atividades usa a mesma largura expandida para análise, mapas e gráficos. O editor de rota em modal e a gravação GPS em andamento preservam o espaço imersivo.
- Comparação com dados pode expandir curvas, blocos analíticos e tabelas de parciais. O cabeçalho e a seleção das atividades permanecem no eixo padrão.
- A capa do perfil alinha pelo bloco externo. O nome mantém sua relação visual com o avatar. O detalhe de evento conserva a composição com mídia.
- Telas públicas editoriais e legais, autenticação, administração e erros possuem shells próprios. A expansão fica reservada aos componentes que a utilizam.

A Rodada 2 pode reutilizar a área expandida dos calendários e a área comum de cabeçalhos, abas e formulários. O padrão não muda a lógica de prescrição, calendário, execução ou navegação.

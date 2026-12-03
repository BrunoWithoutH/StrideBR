# StrideBR Core — Session/API Reliability V1

Data: 2026-12-03. Escopo: Core/Web em `/srv/http/stridebr`.

## Estado inicial e baseline executado

- Branch `main`, HEAD inicial `a82eadc`; revisão final autorizada para commit local após os gates.
- Working tree inicialmente limpo; nenhuma alteração anterior descartada.
- AGENTS.md não existe no diretório; instruções fornecidas na conversa respeitadas.
- 34 migrations. PHP host 8.5.12; app local PHP 8.4.28, Compose saudável.
- Baseline desta execução: full gate **42 passed, 0 failed, 1584 assertions**.
- Browser de login persistente antes das alterações: **41 assertions PASS**.
- Referências: `/tmp/stridebr-session-baseline-gate.log`,
  `/tmp/stridebr-session-before-browser.log` e `/tmp/stridebr-session-before-measure.json`.

## Problemas confirmados, causas e reparos

| Problema | Evidência e causa | Reparo |
| --- | --- | --- |
| Guard encerra consumidores JSON com texto/redirect | Caminhos confirmados no código real inicial de pg_config; as suítes antigas não validavam o envelope desses erros. Não houve captura HTTP separada desses erros antes da edição | Resposta central usa JSON web `ok:false, code, error`, HTTP 401; termos obrigatórios usam 403 `legal_required`; navegação HTML mantém 302 |
| Identificação incompleta do consumidor | Accept era insuficiente; `/function/` também contém formulários HTML | `/api/`, endpoint JSON conhecido de treino, Accept/Content-Type JSON e XMLHttpRequest; demais formulários continuam HTML |
| Retorno pós-login contaminado por endpoint API | require_login gravava previous_page antes de distinguir consumidor | JSON não altera destino pós-login; GET HTML preserva caminho seguro; POST aceita `return` local ou usa Home, sem repetir handler POST |
| Trabalho excessivo no dispositivo | Medição real: quatro statements, uma escrita e uma transação por chamada comum | Consulta fresca única com usuário/dispositivo e comparação do hash; locks/escritas apenas quando necessários |
| Duas conexões na restauração | Antes/depois de restore + nova inclusão: dois pg_backend_pid distintos | PDO reaproveitado no request; guard separado e chamado explicitamente após restauração; probe HTTP confirmou uma inicialização |
| Sem retenção específica | Sem limpeza de dispositivos antigos; FK existente permite desligar histórico com SET NULL | CLI separada, dry-run por padrão, retenção conservadora, transação e lotes limitados |
| Erro legal no preflight GPS virava erro genérico | web-session 403 era classificado como server_error | Preserva legal_required, informa necessidade de aceite e mantém gravação local recuperável |
| Contrato 405 de web-session com corpo vazio | Resposta declarava JSON sem documento JSON | Envelope method_not_allowed e Allow: GET |

Hipóteses descartadas: não faltavam login persistente, rotação, revogação, cookie
seguro ou recuperação GPS. O teste existente de header Authorization forjado já
passava. Não era preciso reconstruir autenticação, alterar API Mobile, criar
novas tabelas/migrations ou instalar dependências.

## Contratos HTTP e segurança

- Web JSON: `{"ok":false,"code":"auth_required","error":"…"}`, HTTP 401,
  application/json, no-store, sem Location. Nenhuma razão interna de bloqueio é exposta.
- Aceite pendente: mesmo envelope com code legal_required, HTTP 403. Página de
  aceite e logout permanecem permitidos. HTML recebe redirect para aceite. O browser também exerceu a detecção de versões antigas com flag isolada na sessão da fixture e o POST real de aceite com CSRF, retomando acesso à API.
- Navegação HTML sem sessão: login com retorno local validado; formulários
  tradicionais continuam usando redirect. Retornos externos são recusados.
- API v1 conserva seu envelope `error:{code,message}` e seus códigos existentes,
  inclusive authentication_required. O bootstrap nativo não inicia sessão web.
- GPS reutiliza a resposta JSON central, mantendo códigos, idempotência e CSRF.
- Falhas de banco em consumidores JSON retornam erro genérico 500; API v1 mantém
  seu handler existente. Detalhes de banco não são enviados na resposta.

A guarda comum consulta PostgreSQL em toda requisição: não há cache de autorização
entre requests. São verificados segredo/hash, proprietário, usuário ativo,
sessao_versao, revogação, inatividade e prazo absoluto. A impersonação valida o
dispositivo do proprietário original. Só possuir selector não autentica.

Rotação e renovação usam transação e releitura com FOR UPDATE OF d. A releitura
reavalia validade depois da espera pelo lock. O teste PostgreSQL prende o lock,
espera a renovação bloquear, revoga e confirma que o worker é negado. O browser
exercita seis restaurações/rotações concorrentes. Token anterior dentro da janela
não sobrescreve o cookie novo; replay reconhecido após a janela revoga o dispositivo.
Requisições já em andamento podem ter validado antes de uma revogação concorrente;
requisições seguintes leem o estado revogado, sem janela nova de cache.

## Revisão pontual do relógio após lock

A revisão final confirmou que `$now` era fixado antes da espera por
`FOR UPDATE OF d`. A validação agora consulta `time()` após a leitura inicial e
novamente após adquirir o lock. O timestamp explícito do terceiro argumento
permanece determinístico nas duas fases. Renovação, rotação e registro de replay
usam o horário validado após o lock, sem consulta SQL adicional.

Os testes mantêm um lock real enquanto o worker espera e cruzam o limite de
expiração absoluta, inatividade e tolerância do segredo anterior. Os dois
primeiros casos negam renovação sem alterar a linha; o terceiro revoga o replay
com o horário atualizado. Um quarto caso mantém um horário injetado fixo apesar
da passagem do tempo real e verifica o timestamp escrito pela renovação.
A sincronização observa `pg_stat_activity`; logs esperados de slow request dos
workers são distinguidos de erros, e seu exit code também é verificado.

Teste dirigido: 67 assertions PASS no banco descartável
`stridebr_session_clock_review_test`, criado e removido somente para a revisão.
Microbenchmark após o reparo: 30 consultas para 30 validações, zero escritas,
zero transações e um único backend na restauração. A mediana observada nessa
repetição foi 3.951 ms, máximo 43.768 ms; variação de carga local, sem alegação
percentual. Logs: `/tmp/stridebr-clock-domain.log`,
`/tmp/stridebr-clock-measure.json` e `/tmp/stridebr-clock-full-gate.log`.

Navegador após a revisão: login persistente 41 assertions PASS; contratos HTTP
86 assertions PASS; GPS 14 assertions simuladas mais recuperação real PASS.
Logs: `/tmp/stridebr-clock-persistent-browser.log`,
`/tmp/stridebr-clock-http-browser.log`, `/tmp/stridebr-clock-gps-browser.log`.
O primeiro full gate da revisão encontrou o probe PHP temporário do browser
sendo removido durante a varredura de sintaxe; a repetição final é serializada,
com todos os browsers encerrados, em `/tmp/stridebr-clock-complete-gate.log`.

## Configuração e eficiência

Nova configuração opcional: `STRIDEBR_WEB_LOGIN_TOUCH_SECONDS=300`, limitada a
30–900 segundos. Usuário/hash/revogação/expiração continuam verificados em todos
os requests; só a persistência do último uso é espaçada. Renovação/rotação
continua limitada pelo prazo absoluto, sem validade adicional silenciosa.

Defaults existentes: 90 dias de inatividade, 365 dias absolutos, rotação a cada
86400 segundos e tolerância anterior de 60 segundos. Cookies, prefixo __Host-
em HTTPS, hashes e separação da API Mobile permanecem iguais. A inatividade é
contada a partir do último uso persistido: pode encerrar até um intervalo de touch
antes do último uso real completar 90 dias; essa granularidade é conservadora,
não uma extensão do limite. A atividade exibida do dispositivo também tem essa
resolução. O Session Guard tradicional mantém seu TTL existente e seus checks
periódicos; o dispositivo persistente é validado em cada request.

### Medições antes/depois

Mesmo script, PHP do app, PostgreSQL local, token recém-criado e 30 chamadas
consecutivas ao caminho comum de validação, com PDOStatement instrumentado:

| Métrica | Antes | Depois |
| --- | ---: | ---: |
| Statements de validação, total / por chamada | 120 / 4 | 30 / 1 |
| Escritas, total / por chamada | 30 / 1 | 0 / 0 |
| Transações, total / por chamada | 30 / 1 | 0 / 0 |
| Mediana observada no helper | 22.745 ms | 0.735 ms |
| Máximo observado no helper | 51.524 ms | 6.555 ms |
| Backends distintos durante restore + reinclude | 2 | 1 |
| Inicializações PDO em restauração HTTP, probe descartável | Não instrumentado antes | 1 |

A consulta comum antes era: validade + SELECT FOR UPDATE + usuário + UPDATE;
agora é um JOIN com validação de hash, sem transação de escrita. Contagens são
statements executados pelo helper; BEGIN/COMMIT são contados como transações
separadamente. Setup da conexão (quatro SET em um exec), Session Guard periódico,
feature flags e consultas do conteúdo da página não estão nessa contagem. No
caminho comum de web-session, com guard já recente, é uma chamada de validação
por request. Não se deve extrapolar a contagem para todas as páginas.

Os tempos são diagnóstico local, não SLA nem ganho percentual: CPU/I/O de outras
suítes podem variar. As chamadas do microbenchmark compartilham conexão; não
incluem todo o custo HTTP de abrir conexão/PHP. O teste HTTP também mede 15
requests consecutivos e imprime seus tempos, sem baseline HTTP comparável.
Paralelismo é comprovado funcionalmente antes/depois; não foi medida distribuição
comparável de latência paralela. Não há alegação de melhoria percentual.

Reprodução: `docker compose exec -T app php scripts/tests/measure_persistent_login.php`.
O script aceita somente CLI em desenvolvimento, usa usuário descartável e remove
somente a própria fixture. Evidências JSON: `/tmp/stridebr-session-{before-measure,after-measure-final}.json`.

## Retenção e manutenção

Proposta técnica inicial: manter ao menos 90 dias após revogação ou expiração por
inatividade/prazo absoluto. Não é uma decisão definitiva de produto nem uma rotina
já habilitada em produção. Default dry-run, até 1000 dispositivos e 1000 sessões
por lote; máximo configurável 10000 por categoria; retenção aceita 90–3650 dias.
Não há limpeza no carregamento de páginas.

- Dispositivos válidos, inclusive com sessão antiga vinculada, são preservados.
- Revogações/expirações recentes e o hash anterior de dispositivos ainda válidos
  ficam disponíveis para detecção de replay e histórico.
- Dispositivo removido faz FK de sessões virar NULL, preservando histórico recente.
- Sessões antigas sem dispositivo válido só são removidas após a janela de
  retenção e o gc_maxlifetime do runtime CLI; revogação recente também impede remoção.
- A sessão de terminal antigo pode ser removida se seu próprio histórico já venceu.
- Seleção para aplicação usa FOR UPDATE SKIP LOCKED; erros revertem todo o lote.
- Índices existentes de selector/usuário e vinculação de sessões foram mantidos;
  sem migration necessária. Não há evidência local de volume que justifique índice novo.
- Auditoria local agregada após cleanup das fixtures: zero dispositivos existentes;
  isso não representa dados ou crescimento em produção.

```sh
# Inspecionar primeiro; não altera registros.
docker compose exec -T app php scripts/prune_web_sessions.php --dry-run

# Instrução para manutenção futura, não executada sobre dados locais reais/produção.
docker compose exec -T app php scripts/prune_web_sessions.php --apply --retention-days=90 --limit=1000
```

Avaliar a política de auditoria do produto antes de agendar aplicação semanal.
Manter CLI e web com configurações de sessão compatíveis; inspecionar índices e
plano da consulta se o volume real crescer. Os testes destrutivos de retenção
rodaram apenas no banco de integração descartável, com dados artificiais.

## Validação executada

| Comando / suíte | Resultado |
| --- | --- |
| `TERM=xterm ./scripts/test_static.sh` | PASS |
| `STRIDEBR_TEST_DB_NAME=stridebr_alpha_integration_test TERM=xterm ./scripts/test_all.sh` | PASS após revisão do relógio: 42 suítes, 0 falhas, 1636 assertions; 34 migrations, runner idempotente |
| Persistent Login V1, incluído no full gate | PASS: 67 assertions, incluindo corrida real, limites de tempo sob lock e retenção/FK |
| `php scripts/tests/test_persistent_login_v1_static.php` | PASS: 17 assertions |
| Browser persistent_login_v1 | PASS: 41 assertions, incluindo rotação/restore concorrentes, replay, expiração, logout, senha/versão e CSRF |
| Browser session_api_reliability | PASS: 86 assertions; 15 requests HTTP, mediana observada 98.088 ms e máximo 144.555 ms |
| Browser gps_robustness --live | PASS: 14 assertions simuladas + fluxo real PostgreSQL/IndexedDB/reenvio idempotente |
| Browser security_baseline_live_2026 | PASS: desktop/mobile, temas, cookies, CSRF, IDOR e menu; sem uncaught JS ou HTTP 5xx inesperado |
| `composer validate --strict` | PASS; dependências e lock inalterados |
| `git diff --check` | PASS |
| CLI retenção --dry-run | PASS, 0 dispositivos/0 sessões elegíveis, sem aplicação |

Python/browser: `/tmp/stridebr-mobile-venv/bin/python`, Playwright Chromium com
`/usr/bin/brave`, selecionado pelo runner existente. Principais logs:

- `/tmp/stridebr-clock-complete-gate.log`
- `/tmp/stridebr-session-http-legal-final.log`
- `/tmp/stridebr-session-persistent-verified.log`
- `/tmp/stridebr-session-gps-verified.log`
- `/tmp/stridebr-session-security-browser.log`

Falhas intermediárias não foram mascaradas: o teste de Preview esperava texto
puro e foi substituído por assertions de JSON/código/headers sem remover a
checagem 401. O estático GPS foi atualizado para verificar o helper compartilhado.
A fixture HTTP passou a ler suas próprias sessões como www-data. O teste de
corrida limpa o snapshot estatístico do PostgreSQL ao observar o worker esperando
lock; o teste dirigido e a repetição completa validam a sincronização.

## Arquivos, migrations e limites

Lista completa e diff stat ao final. Nenhuma migration adicionada/alterada;
**NO DB SCHEMA CHANGE**, 34 migrations. Sem novas dependências. Nenhum arquivo
pessoal ou dado de produção usado. Fixtures próprias são removidas. `.env` não
foi modificado; somente `.env.example` documenta o touch configurável.

Commit local autorizado após a revisão e os gates; sem push ou deploy. Android, Teams, calendário, Builder e layouts
não foram alterados. O smoke não equivale a teste físico de iOS/Android, GPS real,
tela bloqueada ou PWA instalada; esses pontos continuam pendentes de aparelho.
Autenticação Google real também não foi exercitada nesta rodada. A preparação
para Web Performance V1 inclui as contagens e o benchmark reproduzível, sem
refatoração ampla de renderização.

## Checklist de deploy futuro — somente instruções

- Revisar e publicar código manualmente; build/recreate pelo fluxo normal do serviço.
- Não há migration nova; confirmar que as 34 existentes estão aplicadas.
- Configurar touch somente se necessário; default 300 já funciona sem env adicional.
- Testar login tradicional e persistente, perda de sessão PHP e CSRF renovado.
- Testar dispositivo revogado, logout/outros dispositivos, senha e termos pendentes.
- Verificar JSON 401/403 sem Location em API, e retorno seguro dos formulários HTML.
- Smoke de GPS com retry e idempotência; conferir API Mobile preservada.
- Fazer dry-run da retenção e aprovar política antes de qualquer agendamento --apply.
- Verificar PHP real, runtime gate, upload progress Off, HTTPS/HSTS no TLS edge e logs.
- Produção/Dokploy/HSTS/log review: não verificados nem alterados localmente.

## Git diff --stat

Capturado na preparação do commit; arquivos já rastreados:

```text
 .env.example                                       |   2 +
 SECURITY.md                                        |   8 ++
 public/api/gps-salvar.php                          |   7 +-
 public/api/web-session.php                         |  11 +-
 public/assets/js/gps-recorder.js                   |   7 +-
 scripts/tests/browser_gps_robustness.py            |   5 +-
 scripts/tests/browser_persistent_login_v1.py       |   6 +-
 scripts/tests/test_gps_web_static.php              |   2 +-
 scripts/tests/test_persistent_login_v1.php         | 116 ++++++++++++++++++++-
 scripts/tests/test_persistent_login_v1_static.php  |  16 ++-
 .../tests/test_workout_preview_stability_v1.php    |   7 +-
 src/config/pg_config.php                           |  90 ++++------------
 src/includes/app.php                               |  10 +-
 src/includes/persistent_login.php                  |  96 ++++++++++++-----
 14 files changed, 255 insertions(+), 128 deletions(-)
```

Além desses 14 arquivos, seis arquivos novos são incluídos no commit, totalizando 20 caminhos.

## Arquivos modificados ou criados

```text
.env.example
SECURITY.md
docs/SESSION_API_RELIABILITY_V1.md
public/api/gps-salvar.php
public/api/web-session.php
public/assets/js/gps-recorder.js
scripts/prune_web_sessions.php
scripts/tests/browser_gps_robustness.py
scripts/tests/browser_persistent_login_v1.py
scripts/tests/browser_session_api_reliability.py
scripts/tests/measure_persistent_login.php
scripts/tests/test_gps_web_static.php
scripts/tests/test_persistent_login_v1.php
scripts/tests/test_persistent_login_v1_static.php
scripts/tests/test_workout_preview_stability_v1.php
src/config/pg_config.php
src/includes/app.php
src/includes/http_response.php
src/includes/persistent_login.php
src/includes/session_guard.php
```

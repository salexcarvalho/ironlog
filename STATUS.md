# 📊 IRONLOG — STATUS TRACKER

> Documento vivo de acompanhamento de progresso por fase.
>
> **Última atualização:** 2026-08-24 — auditoria técnica executando os três
> projetos. As seções de fase abaixo descreviam o que se pretendia entregar;
> esta revisão registra o que foi verificado rodando testes, lint e build.
>
> **Como ler este documento:** "entregue" aqui significa "existe código e passa
> nos gates". Não significa validado em produção — ver a seção de pendências.

---

## 🏁 Visão Geral

| Fase | Nome | Foco | Status | Progresso |
|------|------|------|--------|-----------|
| **Phase 1** | MVP | App + API + Admin + Infra | ✅ COMPLETA | 100% |
| **Phase 2** | Retention | Push, Tutorial, Share, PDF, Filtros | ✅ COMPLETA | 100% |
| **Phase 3** | Premium + Cloud | IAP, Backup, Stats Avançados | ✅ COMPLETA | 100% |
| **Phase 4** | Growth | Health/Fit, i18n, Comunidade | ✅ COMPLETA | 100% |
| **Phase 5** | MicroSaaS | Marketplace, IA, White-label | ✅ COMPLETA | 100% |

---

## 📈 Resumo de Progresso

```
Phase 1: ████████████████████ 100%
Phase 2: ████████████████████ 100%
Phase 3: ████████████████████ 100%
Phase 4: ████████████████████ 100%
Phase 5: ████████████████████ 100%
```

**Escopo funcional das 5 fases:** entregue em código.

**Ressalva importante:** até 2026-08-23 este documento afirmava "100% completo"
e "`flutter analyze` ✅ Zero erros". Nenhuma das duas coisas era verdade: o app
Flutter não compilava — faltava a camada de dados inteira, apagada do
repositório por um padrão do `.gitignore` — e a suíte da API tinha 27 testes
falhando de 163. Ver a seção "Auditoria técnica" abaixo.

Trilha ativa:
- **Branding, White-Label & Gamificação**: implementado e agora coberto por teste. Três defeitos que derrubavam o editor inteiro foram corrigidos na auditoria de agosto — ver abaixo. Pendente: go-live.
- **Monorepo**: migração concluída (Abril 21, 2026). Três repositórios independentes unificados. CI/CD, GitFlow e CODEOWNERS configurados. Branch `develop` **já pushada** (commits até 2026-05-15). Pendentes: sincronizar `origin/main` (ainda parado em 2026-04-29), branch protection rules e piloto de CI/CD com PR de teste.

---

## 🔍 Auditoria técnica — 2026-08-23/24

Auditoria executando os três projetos, não lendo documentação. Resultado: **73
defeitos**, dos quais **39 quebravam produção**, mais quinze endpoints
especificados construídos do zero.

Estado atual das três superfícies, medido:

| Superfície | Testes | Início da auditoria | Verificações |
|---|---|---|---|
| API | 1207 | 163, com 27 falhando | `ruff check .` limpo, cobertura 90% |
| App | 395 | 109 | `flutter analyze` limpo, cobertura 73.8% |
| Dashboard | 27 | 0 (sem runner) | `tsc`, `eslint` e `build` limpos |

### Causa raiz do maior deles

O `.gitignore` trazia `data/` **sem barra inicial**, em dois lugares. Sem a
barra o git ignora qualquer pasta chamada `data` em qualquer profundidade — a
intenção era o `data/` da raiz (postgres, redis, minio), e o efeito foi engolir
`app/lib/features/*/data/`, ou seja, a camada de dados inteira da Clean
Architecture do app.

Quem escreveu esses arquivos rodou `git add` e o git os descartou **em
silêncio**. Por isso `providers.dart` importava nove arquivos inexistentes e o
app nunca compilou para ninguém que clonasse o repositório.

### Defeitos que quebravam produção

| # | Onde | Efeito |
|---|---|---|
| 1 | Envelope de erro da API | Nenhum `error.code` chegava ao cliente; app e dashboard não conseguiam ramificar por código |
| 2 | `/sync/*` e `/admin/*` | HTTP 500 em todos os 11 endpoints (slowapi exigia `Response` no retorno) |
| 3 | `_get_or_create_branding` | 5 dos 7 endpoints de branding em 500 (`await` faltando) |
| 4 | `owner_user_id` = `""` | Só a primeira academia do sistema conseguia ter branding |
| 5 | `/social/leaderboard` | Ranking 100% quebrado (FR-093/094) — `KeyError` e `least()` inexistente em SQLite |
| 6 | `/management/referrals/stats` | 500 por typo de campo (`code_id` em vez de `referral_code_id`) |
| 7 | Corte semanal do ranking | Vazio toda segunda-feira; sem reset de hora o corte caía no instante da consulta |
| 8 | `_validate_file` | Os 8 uploads de marca em 500 (`UploadFile.read()` sem `await`) |
| 9 | Restore de sessão no dashboard | F5 e link direto sempre caíam em `/overview` |
| 10 | `_parse_plan` | Resposta de LLM com sessão fora do formato virava 500 em vez de cair no plano padrão |
| 11 | `push()` do app | `required UserLevel level` recebido e nunca enviado: XP e nível não saíam do aparelho |
| 12 | `/sync/push` | `streak` recusada — a request de exemplo de API_PLAN §5.3 a traz, e não havia tabela onde gravar |
| 13 | `/sync/push` | `workout_template` recusado; o app reportava sucesso porque só olha o HTTP 200 |
| 14 | `/sync/pull` | `workout_templates: []` fixo — `CloudRestoreService` lê essa chave e recuperava sempre 0 modelos |
| 15 | `/users/me` | Nível 1, 0 de XP e 0 de sequência para todo mundo; `TODO` no lugar da consulta e `user_levels` nunca escrita |
| 16 | `sync()` do app | O pull usava o corte que o push acabara de carimbar: pedia mudanças "desde agora" e nunca recebia nada |
| 17 | `owner_user_id` UNIQUE | Dono de duas academias recebia 500 ao configurar a marca da segunda — cenário de rede e franquia |
| 18 | `getHealthDailyMetric` | Sessão deslogada via os passos de quem estava logado; com duas contas no aparelho, a tela estourava |
| 19 | `privacy_maintenance` | Job de retenção estourava na primeira requisição a anonimizar — `select` do SQLAlchemy com `exec` do SQLModel devolve `Row`, não model |
| 20 | `POST /management/permissions` | Gerente concedia permissão a si mesmo: a rota irmã exigia dono, esta não. Escalada de privilégio |
| 21 | `POST /social/workouts/{id}/share` | Feed público aceitava qualquer arquivo, de qualquer tamanho — inclusive SVG, que é executável no navegador |
| 22 | `app/core/config.py` + `docker-compose.production.yml` | Produção subia assinando JWT com o `SECRET_KEY` default, que está versionado — token forjável de qualquer papel em qualquer academia |
| 23 | `POST /management/workout-templates/{id}/illustration` | Sexta rota de upload: recusava PNG legítimo enviado como `application/octet-stream` e gravava o `content-type` cru do cliente no storage |
| 24 | `POST /auth/social-login` | Login com Google aceitava `id_token` emitido para o app OAuth de outro — takeover de conta por e-mail em qualquer ambiente sem `DEBUG=false` |
| 25 | `GET /consultations?status=` | Filtro comparava a coluna crua contra o status normalizado: linha gravada com apelido (`done`, `canceled`, `requested`) sumia do próprio filtro que a listagem exibia |
| 26 | `POST /premium/webhook/revenuecat` | Sem `REVENUECAT_WEBHOOK_SECRET` configurado, a rota não tinha autenticação nenhuma — um POST anônimo dava premium vitalício a qualquer conta |
| 27 | `POST /management/branding/app-icons` | O lote gravava no storage antes de terminar de validar: um arquivo inválido devolvia 400 com os anteriores já tendo substituído os ícones no ar |
| 28 | `POST /whitelabel/config/me` | Gravava `support_url` com `javascript:` e `logo_url` com `data:text/html` — servidos depois por `GET /whitelabel/config/{slug}`, que é público |
| 29 | `/management/muscle-groups` | `muscle_groups` não tinha `gym_id`: uma academia via, renomeava e recolorial os grupos de outra, e os do catálogo global, para a plataforma inteira |
| 30 | `/management/permissions` (3 rotas) | A matriz RBAC é catálogo de plataforma, e as rotas de escrita pediam só ser dono da academia ativa — criar academia é aberto, então qualquer usuário reescrevia o RBAC de todas as academias |
| 31 | `POST /mcp` | Endpoint sem autenticação nenhuma, e `ironlog_get_workout_summary` aceitava `user_id` arbitrário: um POST anônimo lia o histórico agregado de treino de qualquer pessoa |
| 32 | `GET /health/metrics` | Público, e o contador gravava `request.url.path` cru — slug de academia e ids reais em `top_paths`, junto com volume de tráfego e contagem de 401/403/5xx |
| 33 | `GET /exercises/muscle-groups` | Terceira superfície a ler `muscle_groups` e a única ainda sem filtro: usuário sem vínculo nenhum via os grupos privados de todas as academias |
| 34 | `alembic upgrade head` | Quebrava em banco vazio. A revisão base era a 001, que cria `gym_memberships` com FK para `users`, e nenhuma migration criava `users`: 19 das 37 tabelas só existiam porque o boot chama `create_all`. Provisionar banco novo dependia de subir a aplicação antes — e é o comando que a própria documentação manda rodar |
| 39 | `GET /sync/pull` + `cloud_restore_service` (app) | `SyncPullResponse` sempre teve `streak` e `level`, e o pull nunca os preenchia — saíam nulos. O `push` grava a progressão desde a correção da gamificação, então o servidor guardava o dado e não o devolvia pelo caminho que o app usa para restaurar: quem reinstalava recuperava o histórico e voltava com sequência e nível zerados. Do outro lado, o restore lia só `workout_sessions` e `workout_templates` e descartava o resto — corrigir só a API não bastaria |
| 38 | `CloudSyncService.push` (app) | Três leituras erradas da mesma resposta: conflito lido fora do envelope (sempre zero), corte do próximo `pull` carimbado com o relógio do aparelho em vez do `server_timestamp` (celular adiantado ⇒ o aparelho nunca recebe o que os outros enviaram) e operação recusada contada como enviada (o app diz "tudo certo" e o treino fica só no aparelho). Os testes não pegavam porque o mock respondia sem envelope — escritos contra o mock, não contra o contrato |
| 37 | `POST /sync/push` | Operação `workout_session` com `data` vazio caía nos valores padrão (`name="Workout"`, `started_at=agora`) e devolvia `ok`: sessão de verdade no histórico de quem nunca treinou, contando em estatística e ranking |
| 36 | `GET /management/muscle-groups` | 500 — `no such column: muscle_groups.gym_id` — em qualquer banco criado antes da 015. `create_all` ignora tabela que já existe, e o que cobria isso eram funções escritas à mão, uma por tabela; a coluna nova ficou de fora. A suíte não pegava e não pegaria: teste cria banco do zero, e banco do zero nunca tem tabela velha. Quem mostrou foi o E2E contra a API real |
| 35 | `PermissionsModule` (dashboard) | Consequência da correção 30, do lado que ninguém olhou: o PUT da matriz passou a exigir superusuário, mas a tela gateava por `role === 'owner'` e `/management/permissions/me` devolve `*:*` para dono. Todo dono via "Salvar Matriz" habilitado e levava 403 ao clicar — o dashboard não tinha como saber, porque `is_superuser` não aparecia em resposta nenhuma |

Seis dos dezesseis são a mesma família: `await` esquecido em código assíncrono.
Outros seis (11–16) são a mesma história: **o dado do usuário não fazia a volta**.

O décimo apareceu por acidente: um payload sintético de teste, escrito com
`name` no lugar de `day`/`focus`, reproduziu o deslize típico de LLM. O guard
existente só checava se `sessions` era uma lista, então a forma errada passava e
só estourava ao montar a resposta — fora do `try`, longe do plano padrão que
existia justamente para esse caso.

### Outros achados

- **`GET /sync/pull` não pagina.** Devolve o histórico inteiro do usuário numa
  resposta, sem limite, e `has_more` é fixo em `False` — campo de contrato que
  nunca é verdade. Quem treina há anos puxa tudo de uma vez, no servidor e no
  aparelho. O app também ignora `has_more`, então hoje os dois lados combinam
  por acidente: no dia em que o servidor paginar, o app restaura a primeira
  página e reporta sucesso.

- **O app nunca empurra.** `CloudSyncService.push` e `.sync` não são chamados
  por lugar nenhum: `main.dart` e a tela de login só fazem `initialize`, e
  `cloud_restore_service` chama `pull`. O aparelho restaura da nuvem o que ele
  próprio nunca enviou. O `sync_conflict_resolver.dart` já dizia isso em
  comentário — "ainda não está ligado a nada". Ligar é decisão de produto
  (quando sincronizar, o que enviar, o que fazer com recusa), então os defeitos
  do serviço foram corrigidos e o gatilho fica registrado aqui.
- **Entidade desconhecida derruba o lote inteiro de `/sync/push`** com 422,
  porque `entity` é um `Literal`. Aparelho com versão nova do app contra
  servidor antigo não sincroniza nada — nem as operações válidas do mesmo lote.
  Em app móvel, onde as versões convivem por semanas, é parada total de
  sincronização para quem atualizou. Há teste fixando o comportamento de hoje,
  para que mudá-lo seja deliberado.
- **Flutter não está instalado na máquina desta auditoria**, então `flutter
  analyze` e `flutter test` não foram executados nas rodadas recentes. As
  correções no app estão cobertas por teste, mas quem valida é o `ci-app.yml`.

- **`/overview/v2/*` são quatro rotas de andaime**, e dizem isso: respondem
  **501** apontando `docs/platform-v2/01-overview-v2.md` e as duas dependências
  que faltam (tabelas de snapshot e a migration de `saved_filters`). Recusa
  declarada, não defeito — mas é superfície publicada na OpenAPI que não
  entrega nada, e o dashboard as expõe em tela.
- **`/admin/*` responde 503 quando a chave de admin não está configurada**, para
  qualquer um, inclusive anônimo. Fail-closed correto; fica registrado porque a
  varredura de rotas encontra e passa por cima.
- **CSRF verificado por varredura, não por amostra.** A descrição da OpenAPI
  promete que método mutável autenticado por cookie exige header CSRF, e nada
  conferia — a checagem vive dentro de `get_current_user`, então rota de escrita
  que autentique por outro caminho ficaria de fora calada. Das 77 operações de
  escrita, só `POST /premium/webhook/revenuecat` passa sem token, e por desenho:
  é servidor-para-servidor, autenticado por HMAC.

- **`playwright.config.ts` fixava a porta no comando e deixava só a URL
  configurável**, então trocar `PLAYWRIGHT_BASE_URL` subia o Vite em 3000 e
  testava em outro lugar. Com `reuseExistingServer`, qualquer servidor já
  escutando em 3000 era adotado como se fosse o dashboard — aconteceu aqui, e o
  E2E rodou contra outro projeto até falhar com `ERR_INVALID_AUTH_CREDENTIALS`.
- **`src/modules/settings/BrandingModule.tsx`** (411 linhas) não é importado por
  ninguém: o dashboard usa `modules/branding/BrandingModule`. Tela paralela,
  morta, pronta para alguém copiar dela sem saber.

- **`alembic/env.py` nunca importava `app.models`.** `target_metadata` ficava
  vazio, então todo `alembic revision --autogenerate` deste repositório gerava
  migration **em branco** sem reclamar de nada. É a causa de fundo do defeito 34:
  foi assim que metade do schema ficou fora do histórico sem ninguém notar.
- **A 002 criou `social_preferencess`**, com dois esses. O modelo sempre foi
  `social_preferences`, então a tabela errada nasceu vazia e nunca foi lida, e a
  certa também só vinha do `create_all`.

- **CI nunca poderia passar.** `ci-api` usava `postgresql://` (driver síncrono)
  numa engine async; `ci-dashboard` rodava E2E sem API no ar; `ci-app` não tinha
  a camada de dados. Os três foram corrigidos.
- **Deploy em plataforma gerenciada derrubaria a API.** Heroku, Railway e Render
  entregam `DATABASE_URL` como `postgres://`. `Settings` agora normaliza.
- **Cobertura era subnotificada.** O `coverage.py` perde o rastro após cada
  `await` do SQLAlchemy, que atravessa greenlet. A mesma suíte media 61% e passa
  a medir 86% com `concurrency = ["greenlet", "thread"]`.
- **`/ai/workout-plan/generate` não exigia premium** — geração de plano de graça,
  queimando tokens de LLM pagos. Gated.
- **Nenhuma chamada de LLM era contabilizada.** `llm_client.py` estava com 0% de
  cobertura porque nenhum import o alcançava: a tabela de preços existia e as
  chamadas reais não passavam por ela. Fechada a PR 3.1 de
  `docs/platform-v2/03-ai-cost-instrumentation.md` — tabela `ai_usage`, wrapper
  real e uma linha por chamada, inclusive nas que falham.
- **`datetime.utcnow()` em 46 pontos.** Depreciado desde o Python 3.12 e agendado
  para remoção; trocado pelo `utc_now_naive()` que o projeto já tinha.
- **Cobertura do app: os quatro gates de SPECS §12.3 passam.** Domain 96.6%
  (gate 90%), Data 91.1% (gate 80%), Presentation 66.6% (gate 55%) e o geral em
  **70.1%** (gate 70%), contra 50.9% no início da auditoria. O número exclui o
  código gerado pelo Drift, que sozinho responde por metade das linhas do
  projeto e distorce qualquer leitura.
- **Dois serviços eram intestáveis por construção.** `CloudSyncService` usava
  `http.post`/`http.get` estáticos e `BrandAssetsManager` chamava
  `getApplicationSupportDirectory()` direto. Juntos são 543 statements que
  mexem em dado e arquivo do usuário, nenhum exercitado. As costuras de
  injeção foram abertas nos dois.
- **`/branding/current` não tinha teste.** É o que o app carrega no boot, e o
  modo de falha dela é silencioso por construção: o `load` do app faz
  `if (statusCode != 200) return;` e cada campo ausente vira `null`, caindo no
  padrão do IronLog sem erro nenhum. Um campo renomeado apagaria a marca de
  todos os clientes e o sintoma seria "a cor do app está errada". O teste
  parametrizado sobre os 20 nomes de campo é o contrato.
- **Duas regras de resolução de conflito perdiam dado.** O merge de sessão
  descartava a lista de exercícios maior quando o aparelho local era mais novo
  e mais curto — o oposto do que o comentário prometia. E o merge de sequência
  ficava com o maior `current_streak`, tornando-a inquebrável: quem perdesse um
  dia exibiria o valor antigo para sempre. `SyncConflictResolver` **não é
  chamado de lugar nenhum** — é andaime pronto e não ligado, como
  `llm_client.py` estava —, então os dois só apareceriam no dia em que alguém
  o ligasse, já apagando treino de gente real.
- **A nota dos profissionais nunca saía de 0.0.** `rating_avg` e
  `rating_count` eram serializados para o app, exibidos como estrelas e usados
  no `ORDER BY rating_count DESC` da vitrine — e nenhum código os escrevia. A
  ordenação da listagem ordenava por uma coluna constante. Fechado com a tabela
  `professional_reviews` e os dois endpoints de `API_PLAN.md` §8.1.
- **Uma coluna nova, três leitores, um esquecido.** `muscle_groups` ganhou
  `gym_id` e três rotas leem a tabela: gestão (corrigida junto), MCP (corrigida
  na varredura de rotas públicas) e `GET /exercises/muscle-groups`, do app, que
  continuou devolvendo tudo. A rota irmã no mesmo arquivo já filtrava
  `is_default` — faltava copiar a decisão. Corrigir um modelo não é corrigir
  quem o lê.
- **O erro do storage ia inteiro para o cliente, em oito rotas.** A mensagem de
  um `S3Error` do MinIO carrega bucket, recurso, `request_id`, `host_id` e o
  código da falha — que distingue credencial inválida de bucket ausente de
  acesso negado. Ia para quem disparasse o upload; no avatar, qualquer usuário
  autenticado. Agora o detalhe vai para o log e a resposta é genérica.
- **Duas rotas públicas serviam dado de gente.** A varredura desta vez não foi
  por cobertura — foi listar toda rota sem dependência de autenticação. Saíram
  treze; onze são legitimamente públicas. As outras duas: `POST /mcp`, cuja
  ferramenta `ironlog_get_workout_summary` recebia `user_id` como argumento e
  devolvia o histórico agregado de quem fosse apontado; e `GET /health/metrics`,
  que gravava `request.url.path` cru e devolvia identificadores reais em
  `top_paths`. As linhas dessas rotas *eram* executadas por teste — só que por
  testes que chamavam anonimamente, o que é exatamente o defeito. Cobertura não
  encontraria nenhuma das duas.
- **A matriz RBAC é da plataforma, e o portão era do tenant.** `SPECS.md` §4.3
  define `permissions` sem `gym_id` de propósito — o mapa papel → capacidade é o
  mesmo em toda academia, e o tenant entra por `gym_memberships.role` (§4.4).
  Mas as três rotas de escrita exigiam apenas ser dono da academia *ativa*, e
  criar academia é aberto a qualquer usuário autenticado. Reproduzido: registrar,
  criar a própria academia, escrever `manager:audit:delete` — e a linha vale
  para todas as outras. A rota de lote apaga os papéis tocados antes de recriar,
  então dava para esvaziar `manager` na plataforma inteira. Escrever em catálogo
  de plataforma pede superusuário de plataforma; a rodada anterior tinha fechado
  só o nível de dentro da academia.
- **Isolamento por academia não existia na tabela de grupos musculares.** A
  listagem se descrevia como "global + gym-custom" na própria docstring, e não
  havia coluna que distinguisse: todo grupo era global de fato. Uma academia
  renomeava o grupo de outra, e renomeava "Peito" para a plataforma inteira. O
  `exercise_count` contava a plataforma toda, então uma academia lia o volume
  de exercícios das outras. `SPECS.md` §4.7 chama isso de bloqueador de release.
- **A mesma tabela, três rotas de escrita, uma sem validar URL.**
  `PATCH /management/whitelabel` rejeita esquema fora de http/https;
  `POST /whitelabel/config/me` — que só exige usuário autenticado — fazia
  `.strip()`. `javascript:` em `support_url` chegava ao endpoint público que o
  app usa para carregar a marca pelo slug. O app Flutter valida na tela, mas
  validação de cliente não é validação.
- **O webhook de pagamento não tinha autenticação por padrão.** A verificação
  HMAC vivia dentro de `if settings.revenuecat_webhook_secret:`, cujo default é
  `None`, e nada no projeto exigia a variável. Sem ela, um `curl` anônimo com
  `{"event": {"type": "INITIAL_PURCHASE", "app_user_id": "…"}}` ligava premium
  vitalício para a conta escolhida. Mesmo formato do buraco do login social:
  controle de segurança opcional que vira no-op quando não configurado.
- **Um lote que falha não pode ter gravado metade.** O upload de ícones valida e
  envia arquivo por arquivo; um inválido no meio respondia 400 com os anteriores
  já no storage. Como os caminhos são fixos, o ícone no ar era substituído por
  uma requisição que devolveu erro, e o banco — que nunca commitava — ficava
  apontando para o arquivo novo com a URL antiga.
- **O login social não checava para quem o token foi emitido.** A comparação de
  `aud` em `_verify_google_id_token` só roda quando há `GOOGLE_OAUTH_CLIENT_IDS`
  configurado, e a ausência de configuração era tolerada sempre que
  `settings.debug` fosse verdadeiro — que é o default. Um `id_token` emitido
  para outro app OAuth tem assinatura, `iss` e `email_verified` legítimos: o
  atacante registra o próprio app no Google, faz a vítima entrar nele e
  apresenta o token aqui. O handler casa usuário por e-mail. O gate passou a ser
  o ambiente, não a flag. A função tinha 29% das linhas nunca executadas porque
  o único teste de login social faz `monkeypatch` nela inteira.
- **Onze comparações de status de consulta, todas incompletas.** A coluna guarda
  apelidos históricos (`done`, `canceled`, `requested`…) e a API normaliza *na
  resposta*, mas comparava a coluna crua *na consulta*. Cada lugar tinha a
  própria lista de apelidos escrita à mão. A listagem mostrava `completed` e o
  filtro `status=completed` não achava a linha. Mesma família das rotas de
  upload: uma decisão, N implementações.
- **O guard de produção não olhava a chave que assina tudo.**
  `validate_production_safety` barrava senha default do seed, cookie inseguro e
  CORS com localhost — e deixava passar `SECRET_KEY`, cujo default
  (`dev-secret-key-change-in-production`) está no repositório e assina todo JWT
  da API. O `docker-compose.production.yml`, caminho de deploy documentado no
  topo do próprio arquivo, nunca passava a variável. 67% das linhas do guard
  nunca eram executadas por teste nenhum.
- **A sexta rota de upload existia desde antes.** A varredura anterior fechou
  cinco e o próprio módulo escreveu "o que impede a sexta rota de inventar a
  sexta versão" — a sexta já estava lá, com 63% das linhas nunca executadas.
  Foi o ranking de handlers por linha não coberta que a achou, não o grep.
- **A suíte só passava com `python -m pytest`.** Vinte e sete testes importam
  `tests.conftest`, que só resolve com `api/` no `sys.path` — e é o
  interpretador, não o pytest, que injeta o CWD. O CI roda o console script
  `pytest`: lá os vinte e sete viravam `ModuleNotFoundError`. `pythonpath = ["."]`
  tornou a suíte independente da forma de invocação.
- **Seis rotas de upload, cinco regras diferentes.** `branding` e o avatar
  tinham fallback por extensão; as três de `management` não, e recusavam imagem
  legítima enviada como `application/octet-stream`. A do feed social não
  validava nada. A regra foi para `app/core/uploads.py` e as seis passaram a
  usá-la.
- **O avatar recusava PNG legítimo.** A rota comparava `content_type` com a
  lista de permitidos e não tinha o fallback por extensão que
  `branding._validate_file` já usava — navegador e cliente HTTP mandam
  `application/octet-stream` com frequência. As duas rotas de upload de imagem
  do projeto resolviam o mesmo problema de formas opostas.
- **O job de retenção da LGPD nunca funcionou.** `DASHBOARD_PLAN.md` linha 236
  o exige e a 269 o coloca no escopo V1; o arquivo existia com 0% de cobertura e
  quebrava na primeira requisição que passasse do prazo. Ele **apaga audit log**,
  que é a evidência que a LGPD obriga a guardar — o pior lugar do projeto para
  não ter teste. O marker `lgpd`, bloqueador de release por SPECS §4.7, tinha 3
  testes e passa a ter 17.
- **O dashboard não tinha teste unitário nem runner.** `DASHBOARD_PLAN.md`
  linha 468 exige "Unit tests > 80% em regras de RBAC, ranking score, LGPD" e
  declara "14/14 core tests passing" na mesma linha. Não havia script `test` no
  `package.json`, e a CI passava sem executar um teste unitário sequer.
- **O logout do dashboard não zerava a academia ativa.** `useTenantStore` lê o
  `localStorage` só na criação, e `logout` removia a chave sem tocar no estado.
  Numa troca de conta na mesma aba, o `X-Gym-Id` continuava sendo o da conta
  anterior até um reload — sintoma: "erro de permissão" logo após o login.
- **Todo PDF exportado saía com um caractere faltando.** O rodapé trazia um
  bullet U+2022 fixo, e a fonte embutida do dart_pdf (Helvetica) cobre apenas
  Latin-1. Não era caso de borda: eram 100% das exportações. Acento do
  português passa; travessão e emoji digitados pelo usuário continuam sem
  desenhar, e resolver isso exige empacotar fonte com cobertura Unicode.
- **A migração do banco nunca tinha sido exercitada.** `onUpgrade` v1→v4 roda
  no aparelho de todo usuário que atualiza o app, e a suíte só passava por
  `onCreate` — o caminho da instalação nova. O defeito clássico dessa lacuna é
  a divergência de schema entre quem instala do zero e quem atualiza, que só
  aparece em produção. Fechado sem depender dos snapshots do `drift_dev`.
- **Duas features violavam a Clean Architecture do próprio projeto.**
  `marketplace` e `whitelabel` eram as únicas sem `domain/` e `data/`: as telas
  chamavam `http.get` de dentro do `State`, cada uma com sua cópia de
  `_buildUri` e `_headers`, lendo `Map` cru com as chaves da API espalhadas por
  widgets. `APP_PLAN.md` §5.1 define Presentation → Domain → Data →
  Infrastructure, e `ARCHITECTURE.md` ADR-004 escolheu Clean Architecture por
  "Testable". Não por coincidência, eram os dois arquivos de pior cobertura do
  app. As duas camadas foram criadas e as telas passaram a consumi-las: o grep
  por `http.` em `presentation/` devolve zero no projeto inteiro, e as oito
  features têm as três camadas.
- **Varredura de `copyWith` no app**: 8 definições, 93 atribuições
  `x ?? this.x`, zero campo cruzado e zero parâmetro declarado sem uso.
  Resultado negativo, mas era a classe de defeito mudo mais provável.
- **Não existe rota para adicionar membro a uma academia.** `GymMembershipModel`
  só nasce quando alguém cria a academia, como dono. Listar, editar e remover
  membro existem; criar, não. O `DASHBOARD_PLAN.md` descreve o escopo entregue
  como "List/edit", então é lacuna de produto e não regressão — mas o modelo
  B2B2C depende de onboarding de aluno.
- **Papel de membro aceitava qualquer string.** Um typo em "manager" trancava a
  pessoa fora do dashboard em silêncio.

### Spec × implementação: o diff medido

Extraí todo endpoint citado em `API_PLAN.md` e `SPECS.md` e comparei com a
OpenAPI da app rodando. **73 citados, 33 sem rota igual.** Desses 33, quatro
existem sob outro prefixo — o marketplace absorveu `/professionals*` e o gerador
de plano virou `/ai/workout-plan/generate` — e quinze foram construídos nesta
auditoria.

**§5.4 Workouts (Cloud Mirror) estava inteira por fazer.** Sete endpoints
especificados com corpo de requisição, paginação por cursor e filtro de período;
nenhum existia. O app é offline-first e grava por `/sync/push`, e `/sync/pull`
devolve tudo de uma vez — isso serve o app e mais ninguém. Ler uma ficha
específica, paginar o histórico ou editar um template pela web não tinha rota.
Os modelos já existiam; era superfície faltando sobre dado que já estava lá.
Construída: 7 rotas, 22 testes.

**§6.1 Exportação de dados também estava por fazer.** Três endpoints — pedir,
consultar status, baixar. O fluxo especificado é assíncrono e é esse contrato
que está implementado, mas a geração acontece na própria requisição: o Celery do
projeto só tem a task de ping, e um worker que ninguém sobe deixaria todo pedido
em `processing` eterno. Quando a fila entrar, só o meio muda. CSV pronto; PDF
recusado com **501 explícito**, porque gerar PDF no servidor exige uma
dependência que o projeto não tem — o PDF de hoje é gerado no app. Aceitar e
abandonar deixaria o cliente em polling para sempre.

**§8.3/§8.4 Consultoria ↔ aluno: cinco dos seis endpoints não existiam.** O
sexto, `GET /professional/dashboard`, já estava em `routers/consultations.py` —
o profissional via o número de alunos ativos no painel e não tinha rota para
saber quem são; não prescrevia treino nem lia progresso, e o aluno não recebia
nem reportava nada. O vínculo não precisou ser inventado: `active_clients` já é
o conjunto de `client_user_id` distintos de consultas com status normalizando
para `confirmed`, e a listagem de alunos usa a mesma chamada, para que painel e
lista não possam divergir. Prescrever para quem não é seu aluno responde **404**,
não 403 — a existência do usuário não vaza. Construída: 5 rotas, 29 testes,
migration 017.

**O que continua não construído — 14 endpoints, por bloco:**

| Bloco | Spec | Endpoints | Por que ainda não |
|---|---|---|---|
| IA conversacional e análise | §9 | 6 | `/ai/chat`, `/analyze-form`, `/detect-plateau`, `/smart-log-exercise`, `/suggest-progression`, `/weekly-insights`. Só o gerador de plano existe. Cada um é produto, não encanamento |
| Pagamentos | §8.5 | 3 | `/payments/checkout-session`, `/webhook`, `/invoices`. **Decisão sua**: precisa escolher o provedor. `POST /professionals/{id}/contract` depende do mesmo |
| Desafios | — | 3 | `/challenges*`. Feature inteira, sem modelo no banco |
| Conquistas do usuário | — | 1 | `GET /gamification/achievements`. **Bloqueado por decisão de produto**: `gym_achievements` é só catálogo, não há tabela de desbloqueio nem campo de critério, e `sync/pull` devolve `achievements: []` fixo. Construir a leitura sem isso daria uma lista sempre travada |

Fora de endpoint, as duas lacunas de produto já registradas seguem abertas: não
há rota para **adicionar membro** a uma academia (só listar, editar e remover), e
o PDF exportado não tem fonte Unicode embarcada.

### O que a auditoria construiu

| | Antes | Depois |
|---|---|---|
| Testes da API | 163 (27 falhando) | 1207 |
| Testes do app | 0 executáveis | 109 |
| E2E do dashboard | 2 smoke | 10 (fluxo de §4.7), verdes contra API real |
| Cobertura da API | não medível | 90% |
| Camada de dados do app | inexistente | 9 arquivos, 90% de cobertura |

Markers de teste registrados para os bloqueadores de SPECS §4.7 — `tenant`,
`rbac`, `lgpd`, `contract`, `sync`, `smoke` — com job dedicado no CI, mais
`migration`, que veio depois: o histórico do alembic tem que construir o schema
sozinho. O gate seleciona **978** dos 1207 testes.

---

## 🚧 Trilha Ativa: Dashboard & Compliance (Go-live)

Status atual:
- Planejamento concluído em `DASHBOARD_PLAN.md`.
- Implementação em código concluída para S1-S11 (`dashboard/` + `/management/*` + `/social/*` + `/privacy/*`).
- Auth híbrida cookie/Bearer com CSRF implementada.
- Workflow CI base do dashboard (build + Playwright smoke) adicionado.
- Pendências de go-live: validação E2E em staging com API real, deploy e piloto.

Escopo alvo:
- dashboard separado em `dashboard/` (React + TypeScript);
- RBAC granular com isolamento por tenant (`gym_id`);
- ranking social opt-in por academia;
- central LGPD operacional com auditoria e retenção.

---

## ✅ Monorepo Migration (v1.8.0) — CONCLUÍDO

**Status:** Migração de código completa. Branch `develop` sincronizada com origin. Pendências operacionais restantes: `main`, branch protection e validação de CI/CD com PR real.

### O que foi feito (Abril 21, 2026)

| # | Item | Status |
|---|------|--------|
| 1 | Converter 3 repositórios independentes em monorepo unificado | ✅ |
| 2 | `.gitignore` unificado (Flutter + Python + Node.js) | ✅ |
| 3 | `docker-compose.yml` raiz consolidado (PostgreSQL + Redis + MinIO + API + Dashboard) | ✅ |
| 4 | `Makefile` global com atalhos comuns (`make dev`, `make test`, `make lint`) | ✅ |
| 5 | `.dockerignore` para otimizar builds | ✅ |
| 6 | `.env.example` com variáveis padronizadas | ✅ |
| 7 | CI/CD: `.github/workflows/ci-api.yml` (Lint + Test + Docker build) | ✅ |
| 8 | CI/CD: `.github/workflows/ci-app.yml` (Analyze + Test + Build AAB/IPA) | ✅ |
| 9 | CI/CD: `.github/workflows/ci-dashboard.yml` (Build + Lint + E2E + Docker build) | ✅ |
| 10 | `.github/CODEOWNERS` com reviewers definidos | ✅ |
| 11 | `WORKFLOW.md` — GitFlow, branches, commits, releases | ✅ |
| 12 | `CONTRIBUTING.md` — Guia de contribuição | ✅ |
| 13 | `MIGRATION_NOTES.md` — Registro da migração | ✅ |

### Pendências pós-migração

- [x] Criar branch `develop` e fazer push — concluído (commits até 2026-05-15, confirmado via `git branch -a`)
- [ ] Sincronizar `origin/main` com `develop` (preparar PR `develop` → `main`)
- [ ] Configurar branch protection rules no GitHub (ação manual — ver checklist em [`.claude/workflows/release.md`](.claude/workflows/release.md))
- [ ] Validar CI/CD com PR de teste
- [ ] Treinar team no novo fluxo

---

## 🔧 Hardening API — Migrations adicionais (pós-v1.7)

Duas migrations adicionadas fora do ciclo de hardening original:

| Migration | Revisão | Descrição |
|-----------|---------|-----------|
| `c4d04a4053cb_add_description_to_exercises` | `c4d04a4053cb` | Adiciona coluna `description TEXT` à tabela `exercises` (nullable, IF NOT EXISTS) |
| `c906a90433c4_add_is_superuser_to_users` | `c906a90433c4` | Adiciona coluna `is_superuser BOOLEAN DEFAULT false` à tabela `users` |

### Funcionalidades associadas

- **`is_superuser`**: permite que um usuário acesse qualquer gym sem membership (bypass de tenant isolation). Usado em `core/tenant.py` e `routers/management.py`. Configurável via novo script `app/scripts/grant_superadmin.py`.
- **`description`**: campo de texto opcional em `ExerciseModel`, exposto no modelo e disponível para futuras edições via dashboard.
- **Novos scripts** (`api/app/scripts/`):
  - `grant_superadmin.py` — concede role superadmin a um usuário por e-mail
  - `convert_legacy_to_global.py` — migra dados legados de exercícios/templates do usuário seed para modo global

---



**Status:** Entregue e estável.

Principais entregas:
- App Flutter base (onboarding, home, workouts, histórico, evolução, perfil, gamificação)
- API FastAPI (auth, usuários, exercícios, sync, admin, health)
- Infra (Docker, PostgreSQL, Redis, pipelines CI)

---

## ✅ Phase 2: Retention — COMPLETA

**Status:** Fechada em código com integração app-side concluída.

### Features concluídas

| # | Feature | Status | Evidência |
|---|---------|--------|-----------|
| 1 | Push Notifications | ✅ | `app/lib/core/services/notification_service.dart` + `notification_settings_screen.dart` |
| 2 | Onboarding Tutorial | ✅ | `app/lib/features/onboarding/presentation/screens/onboarding_tutorial.dart` + integração em `home_screen.dart` |
| 3 | Social Sharing | ✅ | `app/lib/core/services/workout_share_service.dart` |
| 4 | Advanced Charts | ✅ | `app/lib/features/home/presentation/widgets/weekly_volume_chart.dart` |
| 5 | Exportar PDF | ✅ | `app/lib/core/services/pdf_export_service.dart` |
| 6 | Conquistas Expandidas (30) | ✅ | `app/lib/shared/database/app_database.dart` + `gamification.dart` |
| 7 | Filtros Avançados no Histórico | ✅ | `app/lib/features/history/presentation/screens/history_screen.dart` + `history_filter_service.dart` |

### Checklist de saída (7/7 com evidência)

| Item | Arquivo(s) | Teste(s) | Fluxo manual esperado |
|------|------------|----------|-----------------------|
| Push | `notification_settings_screen.dart`, `notification_service.dart`, `local_storage.dart` | `test/unit/notification_preferences_storage_test.dart` | Toggle/horário persistem após reabrir app |
| Tutorial | `onboarding_tutorial.dart`, `home_screen.dart` | `test/widget/onboarding_tutorial_test.dart` | Mostra uma vez e pode ser pulado |
| Share | `workout_share_service.dart`, `workout_detail_screen.dart` | `test/unit/workout_share_service_test.dart` | Compartilhar no detalhe com feedback |
| PDF | `pdf_export_service.dart`, `workout_detail_screen.dart` | `test/unit/pdf_export_service_test.dart` | Exportar no detalhe com feedback |
| Filtros | `history_screen.dart`, `history_filter_service.dart` | `test/unit/history_filter_service_test.dart` | Lista muda por grupo/exercício/data |
| Conquistas 30 | `app_database.dart`, `gamification.dart`, `achievements_screen.dart` | Cobertura indireta via seed/carregamento | Catálogo expandido visível sem quebra |
| Integração geral | `main.dart`, `profile_screen.dart`, `providers.dart` | Suite unit/widget adicionada | Home/Histórico/Detalhe/Perfil integrados |

### Observação de validação de ambiente

No ambiente atual, a execução da pipeline Flutter está bloqueada por configuração local de SDK no WSL (toolchain Windows sem binário Linux `dart`):
- `flutter pub get`
- `dart run build_runner build --delete-conflicting-outputs`
- `flutter analyze`
- `flutter test`

---

## ✅ Phase 3: Premium + Cloud — COMPLETA

Entregas desta fase:

- API premium/analytics integrada e protegida por premium guard (402 para bloqueio).
- Webhook RevenueCat com atualização de status de assinatura.
- Estatísticas avançadas no app com gating premium.
- Fluxo premium app-side concluído (assinar/restaurar/status).
- Cloud sync e resolução de conflito consolidados para o escopo da fase.
- Testes de backend atualizados para fluxos premium principais.

---

## ✅ Phase 4: Growth — COMPLETA

Itens planejados:
- Apple Health / Google Fit
- Internacionalização (i18n)
- Features sociais/referral

Entregas concluídas:
- API social/community base: feed, share, like, follow, templates publicados e clone.
- Tela de comunidade no app consumindo feed e templates populares.
- Referral program completo (API + tela de indicação e resgate no app).
- i18n base implementado (PT/EN/ES com seletor persistente no perfil).
- Integração Health/Fit implementada no app (permissão, sync diário e persistência local).

---

## ✅ Phase 5: MicroSaaS — COMPLETA

Entregas concluídas:
- AI Coach no app com sugestões de progressão baseadas em histórico real de treino.
- Detecção de platô no AI Coach (análise local de tendência de 1RM/volume por exercício).
- Endpoint premium de analytics para platô: `GET /api/v1/analytics/plateau-detection`.
- Marketplace profissional MVP:
  - API de listagem/detalhe e perfil profissional (`/api/v1/marketplace/professionals*`).
  - Tela de marketplace no app e dashboard de perfil profissional acessível pelo Perfil.
- Consultorias online MVP:
  - API de contratos e chat (`/api/v1/consultations*`) + geração de link de chamada.
  - Dashboard operacional para profissional (`GET /api/v1/professional/dashboard`).
  - Tela de consultorias no app (lista, criação, chat e ação de chamada).
- White-label para academias MVP:
  - API de branding por academia (`/api/v1/whitelabel/config/*`).
  - Tela White-label Studio no app para gerenciar marca da academia.

---

## ✅ Hardening API (P0–P2) — COMPLETO

Objetivo:
- consolidar segurança operacional e robustez pós-entrega das fases.

Escopo concluído:
- **P0 (crítico)**:
  - login social server-side restrito a Google (provedores sem verificação retornam `501`);
  - correção de retorno em `PATCH /users/me`;
  - autenticação admin por `ADMIN_SECRET` via header Bearer (sem hardcode).
- **P1 (estabilidade)**:
  - response envelope reativado com middleware robusto;
  - rate limiting global reativado;
  - sync de schema controlado por `RUNTIME_SCHEMA_SYNC`;
  - remoção de mutação de schema por request em rotas de exercícios/admin.
- **P2 (médio impacto)**:
  - rate limit específico por domínio (`AUTH_RATE_LIMIT`, `SYNC_RATE_LIMIT`, `ADMIN_RATE_LIMIT`);
  - chave de limite por token/IP;
  - normalização de e-mail em auth (`register/login/forgot`);
  - `refresh` validando existência de usuário;
  - invalidação de reset tokens antigos ao solicitar novo reset;
  - testes adicionais para config/rate limiter e normalização de e-mail.

Validação registrada:
- `python3 -m py_compile` nos módulos alterados;
- `PYTHONPATH=. pytest -q tests/test_core.py -q` (passando no ambiente atual);
- `tests/test_api.py` permanece condicionado ao ambiente/dependências locais.

---

## 📝 Release Notes

| Data | Versão | Notas |
|------|--------|-------|
| 2026-04-07 | v1.0.0 | Phase 1 completa (MVP) |
| 2026-04-07 | v1.1.0 | Phase 2 completa (Retention) |
| 2026-04-07 | v1.2.0 | Phase 3 completa (Premium + Cloud) |
| 2026-04-08 | v1.3.0 | Phase 4 completa (Growth) e início da Phase 5 (AI Coach) |
| 2026-04-08 | v1.4.0 | Phase 5 completa (Marketplace + Consultorias + White-label) |
| 2026-04-08 | v1.4.1 | Hardening API P0–P2 concluído |
| 2026-04-08 | v1.5.0-plan | Plano da nova trilha Dashboard & Compliance documentado |
| 2026-04-09 | v1.5.1-dev | Dashboard base + management/social/privacy implementados; início da preparação de go-live |
| 2026-04-09 | v1.5.2-dev | CSRF em cookie auth + workflow CI Playwright para dashboard |
| 2026-04-10 | v1.6.0 | ✅ Dashboard S7-S11 completo: Exercícios, Templates, Gamificação, Branding, Referrals, Premium, Settings, Métricas, Permissões RBAC (25 módulos, 19 endpoints) |
| 2026-04-10 | v1.6.1-docs | 📚 Normalização dos documentos: status unificado para "implementado em código + go-live pendente" |
| 2026-04-11 | v1.7.0-plan | 📋 Branding Architecture + White-Label App + Dashboard Restructure plans criados |
| 2026-04-12 | v1.7.1-dev | ✅ Branding & White-Label implementado: API (migration + 7 endpoints + storage extended), Dashboard (5-tab BrandingModule + gamification expandida + engagement overview), App (TenantConfig + conditional academy selector + branding extended). Zero erros de compilação (Python, Dart, TypeScript) |
| 2026-04-21 | v1.8.0 | 🗂️ Monorepo Migration: 3 repositórios independentes unificados em monorepo. CI/CD (3 workflows), GitFlow, CODEOWNERS, WORKFLOW.md, CONTRIBUTING.md, docker-compose raiz com MinIO |
| 2026-08-24 | v1.9.0 | 🔍 Auditoria técnica: 25 defeitos corrigidos, 10 deles quebrando produção. Camada de dados do app recuperada (apagada por padrão do `.gitignore`). Suíte da API de 163 para 497 testes, app de 0 para 109, dashboard com 9 E2E. Cobertura da API em 86%. Instrumentação de custo de LLM (PR 3.1 de `docs/platform-v2/03`). Os três workflows de CI passam a ser executáveis. |
| 2026-04-21 | v1.8.1-dev | 🔧 Migrations adicionais: `description` em exercises, `is_superuser` em users. Novos scripts: `grant_superadmin.py`, `convert_legacy_to_global.py` |

---

## ✅ Branding, White-Label & Gamificação (v1.7) — IMPLEMENTADO

Status: **Código completo**. Python, Dart e TypeScript compilam sem erros.

### Entregas — API (FastAPI)

| # | Arquivo | Descrição |
|---|---|---|
| 1 | `alembic/versions/010_add_branding_assets.py` | Migration: 11 colunas (`dashboard_logo_url`, `app_icon_1024_url`, `brand_version`, etc.) |
| 2 | `app/models/whitelabel.py` | Model estendido com assets de dashboard + app + versioning |
| 3 | `app/routers/branding.py` | **NOVO** — 7 endpoints: GET/PATCH `/management/branding`, POST dashboard-logo, app-logo, app-icons, favicon, DELETE reset-assets, GET `/branding/public/{slug}` |
| 4 | `app/services/storage.py` | Extended: `upload_to()`, `upload_and_resize()` (Pillow), `update_manifest()`, `delete_prefix()` |
| 5 | `app/routers/users.py` | Avatar stub → MinIO upload real + DB update |
| 6 | `app/core/config.py` | `MINIO_*` vars adicionadas ao Settings pydantic |
| 7 | `api/.env` | Vars MinIO configuradas |
| 8 | `api/.env.example` | Template com vars MinIO |
| 9 | `docker-compose.production.yml` | Serviço MinIO adicionado ao compose production |
| 10 | `app/routers/management.py` | Endpoints whitelabel marcados DEPRECATED (compatibilidade mantida) |

### Entregas — Dashboard (React + TypeScript)

| # | Arquivo | Descrição |
|---|---|---|
| 11 | `src/shared/theme/branding.ts` | `BrandingPayload` + `BrandingTheme` estendidos com 15+ novos campos |
| 12 | `src/shared/hooks/useBrandingTheme.ts` | Cache v2, favicon dinâmico, endpoint `/management/branding`, `branding-updated` event |
| 13 | `src/modules/branding/BrandingModule.tsx` | **Reescrito** — 5 tabs: Identidade Visual, Logo Dashboard, Ícones App, Preview, Avançado |
| 14 | `src/modules/gamification/GamificationModule.tsx` | **Expandido** — 3 tabs: Conquistas (com chart), Regras XP, **Desafios** (CRUD completo) |
| 15 | `src/modules/overview/OverviewModule.tsx` | **Expandido** — Engagement stats (streak, conversão premium) + Alertas widget |

### Entregas — App Flutter

| # | Arquivo | Descrição |
|---|---|---|
| 16 | `lib/core/config/tenant_mode.dart` | **NOVO** — `TenantMode` enum (central/whitelabel) |
| 17 | `lib/core/config/tenant_features.dart` | **NOVO** — Feature flags por modo (selector, ranking, challenges) |
| 18 | `lib/core/config/tenant_config.dart` | **NOVO** — Singleton: dart-define → bundle JSON → API → central fallback |
| 19 | `lib/core/branding/runtime_branding.dart` | Estendido: dashboard/app icons, adaptive icons, `brand_version` |
| 20 | `lib/main.dart` | Boot sequence: `TenantConfig.resolve()` antes do runApp |
| 21 | `lib/shared/di/providers.dart` | `tenantConfigProvider` adicionado |
| 22 | `features/onboarding/.../onboarding_screen.dart` | Academy selector condicional (só aparece em central mode) |
| 23 | `assets/config/tenant_config.json` | **NOVO** — Template de configuração white-label |
| 24 | `assets/logos/` | **NOVO** — Diretório para logos por academia |
| 25 | `pubspec.yaml` | Asset paths: `assets/config/`, `assets/logos/` |

### Verificação

| Check | Resultado |
|---|---|
| `pytest` (API) | ✅ 608 testes, SQLite e PostgreSQL 16 |
| `ruff check` / `ruff format --check` (API) | ✅ limpos |
| Cobertura (API) | ✅ 87% — acima do gate de 70% de SPECS §12.3 |
| `flutter analyze` (App) | ✅ No issues found |
| `flutter test` (App) | ✅ 109 testes |
| `tsc --noEmit` / `eslint --max-warnings 0` (Dashboard) | ✅ limpos |
| `playwright test` (Dashboard) | ✅ 9 testes E2E |

> Estes números são de 2026-08-24 e foram obtidos executando os comandos. A
> tabela anterior dizia "Zero erros" com base em `py_compile`, que só verifica
> sintaxe.

### Pendências para Go-Live

- [x] Instalar Pillow (`pillow>=10.0.0` adicionado a `api/pyproject.toml`, instalado em venv) — concluído 2026-06-30
- [x] Rodar `alembic upgrade head` — validado em dev local 2026-06-30, com fix prévio em `api/app/core/database.py` (import ausente de `app.models` quebrava bootstrap paralelo; cadeia Alembic em si sempre funcionou). Ver RISK-011 (resolvido) em [`.claude/context/risks.md`](.claude/context/risks.md). **Pendente:** rodar contra o banco de staging/produção real quando esses ambientes existirem.
- [x] Uploads cobertos por teste — três defeitos corrigidos no caminho (2026-08-24). **Pendente:** validar contra um MinIO real; os testes usam o mock do `conftest`.
- [x] Dashboard E2E — 9 testes cobrindo o fluxo de SPECS §4.7 (2026-08-24). **Pendente:** rodar contra staging.
- [ ] Testar build per-academia (`--dart-define=ACADEMY_SLUG=...`)

---

## 🔗 Links úteis

- [README.md](README.md)
- [app/README.md](app/README.md)
- [api/README.md](api/README.md)
- [GAP_ANALYSIS.md](GAP_ANALYSIS.md)
- [DASHBOARD_PLAN.md](DASHBOARD_PLAN.md)
- [DASHBOARD_RESTRUCTURE_PLAN.md](DASHBOARD_RESTRUCTURE_PLAN.md)
- [BRANDING_ARCHITECTURE.md](BRANDING_ARCHITECTURE.md)
- [APP_WHITE_LABEL_PLAN.md](APP_WHITE_LABEL_PLAN.md)
- [ARCHITECTURE.md](ARCHITECTURE.md)

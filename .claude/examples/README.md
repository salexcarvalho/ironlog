# Examples — Exemplos reais do código

Aponta para código real do repositório como referência de padrão — não copia conteúdo (evita duplicação e desatualização).

## Endpoint bem estruturado (API)

- [`api/app/routers/exercises.py`](../../api/app/routers/exercises.py) — router de domínio simples, bom ponto de partida.
- [`api/app/routers/auth.py`](../../api/app/routers/auth.py) — referência de fluxo de auth (cookies + CSRF), mas **mudanças aqui exigem revisão** (ver [`../permissions.md`](../permissions.md)).

## Teste (API)

- [`api/tests/test_tenant_isolation.py`](../../api/tests/test_tenant_isolation.py) — exemplo do teste mais crítico do projeto (isolamento multi-tenant). Usar como modelo para qualquer endpoint novo que toque dado de tenant.
- [`api/tests/test_auth_cookie_csrf.py`](../../api/tests/test_auth_cookie_csrf.py) — exemplo de teste de CSRF.

## Módulo do Dashboard (React)

- [`dashboard/src/modules/exercises/ExercisesModule.tsx`](../../dashboard/src/modules/exercises/ExercisesModule.tsx) — módulo simples, CRUD básico.
- [`dashboard/src/modules/branding/BrandingModule.tsx`](../../dashboard/src/modules/branding/BrandingModule.tsx) — módulo mais completo, com tabs e upload de assets (ver `ARCHITECTURE.md` seção 17.5).

## Commit

> Conventional Commits — ver [`../context/conventions.md`](../context/conventions.md#commit-standards). Exemplo de formato: `fix(api): corrige isolamento de gym_id em consultations`

## Documentação

- [`docs/setup.md`](../../docs/setup.md) — exemplo de guia de setup auto-suficiente.

## Tela Flutter (App)

- [`app/lib/features/premium/presentation/screens/premium_screen.dart`](../../app/lib/features/premium/presentation/screens/premium_screen.dart) — `ConsumerStatefulWidget` de tamanho moderado (~496 linhas) com boa separação de camadas: injeção de repository via Riverpod (`ref.read(premiumRepositoryProvider)`), estado de loading/erro tratado explicitamente. Bom ponto de partida para entender a integração presentation → domain.

## Migration Alembic (API)

- [`api/alembic/versions/006_hybrid_templates_ai_consultations.py`](../../api/alembic/versions/006_hybrid_templates_ai_consultations.py) — exemplo completo com `upgrade()` e `downgrade()`, helpers de verificação de schema (`_has_column`, `_has_index`), criação de índice em FK e normalização de dados via `sa.text()`. Referência mais completa que uma migration simples de uma coluna só.

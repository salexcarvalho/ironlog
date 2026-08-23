# E2E do dashboard

Cobre o fluxo que `SPECS.md` §4.7 exige: login → troca de tenant → operação de
gestão → auditoria → fluxo LGPD.

## Pré-requisitos

**1. API rodando em `localhost:9500`** — o `vite.config.ts` faz proxy de `/api`
para lá. De `api/`:

```bash
DATABASE_URL="sqlite+aiosqlite:////tmp/e2e.db" \
DATABASE_URL_SYNC="sqlite:////tmp/e2e.db" \
PYTHONPATH=. venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 9500
```

Use um banco descartável: os testes criam grupos musculares que ficam gravados.

**2. Cenário semeado** — um owner com **duas** academias (o teste de troca de
tenant precisa de mais de uma opção):

```bash
TOKEN=$(curl -s -X POST http://127.0.0.1:9500/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"name":"E2E Owner","email":"e2e-owner@example.com","password":"securePassword123!"}' \
  | python3 -c "import sys,json;print(json.load(sys.stdin)['data']['tokens']['access_token'])")

curl -s -X POST "http://127.0.0.1:9500/api/v1/management/gyms?name=Academia%20Alpha&slug=alpha-e2e" \
  -H "Authorization: Bearer $TOKEN" > /dev/null
curl -s -X POST "http://127.0.0.1:9500/api/v1/management/gyms?name=Academia%20Beta&slug=beta-e2e" \
  -H "Authorization: Bearer $TOKEN" > /dev/null
```

Credenciais diferentes: `E2E_EMAIL` e `E2E_PASSWORD`.

## Rodar

```bash
npx playwright test
```

O dashboard sobe sozinho (`webServer` no `playwright.config.ts`).

Se o Chromium do Playwright não tiver build para a sua distribuição — o caso do
Ubuntu 26.04 — aponte para o Chrome do sistema:

```bash
PLAYWRIGHT_CHROME_PATH=/usr/bin/google-chrome npx playwright test
```

## Como a autenticação funciona

O projeto `setup` (`auth.setup.ts`) loga uma vez e grava o estado em
`tests/e2e/.auth/owner.json`; os demais testes o reusam. Logar a cada teste
esbarra no rate limit de `/auth/login`, que é o comportamento correto da API.

`auth-smoke.spec.ts` verifica o comportamento de quem **não** está logado, então
descarta esse estado explicitamente com `test.use({ storageState: ... })`.

## O que cada teste cobre

| Teste | Verifica |
|---|---|
| login leva ao overview | O dashboard falou com a API, não só renderizou a rota |
| troca de tenant | O header `X-Gym-Id` da próxima chamada muda — é ele que isola o tenant |
| operação persiste | Criar grupo muscular e reencontrá-lo **após recarregar**, provando que foi ao banco |
| auditoria carrega | `/privacy/audit-logs` responde e a tela monta |
| central LGPD | `/privacy/requests` responde e a tela monta |
| nenhuma tela 5xx | Navega por 13 módulos coletando respostas ≥500 |

# Testes — IronLog

## Visão Geral

| Sub-projeto | Framework | Localização | Comando |
|-------------|-----------|-------------|---------|
| API | pytest + httpx | `api/tests/` | `make test` |
| Dashboard | Playwright | `dashboard/tests/e2e/` | `npm run test:e2e` |
| App | flutter test | `app/test/` | `flutter test` |

## API (pytest)

### Executar testes

```bash
cd api
source .venv/bin/activate

make test          # Todos os testes
make test-cov      # Com relatório de cobertura
```

### Estrutura

```
api/tests/
  test_api.py              # Testes de endpoints gerais
  test_auth_cookie_csrf.py # Testes de auth com cookies e CSRF
  test_core.py             # Testes de lógica de negócio
  test_tenant_isolation.py # CRÍTICO: isolamento multi-tenant
```

### Cenários obrigatórios

- Caminho feliz com dados válidos
- 401 sem autenticação
- 403 com permissão insuficiente
- 422 com input inválido
- Tenant isolation: gym_id A não acessa dados de gym_id B
- CSRF: POST sem token retorna erro

### Criando novos testes

```python
# Padrão do projeto
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_nome_do_cenario(client: AsyncClient, auth_headers: dict):
    response = await client.get("/api/v1/endpoint", headers=auth_headers)
    assert response.status_code == 200
```

## Dashboard (Playwright)

### Executar testes

```bash
cd dashboard
npm run test:e2e           # Todos os testes E2E
npx playwright test --ui   # Interface visual
```

### Estrutura

```
dashboard/tests/e2e/
  *.spec.ts  # Arquivos de teste Playwright
```

## App Mobile (flutter test)

### Executar testes

```bash
cd app
flutter test              # Todos os testes
flutter test --coverage   # Com cobertura
```

### Estrutura

```
app/test/
  unit/    # Testes unitários de lógica
  widget/  # Testes de componentes Flutter
```

## Regras

- Testes não devem depender de banco de produção
- Usar fixtures e mocks para serviços externos
- Testes devem ser isolados entre si
- Novos cenários obrigatórios após cada bugfix (regressão)

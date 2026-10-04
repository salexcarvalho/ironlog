# Guia de Contribuição - IronLog

Obrigado por considerar contribuir para o IronLog! Este documento descreve como contribuir de forma efetiva.

---

## 📋 Tabela de Conteúdo

1. [Code of Conduct](#code-of-conduct)
2. [Setup Local](#setup-local)
3. [Fluxo de Contribuição](#fluxo-de-contribuição)
4. [Standards de Código](#standards-de-código)
5. [Testing](#testing)
6. [Commit & Push](#commit--push)
7. [Pull Request](#pull-request)

---

## Code of Conduct

- Seja respeitoso com todos
- Não tolerar discriminação, harassment ou abuso
- Reportar comportamento inapropriado aos maintainers

---

## Setup Local

### Pré-requisitos

- **Git** 2.30+
- **Flutter** 3.27+ (para app)
- **Python** 3.12+ (para API)
- **Node.js** 22+ (para dashboard)
- **Docker** 24+ (para infra)
- **Make** (para atalhos)

### Instalação

```bash
# 1. Clone o repositório
git clone https://github.com/salexcarvalho/IronLog.git
cd IronLog

# 2. Instale dependências de todos os workspaces
make install

# 3. Inicie os serviços (opcional para dev local)
make infra
```

### Desenvolvimento Local

```bash
# Start all services (PostgreSQL, Redis, MinIO, API, Dashboard, App)
make dev

# Ou inicie separadamente:
make infra              # Docker services
cd api && make run      # Start API
cd dashboard && npm run dev   # Start Dashboard
cd app && flutter run   # Start App
```

---

## Fluxo de Contribuição

### 1. Crie uma Feature Branch

```bash
git checkout develop
git pull origin develop

# Criar branch com prefixo do projeto
git checkout -b feature/app/my-feature
# ou
git checkout -b feature/api/my-feature
# ou
git checkout -b feature/dashboard/my-feature
```

### 2. Faça as Alterações

```bash
# Edite arquivos, implemente sua feature

# Teste localmente
make test          # Todos os testes
make test-app      # Apenas app
make test-api      # Apenas API
make test-dash     # Apenas dashboard
```

### 3. Commit com Mensagens Claras

```bash
# Siga convenções de commits
git commit -m "feat(app): add offline sync feature"
git commit -m "test(app): add unit tests for sync"
git commit -m "docs: update sync documentation"
```

Veja [WORKFLOW.md](WORKFLOW.md#-convenções-de-commits) para detalhes sobre formato de commits.

### 4. Push e Abra um PR

```bash
git push origin feature/app/my-feature
```

Vá ao GitHub e abra um Pull Request de sua branch para `develop`.

### 5. Aguarde Code Review

- Ao menos um reviewer irá avaliar
- CI/CD rodarão automaticamente
- Faça mudanças se solicitado

### 6. Merge

Após aprovação, seu PR será mergeado em `develop` automaticamente.

---

## Standards de Código

### App (Flutter)

```dart
// ✅ BOM
class WorkoutNotifier extends Notifier<WorkoutState> {
  @override
  WorkoutState build() => const WorkoutState.initial();

  Future<void> startWorkout(String gymId) async {
    // implementation
  }
}

// ❌ RUIM
class WorkoutNotifier {
  void startWorkout() {
    // unclear
  }
}
```

**Regras:**
- Use Clean Architecture (features com data/domain/presentation)
- Type-safe: evite `dynamic` e `var` sem tipo
- Nomeação: camelCase para variáveis, PascalCase para classes
- Comments: apenas para lógica complexa
- Máximo 100 caracteres por linha

**Analyzer:**
```bash
cd app && flutter analyze
```

### API (Python)

```python
# ✅ BOM
@router.post("/users", response_model=UserResponse)
async def create_user(
    request: CreateUserRequest,
    db: AsyncSession = Depends(get_session),
    current_user: UserModel = Depends(get_current_user),
) -> UserResponse:
    """Create a new user."""
    # implementation

# ❌ RUIM
@router.post("/users")
def create_user(request):
    # unclear
    pass
```

**Regras:**
- PEP 8: snake_case para variáveis e funções
- Type hints obrigatórios
- Docstrings para funções públicas
- Máximo 100 caracteres por linha

**Linters:**
```bash
cd api
ruff check .
mypy . --ignore-missing-imports
```

### Dashboard (React)

```typescript
// ✅ BOM
interface WorkoutListProps {
  gymId: string;
  onSelect: (id: string) => void;
}

export function WorkoutList({ gymId, onSelect }: WorkoutListProps) {
  const { data } = useWorkouts(gymId);
  return <div>{/* JSX */}</div>;
}

// ❌ RUIM
export function WorkoutList(props) {
  return <div>{/* JSX */}</div>;
}
```

**Regras:**
- TypeScript obrigatório (type-safe)
- PascalCase para componentes
- camelCase para variáveis/funções
- Props com interface TypeScript
- React Hooks (functional components)
- ESLint + Prettier

**Linters:**
```bash
cd dashboard
npm run lint
```

---

## Testing

### App (Flutter)

```dart
void main() {
  group('WorkoutNotifier', () {
    test('should initialize with empty state', () {
      final notifier = WorkoutNotifier();
      expect(notifier.build(), isA<WorkoutStateInitial>());
    });

    test('should start workout', () async {
      // arrange
      // act
      // assert
    });
  });
}
```

**Run:**
```bash
cd app && flutter test --coverage
```

**Coverage:**
- Mínimo 70% de cobertura
- `app/coverage/` será gerado

### API (Python)

```python
@pytest.mark.asyncio
async def test_create_user(db: AsyncSession) -> None:
    # arrange
    request = CreateUserRequest(name="John", email="john@example.com")

    # act
    response = await create_user(request=request, db=db)

    # assert
    assert response.id is not None
    assert response.name == "John"
```

**Run:**
```bash
cd api && pytest tests/ -v --cov=app --cov-report=html
```

**Coverage:**
- Mínimo 70% de cobertura
- Report: `api/htmlcov/index.html`

### Dashboard (React)

```typescript
import { test, expect } from '@playwright/test';

test('should login successfully', async ({ page }) => {
  await page.goto('http://localhost:3000/login');
  await page.fill('input[name="email"]', 'test@example.com');
  await page.fill('input[name="password"]', 'password');
  await page.click('button[type="submit"]');
  await expect(page).toHaveURL('/dashboard');
});
```

**Run:**
```bash
cd dashboard && npm run test:e2e
```

### Atualizando os tipos da API (OpenAPI typegen)

Os tipos TypeScript em `dashboard/src/infra/api-schema.d.ts` são gerados a partir
do snapshot `dashboard/openapi.json` via [`openapi-typescript`](https://openapi-ts.dev).
Ao adicionar/alterar endpoints na API:

```bash
# 1) Regenere o snapshot a partir do FastAPI
cd api && python -c "import json, sys; sys.path.insert(0, '.'); \
  from unittest.mock import MagicMock; sys.modules['app.services.storage']=MagicMock(); \
  from app.main import app; print(json.dumps(app.openapi(), indent=2, sort_keys=True))" \
  > ../dashboard/openapi.json

# 2) Regenere os tipos
cd ../dashboard && npm run typegen

# 3) Commit ambos: openapi.json e src/infra/api-schema.d.ts
```

Use `import type { paths, components } from './infra/api-schema'` (ou os
re-exports em `infra/apiTypes.ts`, incluindo o helper `Envelope<T>`) ao
adicionar novos call sites — evite manter `types.ts` paralelos.

---

## Commit & Push

### Antes de Fazer Commit

```bash
# 1. Rodar testes localmente
make test

# 2. Rodar linters
make lint

# 3. Revisar mudanças
git diff

# 4. Stage mudanças
git add .

# 5. Commit com mensagem clara
git commit -m "feat(app): add offline sync"
```

### Push

```bash
git push origin feature/app/my-feature
```

---

## Pull Request

### Descrição do PR

```markdown
## Descrição
Brief description of changes.

## Tipo de Mudança
- [ ] Feature
- [ ] Bug Fix
- [ ] Documentation
- [ ] Refactor

## Related Issue
Closes #123

## Testing
- [ ] Unit tests added
- [ ] E2E tests added
- [ ] Local testing passed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Comments added for complex logic
- [ ] Documentation updated
- [ ] No new warnings generated
```

### Expectativas

- **CI/CD:** Todos os checks devem passar (✓)
- **Coverage:** Mínimo 70%
- **Linters:** Sem erros
- **Code Review:** Pelo menos 1 aprovação
- **Size:** PRs pequenas são preferidas (< 400 lines)

### Review Feedback

Se receber feedback:

1. Leia o comentário cuidadosamente
2. Faça as mudanças necessárias
3. Commit com `git commit -m "refactor: address review feedback"`
4. Push `git push origin feature/app/my-feature`
5. Marque como "Ready for review" no GitHub

---

## Dúvidas?

- Leia [WORKFLOW.md](WORKFLOW.md) para detalhes de GitFlow
- Consulte documentação em `docs/`
- Abra uma issue para discussões

---

**Obrigado por contribuir! 🎉**

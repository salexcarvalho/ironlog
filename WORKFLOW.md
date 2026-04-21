# IronLog Monorepo - GitFlow & Workflow

## 📋 Visão Geral

Este documento descreve o fluxo de trabalho (GitFlow), convenções de commits, branches e o processo de releases do projeto IronLog.

---

## 🌳 Estrutura de Branches

```
main                          ← Production (release-ready)
│
├── tag: v1.0.0-app
├── tag: v0.1.0-api
├── tag: v0.1.0-dashboard
│
└─► develop                   ← Integration (próxima release)
    │
    ├── feature/app/workout-logging
    ├── feature/api/ai-recommendations
    ├── feature/dashboard/metrics-charts
    │
    ├── fix/app/auth-token-issue
    ├── fix/api/postgres-connection
    │
    ├── fix/dashboard/form-validation
    └── chore/update-dependencies
```

---

## 📌 Tipos de Branches

| Branch | Origem | Merge para | Propósito | Exemplo |
|--------|--------|-----------|----------|---------|
| `main` | — | — | Production (deployável) | — |
| `develop` | main | main | Integration/staging | — |
| `feature/{project}/{name}` | develop | develop | Nova feature | `feature/app/offline-sync` |
| `fix/{project}/{name}` | develop | develop | Bug fix | `fix/api/jwt-expiration` |
| `chore/{name}` | develop | develop | Refactoring, deps | `chore/update-deps` |
| `hotfix/{name}` | main | main + develop | Crítico em produção | `hotfix/security-patch` |
| `release/{version}` | develop | main + develop | Preparação de release | `release/v1.0.0` |

---

## 🚀 Fluxo de Desenvolvimento

### Cenário 1: Nova Feature

```bash
# 1. Atualizar local
git checkout develop
git pull origin develop

# 2. Criar branch de feature
git checkout -b feature/app/workout-logging

# 3. Desenvolver, testar
# ... faz as mudanças ...
git add .
git commit -m "feat(app): add workout logging feature with offline support"

# 4. Push
git push origin feature/app/workout-logging

# 5. Abrir PR no GitHub (de feature/app/* para develop)
# → Descrever mudança
# → Aguardar review
# → CI/CD rodará automaticamente (ci-app.yml)

# 6. Após aprovação, merge em develop (GitHub web)
# (usar squash ou rebase-and-merge para manter histórico limpo)

# 7. Deletar branch local
git checkout develop
git pull origin develop
git branch -d feature/app/workout-logging
```

### Cenário 2: Bug Fix

```bash
# Fluxo idêntico ao feature, mas em fix/{project}/{name}

git checkout develop
git pull origin develop
git checkout -b fix/api/jwt-expiration

# ... fazer fix ...
git commit -m "fix(api): resolve JWT token expiration in refresh endpoint"

git push origin fix/api/jwt-expiration
# → Abrir PR
# → Merge após aprovação
```

### Cenário 3: Hotfix (Produção)

```bash
# 1. Hotfix sai de main (não de develop)
git checkout main
git pull origin main
git checkout -b hotfix/security-patch

# 2. Fazer fix
git commit -m "fix(api): patch SQL injection vulnerability [SECURITY]"

# 3. Merge em main
git push origin hotfix/security-patch
# → Abrir PR para main (reviewers: +2)
# → Merge com tag v1.0.1

git tag -a v1.0.1 -m "Security hotfix: SQL injection patch"
git push origin v1.0.1

# 4. IMPORTANTE: Merge de volta em develop
git checkout develop
git pull origin main
git merge main
git push origin develop
```

### Cenário 4: Release Planning

```bash
# Quando develop tem features prontas para produção

# 1. Criar release branch
git checkout develop
git pull origin develop
git checkout -b release/v1.1.0

# 2. Bump versions
# - app/pubspec.yaml → version: 1.1.0+2
# - api/pyproject.toml → version = "1.1.0"
# - dashboard/package.json → "version": "1.1.0"

# 3. Update CHANGELOG.md (optional)

# 4. Commit
git add .
git commit -m "chore: bump version to v1.1.0"

git push origin release/v1.1.0

# 5. Testing em staging (QA valida)
# → Deploy da release/* branch para staging environment
# → QA testa

# 6. Se tudo bem, merge em main
# → PR: release/v1.1.0 → main
# → Merge + Tag

git tag -a v1.1.0 -m "Release v1.1.0: new features (workouts, AI, dashboard improvements)"
git push origin v1.1.0

# 7. Merge de volta em develop
git checkout develop
git pull origin main
git merge main
git push origin develop
```

---

## 📝 Convenções de Commits

### Formato

```
type(scope): message [ticket-id]

# Exemplo
feat(app): add offline sync queue for workouts
fix(api): resolve JWT token expiration bug [TASK-123]
test(dashboard): add E2E tests for login flow
chore: update dependencies across all workspaces
```

### Tipos Permitidos

- **feat**: nova funcionalidade
- **fix**: correção de bug
- **test**: testes
- **docs**: documentação
- **chore**: build, deps, config, refactoring
- **refactor**: refatoração sem mudança de comportamento
- **perf**: otimização de performance
- **ci**: mudanças em CI/CD

### Boas Práticas

✅ **BOM**
```bash
git commit -m "feat(app): add offline sync queue for workouts"
git commit -m "fix(api): resolve JWT token expiration in refresh endpoint [BUG-456]"
git commit -m "test(dashboard): add E2E tests for login flow"
```

❌ **RUIM**
```bash
git commit -m "Update stuff"
git commit -m "Fix bug"
git commit -m "Changes"
```

---

## 🔍 Code Review & Merge

### Regras de Merge em GitHub

**Para `main` branch:**
- Mínimo 2 aprovações de reviewers
- CI/CD deve estar green ✓
- Require branches to be up to date
- Require merge queue (para evitar race conditions)

**Para `develop` branch:**
- Mínimo 1 aprovação de reviewer
- CI/CD deve estar green ✓
- Allow auto-merge (squash or rebase)

### Processo de Code Review

1. **Abrir PR:** Descrever mudança, listar commits
2. **CI/CD:** Esperar pipelines passarem
3. **Review:** Pelo menos 1 reviewer aprova
4. **Merge:** Manter histórico limpo
   - Use **squash** para múltiplos commits pequenos
   - Use **rebase** para features com histórico importante
   - Evitar **merge commits** (use rebase)

---

## 📦 Versionamento

### Estratégia: Independente por Projeto

Cada projeto tem sua própria versão semântica, pois têm ciclos de release diferentes:

| Projeto | Formato | Exemplo | Incremento |
|---------|---------|---------|-----------|
| **App** | `X.Y.Z+N` | `1.0.0+1` | Build number incrementa a cada release |
| **API** | `X.Y.Z` | `0.1.0` | Semântico (major.minor.patch) |
| **Dashboard** | `X.Y.Z` | `0.1.0` | Semântico (major.minor.patch) |

### Tags Git

```bash
# Release individual
git tag v1.0.0-app       # Release do app
git tag v0.1.0-api       # Release da API
git tag v0.1.0-dashboard # Release do dashboard

# Release coordenada (opcional)
git tag v1.0.0-release   # Múltiplos projetos simultaneamente
# Descrição: "Release v1.0.0: app v1.0.0, api v0.1.0, dashboard v0.1.0"
```

### Bumping Versions

```bash
# Exemplo para App
cd app && vim pubspec.yaml
# Mudar: version: 1.0.0+1 → version: 1.0.1+2

# Exemplo para API
cd api && vim pyproject.toml
# Mudar: version = "0.1.0" → version = "0.1.1"

# Exemplo para Dashboard
cd dashboard && vim package.json
# Mudar: "version": "0.1.0" → "version": "0.1.1"

# Commit
git add . && git commit -m "chore: bump versions for release"
```

---

## 🎯 Release Checklist

Quando preparar uma release:

- [ ] Feature branch merged em develop
- [ ] Todos os testes passando (CI/CD ✓)
- [ ] Documentação atualizada
- [ ] Version bumped (`pubspec.yaml`, `pyproject.toml`, `package.json`)
- [ ] CHANGELOG.md atualizado (opcional)
- [ ] Release branch criada e testada em staging
- [ ] QA sign-off
- [ ] Merged em main com tag
- [ ] Tag pushed
- [ ] Merged de volta em develop
- [ ] Deploy para produção

---

## 🚨 Troubleshooting

### Desfazer um merge acidental

```bash
# Se já foi feito push
git revert <commit-hash>

# Se ainda não foi feito push (local)
git reset --hard HEAD~1
```

### Recuperar um branch deletado

```bash
git reflog
git checkout -b <branch-name> <reflog-hash>
```

### Limpar histórico de remotes antigos

```bash
git remote prune origin
```

---

## 📖 Referências

- [Git Flow by Atlassian](https://www.atlassian.com/git/tutorials/comparing-workflows/gitflow-workflow)
- [Conventional Commits](https://www.conventionalcommits.org/)
- [Semantic Versioning](https://semver.org/)

---

**Última atualização:** 2026-04-21

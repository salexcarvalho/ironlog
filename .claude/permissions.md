# Permissões — IronLog

> Consolidado de [`AGENTS.md`](../AGENTS.md) (Allowed/Restricted Changes) e `.codex/config/permissions.md` (mesma política, espelhada para o Codex CLI). As duas devem ficar em sincronia — se atualizar uma, atualizar a outra.

## Arquivos que o Claude pode editar livremente

- Novas rotas API dentro de routers existentes
- Novas telas Flutter dentro de feature modules existentes
- Novos componentes do dashboard dentro de módulos existentes
- Testes (novos ou atualizados)
- Documentação (`docs/`, READMEs, `.claude/context/`)
- Novas migrations Alembic (nunca editar as existentes)
- Seeds (desde que idempotentes)
- Dependências com bump semver não-breaking

## Arquivos que exigem confirmação antes de editar

| Arquivo/área | Motivo |
|---|---|
| `api/app/core/` | Qualquer mudança de core module |
| `api/app/core/tenant.py` | Isolamento multi-tenant — vazamento entre academias é crítico |
| `api/app/core/config.py` | Settings e env vars |
| `api/app/routers/auth.py` | Fluxo de auth é security-critical |
| `dashboard/src/infra/` | Cliente API e auth state |
| `app/lib/core/` | DI e routing do Flutter |
| `api/alembic/versions/*` (existentes) | Migrations passadas nunca são editadas — já bloqueado em [settings.json](settings.json) |

## Arquivos que nunca devem ser alterados sem autorização explícita do usuário

- Qualquer arquivo `.env` (real, não `.env.example`)
- `docker-compose.production.yml` e infraestrutura de produção
- CI/CD (`.github/workflows/`) sem revisão

## Ações que precisam de aprovação humana

- `make db-reset` — destrói o banco (DEV only, mesmo assim confirmar)
- `git push` / `git push --force`
- `git commit` automático (sempre mostrar diff antes)
- Deletar qualquer arquivo
- Editar migration já existente em `api/alembic/versions/`
- Instalar pacotes globalmente

## Comandos permitidos sem confirmação (read-only / build / test)

```
make test, make lint, make format, make dev, make run, make infra
npm run dev, npm run build, npm run lint, npm run test:e2e
flutter run, flutter test, flutter analyze, flutter build apk
pip install / npm install / flutter pub get
git status, git log, git diff
```

## Negado sempre

- Ler conteúdo de `.env` (bloqueado via `deny` em [settings.json](settings.json))
- Commitar secrets ou credenciais
- `rm -rf` em diretórios do projeto

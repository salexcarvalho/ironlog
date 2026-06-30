# Ignore — IronLog

> O que está fora do contexto direto do Claude e por quê. Complementa [`.claudeignore`](../.claudeignore) (raiz do repo, controla o que é indexado) e o bloco `deny` de [settings.json](settings.json) (controla o que pode ser lido/editado).

## `.claudeignore` (raiz)

Diretórios e artefatos de build/dependência excluídos da indexação:

```
data/, app/build/, api/venv/, api/assets/, api/backups/, api/ironlog_api.egg-info/
dashboard/node_modules/, dashboard/dist/, dashboard/test-results/
app/android/, app/ios/, app/linux/, app/.dart_tool/
__pycache__/, **/*.pyc, *.log, *.sock, *.pid, *.dump, .git/
```

Motivo: artefatos gerados, dependências instaladas e binários — não fazem parte do código-fonte editável e poluiriam o contexto.

## Bloqueado por `settings.json` (`permissions.deny`)

```
Read(.env), Read(**/.env), Read(**/.env.*)
Read(**/*secret*), Read(**/*token*), Read(**/*credential*)
Edit(api/alembic/versions/*)
```

Motivo: prevenir exposição acidental de secrets e edição de migrations já aplicadas.

## Outras pastas não cobertas por `.claudeignore` mas geralmente irrelevantes para tarefas de código

- `sessions/`, `results/` — histórico de sessões/auditorias, só ler quando a tarefa exigir contexto de uma sessão anterior específica.
- `*_PLAN.md`, `*_REPORT.md` na raiz (ex: `DASHBOARD_UPDATE_PLAN.md`, `AGENTOPS_REPORT.md`) — documentos de planejamento histórico, não fonte de verdade de código atual. Preferir `STATUS.md` e `ARCHITECTURE.md` para estado atual.

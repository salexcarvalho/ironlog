# Deploy

> Fonte completa: [`../context/commands.md`](../context/commands.md#deploy) e [`../agents/devops-agent.md`](../agents/devops-agent.md), [`../agents/release-agent.md`](../agents/release-agent.md).

```bash
# Docker (de api/)
make infra          # docker compose up -d (PostgreSQL + Redis)
make down-infra      # docker compose down
make infra-logs      # docker compose logs -f
make infra-status    # docker compose ps (alias: make ps)

# Produção (de api/)
docker compose -f docker-compose.production.yml up -d
docker compose -f docker-compose.production.yml down
docker compose -f docker-compose.production.yml logs -f
```

TODO: pipeline de CI/CD para deploy automatizado não está configurado ainda (ver `context/commands.md`). Checklist completo de release: [`../agents/release-agent.md`](../agents/release-agent.md).

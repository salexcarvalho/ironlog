# Skill: Deployment Review

## Purpose
Verificar prontidão do IronLog para deploy: checklist de segurança, configurações, migrations pendentes e rollback plan.

## When to Use
- Antes de qualquer deploy em staging ou produção
- Ao revisar mudanças de infraestrutura
- Ao atualizar docker-compose.production.yml

## Required Context
- Branch e commits a serem deployados
- Ambiente alvo (staging / produção)
- Migrations pendentes

## Inputs
- Lista de mudanças (git log)
- Ambiente alvo
- Janela de manutenção (se aplicável)

## Pre-Deploy Checklist

### 1. Code
- [ ] Testes passando (`make test`, `npm run test:e2e`)
- [ ] Lint sem erros (`make lint`, `npm run lint`)
- [ ] Build sem erros (`npm run build`, `docker build`)
- [ ] Sem secrets hardcoded (grep por tokens, senhas, chaves)

### 2. Database
- [ ] Migrations testadas (upgrade + downgrade)
- [ ] Backup realizado (`make db-backup`)
- [ ] Script de rollback de dados preparado (se necessário)

### 3. Configuration
- [ ] Variáveis de ambiente corretas no ambiente alvo
- [ ] `SECRET_KEY` e `JWT_SECRET_KEY` configurados (não placeholder)
- [ ] `CORS_ORIGINS` configurado corretamente
- [ ] Redis e PostgreSQL acessíveis

### 4. Security
- [ ] `DEBUG=false` em produção
- [ ] Headers de segurança no Nginx configurados
- [ ] Rate limiting ativo
- [ ] HTTPS ativo (não HTTP)

### 5. Rollback Plan
- [ ] Saber como reverter o deploy
- [ ] Tag do docker image anterior identificada
- [ ] Backup do banco disponível

## Deploy Steps
```bash
# Ver ROLLOUT_RUNBOOK.md no dashboard para deploy completo
```

## Post-Deploy Validation
- [ ] Health check: `GET /api/v1/health` retorna 200
- [ ] Login funciona
- [ ] Dashboard carrega
- [ ] Logs sem erros críticos

## Output Format

```
## Deployment Review — [Data] — [Ambiente]

### Pre-Deploy Checklist
- [x] Item verificado
- [ ] Item PENDENTE

### Risks
- [risco e mitigação]

### Rollback Plan
- [passos concretos]

### Decision: APPROVED / BLOCKED
Motivo: [se bloqueado]
```

## Safety Rules
- Nunca deployar em produção sem backup do banco
- Migrations irreversíveis requerem aprovação manual
- Deploy de sexta/fim de semana deve ter plano de suporte

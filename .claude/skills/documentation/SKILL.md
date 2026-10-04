# Skill: Documentation

## Purpose
Criar e atualizar documentação do IronLog: docs técnicos, ADRs, README, `.claude/context/` context files e docstrings.

## When to Use
- Ao criar nova feature (atualizar docs afetados)
- Ao tomar decisão arquitetural (criar ADR)
- Ao configurar novo ambiente (atualizar setup.md)
- Ao identificar documentação desatualizada

## Required Context
- Documentação existente em `docs/` e `.claude/context/`
- Código que a documentação deve descrever

## Inputs
- O que documentar (feature, decisão, setup, API)
- Audiência alvo (dev, ops, produto)

## Types of Documentation

### ADR (Architecture Decision Record)
Usar `docs/decisions/adr-template.md` como base.
Campos: Título, Data, Status, Contexto, Decisão, Consequências, Alternativas.

### Context Files (`.claude/context/`)
- `.claude/context/context.md` — Resumo de contexto para agentes AI
- `.claude/context/risks.md` — Riscos e status
- `.claude/context/decisions.md` — Decisões arquiteturais
- `.claude/context/conventions.md` — Padrões de código
- `.claude/context/commands.md` — Comandos verificados

### Technical Docs (`docs/`)
- `docs/setup.md` — Como configurar ambiente local
- `docs/testing.md` — Como executar testes
- `docs/deployment.md` — Como fazer deploy
- `docs/security.md` — Diretrizes de segurança
- `docs/troubleshooting.md` — Problemas comuns

### API Docs
FastAPI gera automaticamente via docstrings e schemas.
Garantir que endpoints têm `summary`, `description` e `tags`.

## Validation
- Verificar que todos os comandos documentados realmente funcionam
- Verificar que links internos estão corretos
- Verificar que versões de ferramentas estão atualizadas

## Output Format
- Documento em Markdown seguindo os padrões do projeto
- Idioma: pt-BR para docs de usuário/produto, inglês para code comments

## Safety Rules
- Não documentar comportamento que ainda não existe (wishful docs)
- Comandos documentados devem ser testados antes de publicar
- Não incluir credenciais, tokens ou exemplos de secrets reais em docs

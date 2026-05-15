# Skill: SQL Migration

## Purpose
Criar e revisar migrations Alembic para o IronLog com segurança, incluindo rollback e verificação de impacto em dados existentes.

## When to Use
- Adicionar ou modificar tabelas
- Adicionar ou remover colunas
- Criar índices
- Alterar tipos de dados

## Required Context
- Modelos existentes em `api/app/models/`
- Migrations existentes em `api/alembic/versions/`
- Dado que a migration vai impactar

## Inputs
- Mudança de schema necessária
- Contexto do dado afetado
- Versão atual do banco (última migration)

## Steps

1. **Verificar migrations existentes** — Entender estado atual do schema
2. **Verificar impacto** — A mudança pode perder dados? Quebrar registros existentes?
3. **Criar migration** — `alembic revision --autogenerate -m "descricao"` ou manual
4. **Implementar `upgrade()`** — Mudança para frente
5. **Implementar `downgrade()`** — Rollback obrigatório
6. **Testar upgrade** — `make db-migrate`
7. **Testar downgrade** — `make db-migrate-down`
8. **Verificar integridade** — Dados existentes preservados

## Naming Convention
```
NNN_descricao_da_mudanca.py
# Exemplos:
008_add_workout_notes_column.py
009_create_badge_table.py
010_add_gym_id_index_to_workouts.py
```

## Critical Rules
1. **NUNCA editar migrations existentes** — Apenas criar novas
2. `downgrade()` é OBRIGATÓRIO — não usar `pass`
3. Verificar dados existentes antes de `NOT NULL` sem `DEFAULT`
4. Não remover coluna sem plano de migração de dados
5. Novas colunas `NOT NULL` precisam de `server_default` ou `DEFAULT`
6. FKs requerem índice correspondente

## Validation
```bash
# De api/ com venv ativo
make db-migrate        # alembic upgrade head
make db-migrate-down   # alembic downgrade -1 (testar rollback)
make db-migrate        # Re-aplicar para confirmar idempotência
make test              # Testes ainda passam
```

## Output Format
- Arquivo de migration completo (upgrade + downgrade)
- Descrição do impacto em dados existentes
- Resultado dos testes de upgrade e downgrade

## Safety Rules
- `make db-backup` antes de qualquer migration em produção
- Migrations em produção sempre durante janela de manutenção
- Ter plano de rollback testado antes de ir para produção

# Hook: Pre-Task

## Objective
Garantir que o agente tem contexto suficiente e identificou riscos antes de iniciar qualquer modificação no projeto.

## Checklist

Antes de iniciar qualquer tarefa:

- [ ] Leu `AGENTS.md` completo
- [ ] Leu `.claude/context/context.md`
- [ ] Leu `.claude/context/commands.md` para comandos reais disponíveis
- [ ] Verificou spec relacionada em `specs/features/` (se for feature)
- [ ] Identificou arquivos que serão impactados
- [ ] Identificou comandos de validação a executar ao final
- [ ] Verificou riscos relevantes em `.claude/context/risks.md`
- [ ] Planejou as mudanças antes de executar

## Blocking Conditions

**PARE e solicite confirmação se:**

- A tarefa envolve deletar arquivos
- A tarefa envolve editar migrations existentes em `api/alembic/versions/`
- A tarefa envolve mudança em `api/app/core/tenant.py`
- A tarefa envolve mudança no fluxo de auth (`api/app/routers/auth.py`)
- A tarefa envolve `make db-reset` (destrói dados)
- A tarefa pode expor secrets ou credenciais
- Falta contexto crítico para executar com segurança
- A mudança altera contratos públicos de API sem spec documentada

## Required Output

Antes de iniciar, declare:
1. O que será alterado
2. Quais arquivos serão impactados
3. Quais riscos foram identificados
4. Como a tarefa será validada ao final

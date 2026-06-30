# Skill: Feature Generation

## Purpose
Criar nova funcionalidade no IronLog com base em uma spec documentada, seguindo padrões e garantindo qualidade.

## When to Use
- Quando há spec em `specs/features/` definindo o escopo
- Para implementar user stories aprovadas

## Required Context
- Spec da feature (`specs/features/nome.spec.md`)
- Contexto de arquitetura (`.claude/context/architecture.md`)
- Módulo/router existente mais próximo para seguir o padrão

## Inputs
- Spec completa da feature
- Módulo alvo (api/dashboard/app ou combinação)
- Dependências identificadas

## Steps

1. **Ler spec** — Critérios de aceite, escopo, out-of-scope
2. **Mapear impacto** — API, DB, frontend, auth, permissões
3. **Identificar padrão** — Verificar módulo similar existente
4. **Planejar** — Lista de arquivos a criar/modificar
5. **Implementar API** (se necessário):
   - Migration (se schema muda)
   - Model SQLModel
   - Schema Pydantic
   - Router endpoint
   - Permissão RBAC
6. **Implementar Frontend** (se necessário):
   - Custom hook (dashboard) ou provider (app)
   - Componente ou tela
   - Integração com API
7. **Implementar testes** — Usar skill `test-generation`
8. **Validar** — Lint, testes, build
9. **Documentar** — Atualizar docs se necessário

## Validation
```bash
make lint && make test           # API
npm run lint && npm run build    # Dashboard
flutter analyze && flutter test  # App
```

## Output Format
- Lista de arquivos criados/modificados
- Diff das mudanças principais
- Confirmação de testes passando
- Riscos identificados

## Safety Rules
- Não implementar fora do escopo da spec
- Não alterar migrations existentes — sempre criar novas
- Garantir tenant scope em toda query nova
- Não hardcodar valores que deveriam ser configuráveis

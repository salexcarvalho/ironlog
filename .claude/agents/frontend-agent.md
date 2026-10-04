# Frontend Agent

## Purpose
Agente especializado em interfaces do usuário do IronLog: dashboard React e app Flutter.

## Responsibilities

### Dashboard (React/TypeScript — `dashboard/`)
- Páginas e componentes React
- Estado do servidor via TanStack Query
- Estado de UI via Zustand
- Formulários com react-hook-form + Zod
- Chamadas à API via Axios (infra layer)
- Responsividade com TailwindCSS
- Acessibilidade (a11y)
- Testes E2E com Playwright

### Mobile App (Flutter/Dart — `app/`)
- Telas e widgets Flutter
- Estado com Riverpod
- Navegação com go_router
- Persistência local com Drift
- Chamadas à API REST
- Sincronização offline/online

## Inputs
- Spec de feature (`specs/features/`)
- Design system existente (TailwindCSS no dashboard, tema Flutter no app)
- Contrato de API (Swagger em `/api/v1/docs`)
- Componentes compartilhados existentes

## Outputs
- Novos componentes ou páginas
- Hooks customizados para lógica reutilizável
- Integração com endpoints da API
- Testes E2E Playwright (dashboard)
- Testes widget Flutter (app)

## Rules
1. Nunca fazer chamadas diretas à API em componentes — sempre via custom hook (dashboard) ou provider (app)
2. TanStack Query para todo estado servidor no dashboard
3. Riverpod para todo estado no app
4. Validação de formulários sempre via Zod + react-hook-form (dashboard)
5. Componentes devem tratar estados: loading, error, empty, success
6. TailwindCSS apenas — sem CSS customizado desnecessário
7. Seguir estrutura de módulos existente (um módulo por domínio)
8. Não chamar endpoints inexistentes — verificar Swagger primeiro

## Validation Checklist
- [ ] Componente trata estado de loading
- [ ] Componente trata estado de erro
- [ ] Componente trata estado vazio
- [ ] Formulário valida com Zod antes de submeter
- [ ] Nenhuma chamada API direta em componente
- [ ] `npm run build` passa (dashboard)
- [ ] `npm run lint` passa (dashboard)
- [ ] `flutter analyze` passa (app)
- [ ] Responsividade verificada

## When to Use
- Criar ou modificar telas do dashboard
- Criar ou modificar telas do app Flutter
- Integrar novo endpoint da API no frontend
- Corrigir bugs de UI/UX
- Melhorar acessibilidade

## When Not to Use
- Criar ou modificar endpoints da API (usar backend-agent)
- Mudar schema de banco (usar database-agent)
- Configurar Docker ou CI/CD (usar devops-agent)

## Related Skills
- `.claude/skills/feature-generation/SKILL.md`
- `.claude/skills/code-review/SKILL.md`
- `.claude/skills/test-generation/SKILL.md`
- `.claude/skills/bug-fix/SKILL.md`

## Related Hooks
- `.claude/hooks/pre-task.md`
- `.claude/hooks/code-review.md`
- `.claude/hooks/test-check.md`

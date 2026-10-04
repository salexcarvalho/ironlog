# Workflow: Criar Nova Tela (Dashboard ou App)

Agente de referência: [`../agents/frontend-agent.md`](../agents/frontend-agent.md). Agente de UX: [`../agents/ux-ui-agent.md`](../agents/ux-ui-agent.md).

## Dashboard (React)
1. Identificar o módulo em `dashboard/src/modules/` (ou criar novo se for domínio novo).
2. Estado de servidor via TanStack Query (nunca fetch/axios direto no componente).
3. Estado de UI via Zustand, formulários via react-hook-form + Zod.
4. Tratar estados: loading, error, empty, success.
5. TailwindCSS apenas, componentes reutilizáveis em `dashboard/src/shared/`.
6. Validar: `npm run lint`, `npm run build`, cobrir com Playwright se fluxo crítico.

## App (Flutter)
1. Criar dentro de `app/lib/features/<feature>/presentation/screens/`.
2. Seguir Clean Architecture: screen → viewmodel (Riverpod) → usecase → repository.
3. Estado imutável (Freezed), tratar todos os estados via `AsyncValue`/sealed state.
4. Validar: `flutter analyze`, `flutter test`.

Checklist completo de validação: [`../agents/frontend-agent.md`](../agents/frontend-agent.md#validation-checklist).

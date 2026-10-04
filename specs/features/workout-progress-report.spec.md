# Spec: Relatório de Progresso de Treinos

**Status**: Draft
**Data**: 2025-05-15
**Autor**: [nome]
**Módulo**: api, dashboard

---

## Contexto

Academias (tenants) precisam visualizar o progresso dos alunos ao longo do tempo para demonstrar valor e personalizar recomendações. Atualmente não existe uma visão agregada de progresso por aluno.

## Objetivo

Permitir que gestores de academia visualizem o histórico de treinos de um aluno específico com métricas de frequência, volume e evolução de carga.

## Critérios de Aceite

- [ ] Manager pode acessar relatório de qualquer aluno da academia
- [ ] Relatório exibe frequência semanal dos últimos 12 semanas
- [ ] Relatório exibe volume total por semana (séries × repetições × carga)
- [ ] Relatório exibe exercícios mais praticados (top 5)
- [ ] Dados são filtrados por `gym_id` (tenant isolation garantida)
- [ ] Endpoint retorna em menos de 500ms para histórico de 1 ano

## Out of Scope

- Comparação entre alunos
- Export PDF (fase futura)
- Relatório para o próprio aluno (fase futura)

## User Stories

### Manager pode ver progresso de aluno

**Como** manager de academia,
**Quero** visualizar o histórico de treinos de um aluno,
**Para** personalizar orientações e demonstrar valor do serviço.

**Cenário de sucesso:**
1. Manager acessa dashboard e navega para perfil do aluno
2. Clica em "Ver Progresso"
3. Dashboard exibe gráfico de frequência e tabela de volume

**Cenário de erro:**
- Aluno sem treinos: exibir estado vazio com mensagem "Nenhum treino registrado ainda"
- Aluno de outra academia: retornar 403

## Impacto Técnico

### API
- [ ] Novo endpoint: `GET /api/v1/management/members/{user_id}/progress`
- [ ] Query agrega dados de `workout_sessions` com `gym_id` scope
- [ ] Response schema: `MemberProgressResponse`

### Dashboard
- [ ] Nova seção no perfil do aluno: "Progresso"
- [ ] Componente de gráfico de frequência semanal
- [ ] Tabela de top exercícios

## Dependências

- Tabela `workout_sessions` existente
- Router `management` existente em `api/app/routers/`

## Riscos

- Query de agregação pode ser lenta para alunos com histórico longo — adicionar índice em `(gym_id, user_id, created_at)`

## Referências

- `DASHBOARD_PLAN.md`
- `api/app/routers/management.py`

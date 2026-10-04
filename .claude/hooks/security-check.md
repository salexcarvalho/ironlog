# Hook: Security Check

## Objective
Verificar riscos de segurança específicos do IronLog antes de aprovar qualquer mudança.

## Checklist

### Secrets e Credenciais
- [ ] Nenhuma senha, token, chave ou secret hardcoded
- [ ] Nenhum valor de `.env` copiado para código ou documentação
- [ ] `.env` não está no diff (deve estar no `.gitignore`)

### Autenticação
- [ ] Endpoints protegidos usam `Depends(get_current_user)`
- [ ] Rotas públicas são explicitamente declaradas e justificadas
- [ ] JWT secret é forte (não placeholder)

### Autorização
- [ ] Permissões RBAC verificadas nos endpoints
- [ ] Recursos acessíveis apenas pelo owner ou usuário autorizado

### Tenant Isolation
- [ ] Queries de dados de usuário incluem `gym_id` scope
- [ ] Nenhum endpoint retorna dados de outros tenants

### Input Validation
- [ ] Todos os inputs de usuário validados via Pydantic
- [ ] Nenhuma interpolação de string em SQL
- [ ] Uploads validam tipo e tamanho (se aplicável)

### CSRF e CORS
- [ ] Endpoints de escrita validam CSRF token (`X-CSRF-Token`)
- [ ] CORS lista origens explícitas em produção (sem `*`)

### Headers
- [ ] `Secure`, `HttpOnly`, `SameSite` nos cookies em produção
- [ ] Headers de segurança no Nginx (`X-Frame-Options`, `X-Content-Type-Options`)

### Logs
- [ ] Logs não contêm senhas, tokens ou dados pessoais (PII)
- [ ] Erros internos não expostos ao cliente (apenas mensagem genérica)

### Dependências
- [ ] Nenhuma nova dependência com vulnerabilidade conhecida crítica

## Blocking Conditions

**BLOCKER — Impede aprovação:**
- Secret ou credencial exposta
- Endpoint sem auth que deveria ter
- Query sem tenant scope em dado de usuário
- SQL injection possível (string interpolation em query)
- `.env` com valores reais no diff

## Required Output

Relatório de segurança:
- Riscos encontrados por severidade (Critical, High, Medium, Low)
- Ação recomendada para cada risco
- Confirmação de que não há blockers

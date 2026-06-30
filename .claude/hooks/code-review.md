# Hook: Code Review

## Objective
Verificar qualidade, segurança e consistência do código gerado ou alterado antes de considerar completo.

## Checklist

### Qualidade Geral
- [ ] Código segue padrões de `.claude/context/conventions.md`
- [ ] Sem code smells óbvios (funções enormes, duplicação, magic strings)
- [ ] Sem `print()` ou `console.log()` esquecidos em código de produção
- [ ] Sem imports não utilizados
- [ ] Nomes de variáveis e funções descritivos
- [ ] Tratamento de erro adequado (sem `except: pass` ou `catch {}`)

### Segurança
- [ ] Nenhum secret hardcoded
- [ ] Inputs validados antes do uso
- [ ] Nenhuma query sem tenant scope (se aplicável)
- [ ] Permissões verificadas

### Testes
- [ ] Existem testes para a lógica nova
- [ ] Cenários de erro testados
- [ ] Testes passam

### Arquitetura
- [ ] Responsabilidades bem separadas
- [ ] Sem acoplamento desnecessário entre módulos
- [ ] Consistente com padrões do projeto

### API (se aplicável)
- [ ] Status codes corretos
- [ ] Response envelope presente
- [ ] Breaking changes identificados

### Banco (se aplicável)
- [ ] Queries eficientes (sem N+1 óbvios)
- [ ] Tenant scope presente
- [ ] Migration criada se schema mudou

## Blocking Conditions

**Não aprovar se:**
- Secret ou credencial exposta no código
- Query sem tenant scope em tabela de dados de usuário
- Teste desabilitado para fazer build passar
- Remoção de validação de segurança

## Required Output

Lista de findings com severidade:
- 🔴 BLOCKER — Impede aprovação
- 🟡 WARNING — Deve ser resolvido antes do merge
- 🔵 SUGGESTION — Melhoria opcional

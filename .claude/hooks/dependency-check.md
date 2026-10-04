# Hook: Dependency Check

## Objective
Verificar dependências de pacotes antes de adicionar novas ou atualizar existentes.

## Checklist

### Antes de Adicionar Nova Dependência
- [ ] A funcionalidade não pode ser implementada com dependências existentes
- [ ] A biblioteca tem manutenção ativa (commits recentes, issues respondidas)
- [ ] A licença é compatível com o projeto
- [ ] Não introduz vulnerabilidades conhecidas

### Auditoria de Segurança
```bash
# Python (de api/ com venv ativo)
pip-audit                    # Requer pip install pip-audit

# Node.js (de dashboard/)
npm audit
npm audit --audit-level=high # Apenas high e critical
```

### Python (pyproject.toml)
- [ ] Versão especificada com `>=X.Y.Z` (mínimo) ou `>=X.Y.Z,<X+1` (intervalo)
- [ ] `bcrypt<4.2` — restrição existente preservada
- [ ] Dependências de dev em `[project.optional-dependencies]`

### Node.js (package.json)
- [ ] Dependências de produção em `dependencies`
- [ ] Dependências de dev em `devDependencies`
- [ ] Sem versões fixadas desnecessariamente (`^` ou `~` preferíveis)

### Flutter (pubspec.yaml)
- [ ] Versões com restrições adequadas (`^X.Y.Z`)
- [ ] Sem dependências conflitantes

## Blocking Conditions

- Nova dependência com vulnerabilidade crítica conhecida
- Licença incompatível (GPL em projeto comercial)
- Dependência abandonada (sem commits há >2 anos)

## Required Output

Para cada nova dependência:
- Nome e versão
- Propósito
- Resultado de auditoria de segurança
- Confirmação de licença

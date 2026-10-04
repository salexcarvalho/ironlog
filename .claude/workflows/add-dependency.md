# Workflow: Adicionar Dependência

Checklist completo: [`../hooks/dependency-check.md`](../hooks/dependency-check.md).

1. Confirmar que a funcionalidade não pode ser feita com dependências já existentes.
2. Checar manutenção ativa e licença compatível.
3. Auditar vulnerabilidades: `pip-audit` (API) ou `npm audit` (dashboard).
4. Python: versão com `>=X.Y.Z` ou intervalo; respeitar `bcrypt<4.2` (ver [`../gotchas.md`](../gotchas.md)).
5. Node: produção em `dependencies`, dev em `devDependencies`.
6. Flutter: `^X.Y.Z` em `pubspec.yaml`, checar conflitos.
7. Bloqueante: vulnerabilidade crítica conhecida, licença incompatível (GPL em projeto comercial), dependência abandonada (>2 anos sem commit).

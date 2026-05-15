# Specs

Especificações de features do IronLog. Cada spec define o QUÊ implementar antes de começar a implementação.

## Estrutura

```
specs/
  template.spec.md          # Template base para novas specs
  features/
    example-feature.spec.md # Exemplo
    *.spec.md               # Specs de features reais
```

## Workflow

1. Criar spec em `specs/features/nome-da-feature.spec.md`
2. Revisar critérios de aceite com stakeholders
3. Vincular spec ao skill `feature-generation`
4. Após implementação, marcar spec como `Status: Implemented`

## Convenções

- Nome do arquivo: `kebab-case.spec.md`
- Idioma: pt-BR para descrições de usuário
- Status deve ser atualizado conforme progresso
- Specs não são excluídas após implementação (histórico)

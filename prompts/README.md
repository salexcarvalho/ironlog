# Prompts

Prompts reutilizáveis para tarefas recorrentes com agentes AI no IronLog.

## Estrutura

```
prompts/
  README.md              # Este arquivo
  code-review.md         # Revisão de código
  refactor.md            # Refatoração
  feature.md             # Nova feature
  tests.md               # Geração de testes
  debug.md               # Debugging
  release.md             # Preparação de release
  security-audit.md      # Auditoria de segurança
  architecture-review.md # Revisão de arquitetura
  quality-gate.md        # Quality gate final
```

## Como Usar

1. Copiar o prompt relevante
2. Substituir os placeholders `[...]`
3. Adicionar contexto específico da tarefa
4. Executar com o agente adequado (ver `agents/`)

## Convenções

- Prompts em pt-BR
- Placeholders no formato `[DESCRIÇÃO]`
- Sempre incluir contexto de arquivos relevantes

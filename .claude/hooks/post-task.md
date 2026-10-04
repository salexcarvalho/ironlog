# Hook: Post-Task

## Objective
Garantir que toda tarefa é finalizada com validação completa e documentação atualizada.

## Checklist

Ao finalizar qualquer tarefa:

- [ ] Liste todos os arquivos modificados
- [ ] Liste todos os testes executados e seus resultados
- [ ] Liste todos os comandos executados
- [ ] Confirmou que `make lint` passa (se API foi modificada)
- [ ] Confirmou que `npm run lint` passa (se dashboard foi modificado)
- [ ] Confirmou que `flutter analyze` passa (se app foi modificado)
- [ ] Confirmou que testes relevantes passam
- [ ] Identificou riscos remanescentes
- [ ] Atualizou documentação relevante
- [ ] Criou ADR se decisão arquitetural foi tomada
- [ ] Registrou resultado em `results/` se a tarefa foi significativa

## Required Output

Ao finalizar, forneça:

```
## Resumo da Tarefa

### Arquivos Alterados
- [lista]

### Comandos Executados
- [lista]

### Resultados de Testes
- [lista]

### Riscos Remanescentes
- [lista ou "Nenhum identificado"]

### Documentação Atualizada
- [lista ou "N/A"]

### Pendências
- [lista ou "Nenhuma"]
```

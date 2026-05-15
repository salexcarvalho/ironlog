# Skill: Performance Review

## Purpose
Identificar gargalos de performance no IronLog: queries lentas, N+1, payloads grandes, renderizações desnecessárias.

## When to Use
- Endpoint lento reportado
- Página do dashboard com tempo de carregamento alto
- App Flutter com jank (frames perdidos)
- Antes de release com grande aumento de dados

## Required Context
- Arquivo ou endpoint com problema de performance
- Métricas ou logs mostrando o problema (se disponíveis)

## Inputs
- Arquivo(s) a revisar
- Métricas de performance (opcional)

## Steps

### API / Database
1. **Verificar N+1** — Queries dentro de loops sem lazy loading ou join
2. **Verificar índices** — Colunas usadas em WHERE/JOIN têm índice?
3. **Verificar queries pesadas** — Scans completos de tabelas grandes
4. **Verificar paginação** — Endpoints que retornam listas têm paginação?
5. **Verificar cache** — Redis usado para dados que mudam pouco?
6. **Verificar payloads** — Response contém campos desnecessários?

### Dashboard (React)
1. **Verificar re-renders** — Componentes re-renderizando sem necessidade
2. **Verificar bundle size** — Imports pesados desnecessários
3. **Verificar TanStack Query** — `staleTime` configurado para evitar refetch excessivo
4. **Verificar lists grandes** — Virtualization implementada?

### Mobile (Flutter)
1. **Verificar `build()` custoso** — Computações caras dentro de build
2. **Verificar listas** — `ListView.builder` em vez de `ListView` para listas grandes
3. **Verificar imagens** — Cache e compressão de imagens
4. **Verificar isolates** — Processamento pesado fora da thread principal

## Output Format

```
## Performance Review — [Escopo]

### Identified Issues
- 🔴 Critical: [problema e impacto estimado]
- 🟡 High: [problema]
- 🔵 Medium: [problema]

### Recommendations
- [solução concreta para cada issue]

### Estimated Impact
- [melhoria esperada]
```

## Safety Rules
- Medir antes e depois de qualquer otimização
- Não otimizar prematuramente sem dados reais
- Optimizações de query podem requerer migration de índice

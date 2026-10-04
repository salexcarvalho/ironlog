# Skill: React Component (Codex)

## Purpose
Create a new React component for the IronLog dashboard following project patterns.

## Stack
- React 18 + TypeScript
- TailwindCSS for styling
- TanStack Query for server state
- Zustand for UI state
- Zod + react-hook-form for forms

## Component Pattern

```tsx
// components/ResourceCard.tsx
import { type FC } from 'react'

interface ResourceCardProps {
  title: string
  value: number
  isLoading?: boolean
}

export const ResourceCard: FC<ResourceCardProps> = ({
  title,
  value,
  isLoading = false,
}) => {
  if (isLoading) return <ResourceCardSkeleton />

  return (
    <div className="rounded-lg border bg-card p-4">
      <p className="text-sm text-muted-foreground">{title}</p>
      <p className="text-2xl font-bold">{value}</p>
    </div>
  )
}
```

## Data Fetching Pattern

```tsx
// hooks/useResource.ts
import { useQuery } from '@tanstack/react-query'
import { api } from '@/infra/api'

export function useResource(id: number) {
  return useQuery({
    queryKey: ['resource', id],
    queryFn: () => api.get(`/resources/${id}`),
    staleTime: 5 * 60 * 1000, // 5 minutes
  })
}
```

## Checklist
- [ ] TypeScript types defined
- [ ] Loading state handled
- [ ] Error state handled
- [ ] Empty state handled
- [ ] pt-BR microcopy for all user-facing text
- [ ] Accessible (semantic HTML, ARIA where needed)

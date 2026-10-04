import { useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../../infra/api'
import { AIGenerator } from '../components/AIGenerator'

type Category = 'all' | 'Hipertrofia' | 'Emagrecimento' | 'Força' | 'Funcional' | 'Cardio'
type Intensity = 'all' | 'Iniciante' | 'Intermediário' | 'Avançado'

interface TemplateExercise {
  exercise_id: string
  exercise_name: string
  order_index: number
}

interface Template {
  id: string
  name: string
  description: string | null
  category: Exclude<Category, 'all'>
  intensity: Exclude<Intensity, 'all'>
  illustration_image?: string | null
  exercises: TemplateExercise[]
  exercise_count: number
  created_at: string
}

interface TemplateListData {
  items: Template[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

export function WorkoutLibrary() {
  const queryClient = useQueryClient()
  const [category, setCategory] = useState<Category>('all')
  const [intensity, setIntensity] = useState<Intensity>('all')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const pageSize = 8

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['templates-library', category, intensity, search, page, pageSize],
    queryFn: async () => {
      const res = await api.get('/management/workout-templates', {
        params: {
          page,
          page_size: pageSize,
          ...(category !== 'all' ? { category } : {}),
          ...(intensity !== 'all' ? { intensity } : {}),
          ...(search.trim() ? { search: search.trim() } : {}),
        },
      })
      return (res.data.data ?? res.data) as TemplateListData
    },
  })

  // `?? []` devolveria um array novo a cada render, invalidando o useMemo abaixo.
  const templates = useMemo(() => data?.items ?? [], [data])
  const total = data?.total ?? 0
  const totalPages = data?.total_pages ?? 1
  const safePage = data?.page ?? page

  const byCategory = useMemo(() => {
    return templates.reduce<Record<string, number>>((acc, template) => {
      acc[template.category] = (acc[template.category] ?? 0) + 1
      return acc
    }, {})
  }, [templates])

  if (isLoading) {
    return <div className="h-40 flex items-center justify-center text-zinc-400">Carregando biblioteca...</div>
  }

  if (isError) {
    const message = error instanceof Error ? error.message : 'Erro ao carregar biblioteca'
    return (
      <div className="glass-card rounded-xl p-6">
        <h2 className="text-red-300 text-lg font-semibold mb-2">Falha ao carregar templates</h2>
        <p className="text-sm text-zinc-400">{message}</p>
      </div>
    )
  }

  return (
    <div>
      <AIGenerator onGenerated={() => queryClient.invalidateQueries({ queryKey: ['templates-library'] })} />

      <section className="glass-card rounded-2xl p-5 md:p-6">
        <div className="flex flex-wrap items-start justify-between gap-3 mb-4">
          <div>
            <h2 className="text-2xl font-bold">Biblioteca Inteligente de Treinos</h2>
            <p className="text-sm text-zinc-400">Catálogo com filtros por categoria e intensidade + criação por IA.</p>
          </div>
          <Link
            to="/templates/manage"
            className="px-3 py-2 text-xs border border-white/15 rounded-md hover:bg-white/5"
          >
            Abrir Gestão Avançada
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-4 gap-3 mb-4">
          <input
            type="text"
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            className="glass-input md:col-span-2"
            placeholder="Buscar por nome ou descrição..."
          />
          <select
            value={category}
            onChange={(e) => {
              setCategory(e.target.value as Category)
              setPage(1)
            }}
            className="glass-input"
          >
            <option value="all">Todas categorias</option>
            <option value="Hipertrofia">Hipertrofia</option>
            <option value="Emagrecimento">Emagrecimento</option>
            <option value="Força">Força</option>
            <option value="Funcional">Funcional</option>
            <option value="Cardio">Cardio</option>
          </select>
          <select
            value={intensity}
            onChange={(e) => {
              setIntensity(e.target.value as Intensity)
              setPage(1)
            }}
            className="glass-input"
          >
            <option value="all">Todas intensidades</option>
            <option value="Iniciante">Iniciante</option>
            <option value="Intermediário">Intermediário</option>
            <option value="Avançado">Avançado</option>
          </select>
        </div>

        <div className="flex flex-wrap gap-2 mb-4">
          {['Hipertrofia', 'Emagrecimento', 'Força', 'Funcional', 'Cardio'].map((c) => (
            <span key={c} className="text-xs px-2 py-1 rounded-md border border-white/10 bg-white/5 text-zinc-300">
              {c}: {byCategory[c] ?? 0}
            </span>
          ))}
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {templates.map((template) => (
            <article key={template.id} className="glass-subcard rounded-xl p-4 hover-lift">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  {template.illustration_image ? (
                    <img
                      src={template.illustration_image}
                      alt={template.name}
                      className="w-14 h-14 rounded-lg object-cover border border-white/10"
                    />
                  ) : (
                    <div className="w-14 h-14 rounded-lg bg-white/5 border border-white/10" />
                  )}
                  <h3 className="font-semibold text-lg">{template.name}</h3>
                </div>
                <span className="text-[10px] text-zinc-400">
                  {new Date(template.created_at).toLocaleDateString('pt-BR')}
                </span>
              </div>
              <p className="text-sm text-zinc-400 mt-1 min-h-[40px]">
                {template.description || 'Sem descrição.'}
              </p>
              <div className="mt-3 flex flex-wrap gap-2">
                <span className="text-xs px-2 py-1 rounded-md border border-cyan-400/25 bg-cyan-500/10 text-cyan-200">
                  {template.category}
                </span>
                <span className="text-xs px-2 py-1 rounded-md border border-purple-400/25 bg-purple-500/10 text-purple-200">
                  {template.intensity}
                </span>
                <span className="text-xs px-2 py-1 rounded-md border border-white/10 bg-white/5 text-zinc-300">
                  {template.exercise_count} exercícios
                </span>
              </div>
              <div className="text-xs text-zinc-500 mt-3 line-clamp-2">
                {template.exercises.slice(0, 5).map((e) => e.exercise_name).join(' · ')}
              </div>
            </article>
          ))}
        </div>

        {templates.length === 0 && (
          <div className="text-center py-10 text-zinc-500">Nenhum template encontrado com os filtros atuais.</div>
        )}

        {total > pageSize && (
          <div className="mt-5 flex items-center justify-between">
            <p className="text-xs text-zinc-500">
              Página {safePage} de {totalPages} · {total} itens
            </p>
            <div className="flex gap-2">
              <button
                onClick={() => setPage((prev) => Math.max(1, prev - 1))}
                disabled={safePage === 1}
                className="px-3 py-1.5 text-xs rounded-md border border-white/15 disabled:opacity-40"
              >
                Anterior
              </button>
              <button
                onClick={() => setPage((prev) => Math.min(totalPages, prev + 1))}
                disabled={safePage === totalPages}
                className="px-3 py-1.5 text-xs rounded-md border border-white/15 disabled:opacity-40"
              >
                Próxima
              </button>
            </div>
          </div>
        )}
      </section>
    </div>
  )
}

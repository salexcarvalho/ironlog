import { ChangeEvent, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'
import { usePermissions } from '../../shared/hooks/usePermissions'
import {
  AlertBanner,
  Badge,
  Button,
  EmptyState,
  LoadingSpinner,
  SectionHeader,
} from '../../shared/ui/components'

interface TemplateExercise {
  exercise_id: string
  exercise_name: string
  order_index: number
  default_weight: number | null
  default_reps: number | null
  default_sets: number | null
}

interface Template {
  id: string
  name: string
  description: string | null
  category: string
  intensity: string
  illustration_image: string | null
  origin: 'global' | 'gym'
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

interface CommunityTemplate {
  id: string
  name: string
  description: string | null
  illustration_image: string | null
  author_user_id: string
  gym_id: string | null
  workouts_count: number
  total_exercises: number
  approval_status: 'pending' | 'approved' | 'rejected'
  source: string
  created_at: string
  updated_at: string
}

interface ExerciseOption {
  id: string
  name: string
}

interface ExerciseListData {
  items: ExerciseOption[]
}

interface NewTemplateExercise {
  exercise_id: string
  default_weight?: number
  default_reps?: number
  default_sets?: number
}

const CATEGORIES = ['Hipertrofia', 'Emagrecimento', 'Força', 'Funcional', 'Cardio'] as const
const INTENSITIES = ['Iniciante', 'Intermediário', 'Avançado'] as const

export function TemplatesModule() {
  const queryClient = useQueryClient()
  const { canAccess, role } = usePermissions()
  const canWrite = canAccess('templates', 'write')
  const canDelete = canAccess('templates', 'delete')
  const canApprove = role === 'owner'

  const [showCreate, setShowCreate] = useState(false)
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [category, setCategory] = useState<string>('Hipertrofia')
  const [intensity, setIntensity] = useState<string>('Intermediário')
  const [illustrationImage, setIllustrationImage] = useState('')
  const [newItems, setNewItems] = useState<NewTemplateExercise[]>([])
  const [exerciseToAdd, setExerciseToAdd] = useState('')

  const [search, setSearch] = useState('')
  const [categoryFilter, setCategoryFilter] = useState<string>('all')
  const [intensityFilter, setIntensityFilter] = useState<string>('all')
  const [originFilter, setOriginFilter] = useState<string>('all')
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)
  const [expandedIds, setExpandedIds] = useState<Record<string, boolean>>({})

  const [communityScope, setCommunityScope] = useState<'all' | 'global' | 'gym'>('all')
  const [communityStatus, setCommunityStatus] = useState<'all' | 'pending' | 'approved' | 'rejected'>('all')

  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['templates', categoryFilter, intensityFilter, originFilter, search, page, pageSize],
    queryFn: async () => {
      const res = await api.get('/management/workout-templates', {
        params: {
          page,
          page_size: pageSize,
          ...(categoryFilter !== 'all' ? { category: categoryFilter } : {}),
          ...(intensityFilter !== 'all' ? { intensity: intensityFilter } : {}),
          ...(originFilter !== 'all' ? { origin: originFilter } : {}),
          ...(search.trim() ? { search: search.trim() } : {}),
        },
      })
      return (res.data.data ?? res.data) as TemplateListData
    },
  })

  const { data: exercises } = useQuery({
    queryKey: ['exercise-options'],
    queryFn: async () => {
      const res = await api.get('/management/exercises', { params: { page: 1, page_size: 1000 } })
      const payload = (res.data.data ?? res.data) as ExerciseListData
      return payload.items ?? []
    },
  })

  const { data: communityTemplates = [] } = useQuery({
    queryKey: ['community-templates', communityScope, communityStatus],
    queryFn: async () => {
      const res = await api.get('/management/community-templates', {
        params: {
          scope: communityScope,
          ...(communityStatus !== 'all' ? { status: communityStatus } : {}),
        },
      })
      const payload = res.data.data ?? res.data
      return (Array.isArray(payload) ? payload : []) as CommunityTemplate[]
    },
  })

  const createTemplate = useMutation({
    mutationFn: async () => {
      await api.post('/management/workout-templates', {
        name,
        description: description || null,
        category,
        intensity,
        illustration_image: illustrationImage || null,
        exercises: newItems.map((item, index) => ({
          exercise_id: item.exercise_id,
          order_index: index,
          default_weight: item.default_weight ?? null,
          default_reps: item.default_reps ?? null,
          default_sets: item.default_sets ?? null,
        })),
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['templates'] })
      setShowCreate(false)
      setName('')
      setDescription('')
      setCategory('Hipertrofia')
      setIntensity('Intermediário')
      setIllustrationImage('')
      setNewItems([])
      setExerciseToAdd('')
      setPage(1)
    },
  })

  const updateTemplate = useMutation({
    mutationFn: async (payload: {
      id: string
      name: string
      description: string | null
      category: string
      intensity: string
      illustration_image?: string | null
    }) => {
      await api.patch(`/management/workout-templates/${payload.id}`, payload)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['templates'] })
    },
  })

  const uploadTemplateImage = useMutation({
    mutationFn: async ({ templateId, file }: { templateId: string; file: File }) => {
      const formData = new FormData()
      formData.append('image', file)
      await api.post(`/management/workout-templates/${templateId}/illustration`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['templates'] })
    },
  })

  const deleteTemplate = useMutation({
    mutationFn: async (id: string) => {
      await api.delete(`/management/workout-templates/${id}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['templates'] })
    },
  })

  const publishTemplate = useMutation({
    mutationFn: async (id: string) => {
      await api.post(`/management/workout-templates/${id}/publish`)
    },
  })

  const approveTemplate = useMutation({
    mutationFn: async (id: string) => {
      await api.post(`/management/community-templates/${id}/approve`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['community-templates'] })
    },
  })

  const rejectTemplate = useMutation({
    mutationFn: async (id: string) => {
      await api.post(`/management/community-templates/${id}/reject`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['community-templates'] })
    },
  })

  const onTemplateImagePicked = async (templateId: string, event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return
    await uploadTemplateImage.mutateAsync({ templateId, file })
    event.target.value = ''
  }

  if (isLoading) return <LoadingSpinner message="Carregando templates..." />
  if (isError) {
    const message = error instanceof Error ? error.message : 'Erro ao carregar templates'
    return <AlertBanner variant="danger">{message}</AlertBanner>
  }

  const payload = data ?? { items: [], total: 0, page: 1, page_size: pageSize, total_pages: 1 }
  const templates = payload.items
  const options = exercises ?? []
  const totalPages = payload.total_pages
  const safePage = payload.page

  return (
    <div>
      <SectionHeader
        title="Templates de Treino"
        subtitle={`${payload.total} template(s) encontrado(s) · página ${safePage}/${totalPages}`}
        actions={(
          <div className="flex gap-2">
            <select
              value={pageSize}
              onChange={(e) => {
                setPageSize(Number(e.target.value))
                setPage(1)
              }}
              className="bg-zinc-900 border border-zinc-700 rounded-md px-2 py-1.5 text-xs text-white"
            >
              {[10, 20, 50].map((size) => <option key={size} value={size}>{size}/página</option>)}
            </select>
            <Button variant="primary" size="sm" disabled={!canWrite} onClick={() => setShowCreate((prev) => !prev)}>
              Novo Template
            </Button>
          </div>
        )}
      />

      {!canWrite && (
        <AlertBanner variant="warning">
          Você não tem permissão de escrita para templates.
        </AlertBanner>
      )}

      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4 mb-4 mt-4 grid grid-cols-1 md:grid-cols-5 gap-3">
        <input
          type="text"
          placeholder="Buscar por nome/descrição..."
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setPage(1)
          }}
          className="md:col-span-2 bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
        />
        <select
          value={categoryFilter}
          onChange={(e) => {
            setCategoryFilter(e.target.value)
            setPage(1)
          }}
          className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
        >
          <option value="all">Todas categorias</option>
          {CATEGORIES.map((item) => <option key={item} value={item}>{item}</option>)}
        </select>
        <select
          value={intensityFilter}
          onChange={(e) => {
            setIntensityFilter(e.target.value)
            setPage(1)
          }}
          className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
        >
          <option value="all">Todas intensidades</option>
          {INTENSITIES.map((item) => <option key={item} value={item}>{item}</option>)}
        </select>
        <select
          value={originFilter}
          onChange={(e) => {
            setOriginFilter(e.target.value)
            setPage(1)
          }}
          className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
        >
          <option value="all">Todas origens</option>
          <option value="global">Globais</option>
          <option value="gym">Academia</option>
        </select>
      </div>

      {showCreate && (
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4 mb-4 space-y-3">
          <input
            type="text"
            placeholder="Nome do template"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
          />
          <input
            type="text"
            placeholder="Descrição (opcional)"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            className="w-full bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
          />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
            <select
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
            >
              {CATEGORIES.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
            <select
              value={intensity}
              onChange={(e) => setIntensity(e.target.value)}
              className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
            >
              {INTENSITIES.map((item) => <option key={item} value={item}>{item}</option>)}
            </select>
            <input
              type="text"
              placeholder="URL da ilustração (opcional)"
              value={illustrationImage}
              onChange={(e) => setIllustrationImage(e.target.value)}
              className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
            />
          </div>
          <div className="flex gap-2">
            <select
              value={exerciseToAdd}
              onChange={(e) => setExerciseToAdd(e.target.value)}
              className="flex-1 bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
            >
              <option value="">Adicionar exercício...</option>
              {options.map((exercise) => (
                <option key={exercise.id} value={exercise.id}>{exercise.name}</option>
              ))}
            </select>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => {
                if (!exerciseToAdd) return
                setNewItems((prev) => [...prev, { exercise_id: exerciseToAdd }])
                setExerciseToAdd('')
              }}
            >
              Adicionar
            </Button>
          </div>
          {newItems.length > 0 && (
            <div className="space-y-2">
              {newItems.map((item, idx) => {
                const option = options.find((exercise) => exercise.id === item.exercise_id)
                return (
                  <div key={`${item.exercise_id}-${idx}`} className="grid grid-cols-1 md:grid-cols-5 gap-2 bg-zinc-950 border border-zinc-800 rounded-md p-2">
                    <div className="md:col-span-2 text-sm text-zinc-300 flex items-center">{option?.name ?? item.exercise_id}</div>
                    <input
                      type="number"
                      placeholder="Séries"
                      className="bg-zinc-900 border border-zinc-700 rounded-md px-2 py-1 text-sm"
                      onChange={(e) => {
                        const value = e.target.value ? Number(e.target.value) : undefined
                        setNewItems((prev) => prev.map((p, i) => (i === idx ? { ...p, default_sets: value } : p)))
                      }}
                    />
                    <input
                      type="number"
                      placeholder="Reps"
                      className="bg-zinc-900 border border-zinc-700 rounded-md px-2 py-1 text-sm"
                      onChange={(e) => {
                        const value = e.target.value ? Number(e.target.value) : undefined
                        setNewItems((prev) => prev.map((p, i) => (i === idx ? { ...p, default_reps: value } : p)))
                      }}
                    />
                    <div className="flex gap-2">
                      <input
                        type="number"
                        placeholder="Peso"
                        className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-2 py-1 text-sm"
                        onChange={(e) => {
                          const value = e.target.value ? Number(e.target.value) : undefined
                          setNewItems((prev) => prev.map((p, i) => (i === idx ? { ...p, default_weight: value } : p)))
                        }}
                      />
                      <button
                        onClick={() => setNewItems((prev) => prev.filter((_, i) => i !== idx))}
                        className="px-2 text-xs text-red-400 hover:text-red-300"
                      >
                        Remover
                      </button>
                    </div>
                  </div>
                )
              })}
            </div>
          )}
          <div className="flex gap-2">
            <Button variant="secondary" size="sm" onClick={() => setShowCreate(false)}>
              Cancelar
            </Button>
            <Button
              variant="primary"
              size="sm"
              loading={createTemplate.isPending}
              disabled={!name.trim()}
              onClick={() => createTemplate.mutate()}
            >
              Salvar Template
            </Button>
          </div>
        </div>
      )}

      {templates.length === 0 ? (
        <EmptyState icon="📚" title="Nenhum template encontrado" description="Ajuste os filtros para exibir templates." />
      ) : (
        <div className="space-y-4">
          {templates.map((template) => (
            <div key={template.id} className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
              <div className="flex flex-wrap justify-between gap-3">
                <div className="flex gap-3 min-w-[280px] flex-1">
                  {template.illustration_image ? (
                    <img
                      src={template.illustration_image}
                      alt={template.name}
                      className="w-20 h-20 rounded-lg object-cover border border-zinc-700"
                    />
                  ) : (
                    <div className="w-20 h-20 rounded-lg border border-zinc-700 bg-zinc-800" />
                  )}
                  <div className="flex-1">
                    <input
                      defaultValue={template.name}
                      onBlur={(e) => {
                        const next = e.target.value.trim()
                        if (canWrite && next && next !== template.name) {
                          updateTemplate.mutate({
                            id: template.id,
                            name: next,
                            description: template.description,
                            category: template.category,
                            intensity: template.intensity,
                            illustration_image: template.illustration_image,
                          })
                        }
                      }}
                      className="text-lg font-semibold bg-transparent border border-transparent focus:border-zinc-700 rounded-md px-2 py-1"
                    />
                    <input
                      defaultValue={template.description ?? ''}
                      onBlur={(e) => {
                        const next = e.target.value.trim() || null
                        if (canWrite && next !== (template.description ?? null)) {
                          updateTemplate.mutate({
                            id: template.id,
                            name: template.name,
                            description: next,
                            category: template.category,
                            intensity: template.intensity,
                            illustration_image: template.illustration_image,
                          })
                        }
                      }}
                      className="w-full text-sm text-zinc-400 bg-transparent border border-transparent focus:border-zinc-700 rounded-md px-2 py-1"
                    />
                    <div className="mt-2 flex flex-wrap items-center gap-2">
                      <Badge variant={template.origin === 'global' ? 'default' : 'success'}>{template.origin}</Badge>
                      <Badge variant="info">{template.category}</Badge>
                      <Badge variant="orange">{template.intensity}</Badge>
                      <span className="text-xs text-zinc-500">{template.exercise_count} exercícios</span>
                    </div>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <label className="px-3 py-1.5 rounded-md text-xs border border-zinc-700 hover:bg-zinc-800 cursor-pointer">
                    Upload imagem
                    <input
                      type="file"
                      className="hidden"
                      accept="image/png,image/jpeg,image/webp,image/svg+xml"
                      onChange={(e) => {
                        if (!canWrite) return
                        void onTemplateImagePicked(template.id, e)
                      }}
                    />
                  </label>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => setExpandedIds((prev) => ({ ...prev, [template.id]: !prev[template.id] }))}
                  >
                    {expandedIds[template.id] ? 'Ocultar' : 'Detalhes'}
                  </Button>
                  <Button
                    variant="secondary"
                    size="sm"
                    disabled={!canWrite}
                    onClick={() => publishTemplate.mutate(template.id)}
                  >
                    Publicar
                  </Button>
                  <Button
                    variant="danger"
                    size="sm"
                    disabled={!canDelete}
                    loading={deleteTemplate.isPending && deleteTemplate.variables === template.id}
                    onClick={() => deleteTemplate.mutate(template.id)}
                  >
                    Excluir
                  </Button>
                </div>
              </div>

              {expandedIds[template.id] && (
                <div className="mt-4 space-y-2">
                  {template.exercises.map((exercise, index) => (
                    <div key={`${template.id}-${exercise.exercise_id}-${index}`} className="flex items-center gap-3 text-sm">
                      <span className="text-zinc-600 w-6 text-right">{index + 1}.</span>
                      <span className="font-medium">{exercise.exercise_name}</span>
                      <span className="text-zinc-500 ml-auto">
                        {exercise.default_sets ?? '-'}×{exercise.default_reps ?? '-'} {exercise.default_weight ? `@ ${exercise.default_weight}kg` : ''}
                      </span>
                    </div>
                  ))}
                  {template.exercises.length === 0 && (
                    <div className="text-xs text-zinc-500">Template sem exercícios.</div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      <div className="mt-4 flex items-center justify-between border border-zinc-800 rounded-xl px-4 py-3 bg-zinc-900/40">
        <p className="text-xs text-zinc-500">
          Página {safePage} de {totalPages} · {payload.total} resultados
        </p>
        <div className="flex gap-2">
          <Button
            variant="secondary"
            size="sm"
            disabled={safePage <= 1}
            onClick={() => setPage((prev) => Math.max(1, prev - 1))}
          >
            Anterior
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={safePage >= totalPages}
            onClick={() => setPage((prev) => Math.min(totalPages, prev + 1))}
          >
            Próxima
          </Button>
        </div>
      </div>

      <div className="mt-10">
        <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-3 mb-4">
          <div>
            <h3 className="text-xl font-semibold">Catálogo Governado</h3>
            <p className="text-zinc-500 text-sm">Templates globais e da academia com aprovação</p>
          </div>
          <div className="flex items-center gap-2">
            <select
              value={communityScope}
              onChange={(e) => setCommunityScope(e.target.value as 'all' | 'global' | 'gym')}
              className="bg-zinc-800 border border-zinc-700 rounded-md px-2 py-1.5 text-xs text-white"
            >
              <option value="all">Escopo: Todos</option>
              <option value="global">Escopo: Global</option>
              <option value="gym">Escopo: Academia</option>
            </select>
            <select
              value={communityStatus}
              onChange={(e) => setCommunityStatus(e.target.value as 'all' | 'pending' | 'approved' | 'rejected')}
              className="bg-zinc-800 border border-zinc-700 rounded-md px-2 py-1.5 text-xs text-white"
            >
              <option value="all">Status: Todos</option>
              <option value="pending">Status: Pending</option>
              <option value="approved">Status: Approved</option>
              <option value="rejected">Status: Rejected</option>
            </select>
          </div>
        </div>
        <div className="space-y-3">
          {communityTemplates.map((template) => (
            <div key={template.id} className="bg-zinc-900 border border-zinc-800 rounded-xl p-4">
              <div className="flex flex-wrap gap-3 items-center justify-between">
                <div className="flex gap-3 min-w-[260px]">
                  {template.illustration_image ? (
                    <img
                      src={template.illustration_image}
                      alt={template.name}
                      className="w-14 h-14 rounded-lg object-cover border border-zinc-700"
                    />
                  ) : (
                    <div className="w-14 h-14 rounded-lg border border-zinc-700 bg-zinc-800" />
                  )}
                  <div>
                    <h4 className="font-semibold">{template.name}</h4>
                    <p className="text-sm text-zinc-400">{template.description ?? 'Sem descrição'}</p>
                    <div className="mt-1 flex items-center gap-2 text-xs">
                      <Badge variant="default">origem: {template.source}</Badge>
                      <Badge variant="info">{template.total_exercises} exercícios</Badge>
                      <Badge variant={
                        template.approval_status === 'approved'
                          ? 'success'
                          : template.approval_status === 'rejected'
                            ? 'danger'
                            : 'warning'
                      }>
                        {template.approval_status}
                      </Badge>
                    </div>
                  </div>
                </div>
                {template.approval_status === 'pending' && (
                  <div className="flex gap-2">
                    <Button
                      variant="success"
                      size="sm"
                      disabled={!canApprove}
                      loading={approveTemplate.isPending}
                      onClick={() => approveTemplate.mutate(template.id)}
                    >
                      Aprovar
                    </Button>
                    <Button
                      variant="danger"
                      size="sm"
                      disabled={!canApprove}
                      loading={rejectTemplate.isPending}
                      onClick={() => rejectTemplate.mutate(template.id)}
                    >
                      Rejeitar
                    </Button>
                  </div>
                )}
              </div>
            </div>
          ))}
          {communityTemplates.length === 0 && (
            <div className="text-center py-8 bg-zinc-900 border border-zinc-800 rounded-xl">
              <p className="text-zinc-500 text-sm">Nenhum item no catálogo com os filtros atuais.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}

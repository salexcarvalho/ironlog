import { ChangeEvent, useMemo, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'
import { usePermissions } from '../../shared/hooks/usePermissions'
import {
  AlertBanner,
  Badge,
  Button,
  DataTable,
  EmptyState,
  LoadingSpinner,
  SectionHeader,
} from '../../shared/ui/components'

interface Exercise {
  id: string
  name: string
  muscle_group_id: string | null
  muscle_group_name: string | null
  modality: string
  tracking_type: string
  image_asset: string | null
  is_default: boolean
  origin: 'global' | 'custom' | 'override'
  source_exercise_id: string | null
  created_at: string
}

interface ExerciseListData {
  items: Exercise[]
  total: number
  page: number
  page_size: number
  total_pages: number
}

interface MuscleGroup {
  id: string
  name: string
  color_hex: string
  exercise_count: number
}

const MODALITIES = ['strength', 'cardio', 'hiit', 'mobility', 'functional', 'recovery']
const TRACKING_TYPES = ['strength', 'time', 'distance', 'interval', 'session']
const ORIGIN_OPTIONS = [
  { value: 'all', label: 'Todas origens' },
  { value: 'global', label: 'Globais' },
  { value: 'custom', label: 'Customizadas' },
  { value: 'override', label: 'Overrides' },
] as const

type OriginFilter = (typeof ORIGIN_OPTIONS)[number]['value']

type ExerciseDraft = {
  id?: string
  name: string
  muscle_group_id: string
  modality: string
  tracking_type: string
  image_asset: string
}

const EMPTY_DRAFT: ExerciseDraft = {
  name: '',
  muscle_group_id: '',
  modality: 'strength',
  tracking_type: 'strength',
  image_asset: '',
}

export function ExercisesModule() {
  const queryClient = useQueryClient()
  const { canAccess } = usePermissions()
  const canWrite = canAccess('exercises', 'write')
  const canDelete = canAccess('exercises', 'delete')

  const [search, setSearch] = useState('')
  const [mgFilter, setMgFilter] = useState('')
  const [originFilter, setOriginFilter] = useState<OriginFilter>('all')
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(20)

  const [showCreate, setShowCreate] = useState(false)
  const [editing, setEditing] = useState<Exercise | null>(null)
  const [draft, setDraft] = useState<ExerciseDraft>(EMPTY_DRAFT)

  const { data, isLoading } = useQuery({
    queryKey: ['exercises', mgFilter, search, originFilter, page, pageSize],
    queryFn: async () => {
      const params: Record<string, string | number> = {
        page,
        page_size: pageSize,
      }
      if (mgFilter) params.muscle_group_id = mgFilter
      if (search.trim()) params.search = search.trim()
      if (originFilter !== 'all') params.origin = originFilter
      const res = await api.get('/management/exercises', { params })
      return (res.data.data ?? res.data) as ExerciseListData
    },
  })

  const { data: muscleGroups = [] } = useQuery({
    queryKey: ['muscle-groups'],
    queryFn: async () => {
      const res = await api.get('/management/muscle-groups')
      return (res.data.data ?? res.data) as MuscleGroup[]
    },
  })

  const uploadImage = useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData()
      formData.append('image', file)
      const res = await api.post('/management/uploads/exercise-image', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      })
      const payload = res.data.data ?? res.data
      return (payload.image_url ?? '') as string
    },
  })

  const createExercise = useMutation({
    mutationFn: async () => {
      const res = await api.post('/management/exercises', {
        name: draft.name.trim(),
        muscle_group_id: draft.muscle_group_id || null,
        modality: draft.modality,
        tracking_type: draft.tracking_type,
        image_asset: draft.image_asset.trim() || null,
      })
      return res.data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['exercises'] })
      setShowCreate(false)
      setDraft(EMPTY_DRAFT)
    },
  })

  const updateExercise = useMutation({
    mutationFn: async () => {
      if (!editing) return
      await api.patch(`/management/exercises/${editing.id}`, {
        name: draft.name.trim(),
        muscle_group_id: draft.muscle_group_id || null,
        modality: draft.modality,
        tracking_type: draft.tracking_type,
        image_asset: draft.image_asset.trim() || null,
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['exercises'] })
      setEditing(null)
      setDraft(EMPTY_DRAFT)
    },
  })

  const deleteExercise = useMutation({
    mutationFn: async (id: string) => {
      await api.delete(`/management/exercises/${id}`)
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['exercises'] })
    },
  })

  // `?? []` devolveria um array novo a cada render, invalidando o useMemo abaixo.
  const list = useMemo(() => data?.items ?? [], [data])
  const total = data?.total ?? 0
  const totalPages = data?.total_pages ?? 1
  const safePage = data?.page ?? page

  const originCounts = useMemo(() => {
    return list.reduce(
      (acc, item) => {
        acc[item.origin] = (acc[item.origin] ?? 0) + 1
        return acc
      },
      {} as Record<string, number>,
    )
  }, [list])

  const resetDraftFromExercise = (exercise: Exercise) => {
    setDraft({
      id: exercise.id,
      name: exercise.name,
      muscle_group_id: exercise.muscle_group_id ?? '',
      modality: exercise.modality,
      tracking_type: exercise.tracking_type,
      image_asset: exercise.image_asset ?? '',
    })
  }

  const onPickImage = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0]
    if (!file) return
    const imageUrl = await uploadImage.mutateAsync(file)
    setDraft((prev) => ({ ...prev, image_asset: imageUrl }))
    event.target.value = ''
  }

  if (isLoading) return <LoadingSpinner message="Carregando exercícios..." />

  return (
    <div>
      <SectionHeader
        title="Exercícios"
        subtitle={`${total} exercício(s) · página ${safePage}/${totalPages}`}
        actions={(
          <div className="flex items-center gap-2">
            <select
              value={pageSize}
              onChange={(e) => {
                setPageSize(Number(e.target.value))
                setPage(1)
              }}
              className="bg-zinc-900 border border-zinc-700 rounded-md px-2 py-1.5 text-xs text-white"
            >
              {[10, 20, 50].map((size) => (
                <option key={size} value={size}>
                  {size}/página
                </option>
              ))}
            </select>
            <Button
              variant="primary"
              size="sm"
              disabled={!canWrite}
              onClick={() => {
                setShowCreate(true)
                setEditing(null)
                setDraft(EMPTY_DRAFT)
              }}
            >
              Novo Exercício
            </Button>
          </div>
        )}
      />

      {!canWrite && (
        <AlertBanner variant="warning">
          Você não tem permissão de escrita para exercícios. Edição e criação estão bloqueadas.
        </AlertBanner>
      )}

      <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4 mb-4 mt-4 grid grid-cols-1 md:grid-cols-[1fr_auto_auto] gap-3">
        <input
          type="text"
          placeholder="Buscar exercício..."
          value={search}
          onChange={(e) => {
            setSearch(e.target.value)
            setPage(1)
          }}
          className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
        />
        <select
          value={mgFilter}
          onChange={(e) => {
            setMgFilter(e.target.value)
            setPage(1)
          }}
          className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
        >
          <option value="">Todos os grupos</option>
          {muscleGroups.map((group) => (
            <option key={group.id} value={group.id}>
              {group.name}
            </option>
          ))}
        </select>
        <select
          value={originFilter}
          onChange={(e) => {
            setOriginFilter(e.target.value as OriginFilter)
            setPage(1)
          }}
          className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
        >
          {ORIGIN_OPTIONS.map((option) => (
            <option key={option.value} value={option.value}>
              {option.label}
            </option>
          ))}
        </select>
      </div>

      {showCreate && (
        <ExerciseEditor
          title="Novo exercício"
          draft={draft}
          muscleGroups={muscleGroups}
          onChange={setDraft}
          onCancel={() => {
            setShowCreate(false)
            setDraft(EMPTY_DRAFT)
          }}
          onSave={() => createExercise.mutate()}
          onPickImage={onPickImage}
          isSaving={createExercise.isPending}
          isUploading={uploadImage.isPending}
        />
      )}

      {editing && (
        <ExerciseEditor
          title={`Editar exercício${editing.origin === 'global' ? ' (criar override)' : ''}`}
          subtitle={editing.origin === 'global' ? 'Este salvamento cria uma versão da academia sem alterar o global.' : undefined}
          draft={draft}
          muscleGroups={muscleGroups}
          onChange={setDraft}
          onCancel={() => {
            setEditing(null)
            setDraft(EMPTY_DRAFT)
          }}
          onSave={() => updateExercise.mutate()}
          onPickImage={onPickImage}
          isSaving={updateExercise.isPending}
          isUploading={uploadImage.isPending}
        />
      )}

      {list.length === 0 ? (
        <EmptyState
          icon="🏋️"
          title="Nenhum exercício encontrado"
          description="Ajuste os filtros para visualizar resultados."
        />
      ) : (
        <DataTable
          keyExtractor={(row) => row.id}
          data={list}
          columns={[
            {
              key: 'name',
              header: 'Exercício',
              render: (row) => (
                <div className="flex items-center gap-2">
                  {row.image_asset ? (
                    <img
                      src={row.image_asset}
                      alt={row.name}
                      className="w-8 h-8 rounded object-cover border border-zinc-700"
                    />
                  ) : (
                    <div className="w-8 h-8 rounded bg-zinc-800 border border-zinc-700" />
                  )}
                  <span className="font-semibold text-white">{row.name}</span>
                </div>
              ),
            },
            {
              key: 'group',
              header: 'Grupo',
              render: (row) => <span className="text-zinc-400">{row.muscle_group_name ?? '—'}</span>,
            },
            {
              key: 'modality',
              header: 'Modalidade',
              render: (row) => <Badge variant="info">{row.modality}</Badge>,
            },
            {
              key: 'origin',
              header: 'Origem',
              render: (row) => (
                <Badge variant={row.origin === 'global' ? 'default' : row.origin === 'override' ? 'orange' : 'success'}>
                  {row.origin}
                </Badge>
              ),
            },
            {
              key: 'actions',
              header: 'Ações',
              render: (row) => (
                <div className="flex gap-2">
                  <Button
                    variant="ghost"
                    size="sm"
                    disabled={!canWrite}
                    onClick={() => {
                      setEditing(row)
                      resetDraftFromExercise(row)
                      setShowCreate(false)
                    }}
                  >
                    Editar
                  </Button>
                  <Button
                    variant="danger"
                    size="sm"
                    disabled={!canDelete || row.origin === 'global'}
                    loading={deleteExercise.isPending && deleteExercise.variables === row.id}
                    onClick={() => deleteExercise.mutate(row.id)}
                  >
                    Excluir
                  </Button>
                </div>
              ),
            },
          ]}
        />
      )}

      <div className="mt-4 flex items-center justify-between border border-zinc-800 rounded-xl px-4 py-3 bg-zinc-900/40">
        <p className="text-xs text-zinc-500">
          Página {safePage} de {totalPages} · {total} resultados · globais {originCounts.global ?? 0} · custom {originCounts.custom ?? 0} · override {originCounts.override ?? 0}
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
    </div>
  )
}

type ExerciseEditorProps = {
  title: string
  subtitle?: string
  draft: ExerciseDraft
  muscleGroups: MuscleGroup[]
  isSaving: boolean
  isUploading: boolean
  onChange: (value: ExerciseDraft) => void
  onCancel: () => void
  onSave: () => void
  onPickImage: (event: ChangeEvent<HTMLInputElement>) => Promise<void>
}

function ExerciseEditor({
  title,
  subtitle,
  draft,
  muscleGroups,
  isSaving,
  isUploading,
  onChange,
  onCancel,
  onSave,
  onPickImage,
}: ExerciseEditorProps) {
  return (
    <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-4 mb-4">
      <h3 className="text-sm font-semibold text-white">{title}</h3>
      {subtitle && <p className="text-xs text-zinc-500 mt-1">{subtitle}</p>}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-3 mt-3">
        <input
          type="text"
          value={draft.name}
          onChange={(e) => onChange({ ...draft, name: e.target.value })}
          className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
          placeholder="Nome do exercício"
        />
        <select
          value={draft.muscle_group_id}
          onChange={(e) => onChange({ ...draft, muscle_group_id: e.target.value })}
          className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
        >
          <option value="">Sem grupo</option>
          {muscleGroups.map((group) => (
            <option key={group.id} value={group.id}>
              {group.name}
            </option>
          ))}
        </select>
        <select
          value={draft.modality}
          onChange={(e) => onChange({ ...draft, modality: e.target.value })}
          className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
        >
          {MODALITIES.map((modality) => (
            <option key={modality} value={modality}>
              {modality}
            </option>
          ))}
        </select>
        <select
          value={draft.tracking_type}
          onChange={(e) => onChange({ ...draft, tracking_type: e.target.value })}
          className="bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
        >
          {TRACKING_TYPES.map((type) => (
            <option key={type} value={type}>
              {type}
            </option>
          ))}
        </select>
        <input
          type="text"
          value={draft.image_asset}
          onChange={(e) => onChange({ ...draft, image_asset: e.target.value })}
          className="md:col-span-2 bg-zinc-800 border border-zinc-700 rounded-md px-3 py-2 text-sm text-white"
          placeholder="URL da imagem"
        />
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-3">
        <label className="text-xs text-zinc-500">
          Upload imagem
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp,image/svg+xml"
            onChange={(e) => {
              void onPickImage(e)
            }}
            className="hidden"
          />
        </label>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => {
            const input = document.createElement('input')
            input.type = 'file'
            input.accept = 'image/png,image/jpeg,image/webp,image/svg+xml'
            input.onchange = (ev) => {
              const event = ev as unknown as ChangeEvent<HTMLInputElement>
              void onPickImage(event)
            }
            input.click()
          }}
        >
          {isUploading ? 'Enviando...' : 'Selecionar arquivo'}
        </Button>
        {draft.image_asset && (
          <img
            src={draft.image_asset}
            alt="preview"
            className="w-10 h-10 rounded object-cover border border-zinc-700"
          />
        )}
      </div>

      <div className="flex gap-2 mt-4">
        <Button variant="secondary" size="sm" onClick={onCancel}>
          Cancelar
        </Button>
        <Button
          variant="primary"
          size="sm"
          loading={isSaving}
          disabled={!draft.name.trim()}
          onClick={onSave}
        >
          Salvar
        </Button>
      </div>
    </div>
  )
}

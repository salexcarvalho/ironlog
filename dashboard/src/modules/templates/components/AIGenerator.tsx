import { useMemo, useState } from 'react'
import { useMutation } from '@tanstack/react-query'
import { api } from '../../../infra/api'

type Category = 'Hipertrofia' | 'Emagrecimento' | 'Força' | 'Funcional' | 'Cardio'
type Intensity = 'Iniciante' | 'Intermediário' | 'Avançado'

interface AIGeneratorProps {
  onGenerated?: () => void
}

interface WorkoutPlanResponse {
  title: string
  rationale: string
  sessions: Array<{
    day: string
    focus: string
    exercises: Array<{
      name: string
      sets: number | null
      reps: string | null
      rest_seconds: number | null
      intensity: string | null
    }>
  }>
  provider: string
  model: string
  latency_ms: number
  fallback_used: boolean
  saved_template_id?: string | null
  saved_template_name?: string | null
  saved_exercise_count?: number
}

export function AIGenerator({ onGenerated }: AIGeneratorProps) {
  const [objective, setObjective] = useState('Hipertrofia com foco em membros superiores')
  const [level, setLevel] = useState('intermediate')
  const [daysPerWeek, setDaysPerWeek] = useState(4)
  const [durationMinutes, setDurationMinutes] = useState(60)
  const [category, setCategory] = useState<Category>('Hipertrofia')
  const [intensity, setIntensity] = useState<Intensity>('Intermediário')
  const [saveAsTemplate, setSaveAsTemplate] = useState(true)
  const [templateName, setTemplateName] = useState('')
  const [limitations, setLimitations] = useState('')
  const [equipment, setEquipment] = useState('')
  const [notes, setNotes] = useState('')

  const mutation = useMutation({
    mutationFn: async () => {
      const res = await api.post('/ai/workout-plan/generate', {
        objective,
        level,
        days_per_week: daysPerWeek,
        duration_minutes: durationMinutes,
        category,
        intensity,
        save_as_template: saveAsTemplate,
        template_name: templateName.trim() || null,
        limitations: limitations
          .split(',')
          .map((v) => v.trim())
          .filter(Boolean),
        equipment: equipment
          .split(',')
          .map((v) => v.trim())
          .filter(Boolean),
        notes: notes.trim() || null,
      })
      return (res.data.data ?? res.data) as WorkoutPlanResponse
    },
    onSuccess: () => {
      onGenerated?.()
    },
  })

  const summary = useMemo(() => {
    if (!mutation.data) return null
    const sessions = mutation.data.sessions?.length ?? 0
    const exercises = mutation.data.sessions?.reduce((acc, session) => acc + (session.exercises?.length ?? 0), 0) ?? 0
    return { sessions, exercises }
  }, [mutation.data])

  return (
    <section className="glass-card rounded-2xl p-5 md:p-6 mb-6">
      <div className="flex items-center justify-between gap-3 mb-4">
        <div>
          <h3 className="text-xl font-semibold">Gerador de Treinos com IA</h3>
          <p className="text-sm text-zinc-400">Crie um plano completo e salve automaticamente como template.</p>
        </div>
        <span className="text-xs px-2 py-1 rounded-md border border-white/10 bg-white/5 text-zinc-300">OpenRouter Gateway</span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3">
        <input
          value={objective}
          onChange={(e) => setObjective(e.target.value)}
          className="glass-input"
          placeholder="Objetivo (ex.: hipertrofia e condicionamento)"
        />
        <select value={category} onChange={(e) => setCategory(e.target.value as Category)} className="glass-input">
          <option value="Hipertrofia">Hipertrofia</option>
          <option value="Emagrecimento">Emagrecimento</option>
          <option value="Força">Força</option>
          <option value="Funcional">Funcional</option>
          <option value="Cardio">Cardio</option>
        </select>
        <select value={intensity} onChange={(e) => setIntensity(e.target.value as Intensity)} className="glass-input">
          <option value="Iniciante">Iniciante</option>
          <option value="Intermediário">Intermediário</option>
          <option value="Avançado">Avançado</option>
        </select>
        <select value={level} onChange={(e) => setLevel(e.target.value)} className="glass-input">
          <option value="beginner">Beginner</option>
          <option value="intermediate">Intermediate</option>
          <option value="advanced">Advanced</option>
        </select>
        <input
          type="number"
          min={1}
          max={7}
          value={daysPerWeek}
          onChange={(e) => setDaysPerWeek(Number(e.target.value))}
          className="glass-input"
          placeholder="Dias por semana"
        />
        <input
          type="number"
          min={15}
          max={180}
          value={durationMinutes}
          onChange={(e) => setDurationMinutes(Number(e.target.value))}
          className="glass-input"
          placeholder="Duração (min)"
        />
        <input
          value={templateName}
          onChange={(e) => setTemplateName(e.target.value)}
          className="glass-input xl:col-span-2"
          placeholder="Nome do template (opcional)"
        />
        <input
          value={equipment}
          onChange={(e) => setEquipment(e.target.value)}
          className="glass-input"
          placeholder="Equipamentos (vírgula)"
        />
        <input
          value={limitations}
          onChange={(e) => setLimitations(e.target.value)}
          className="glass-input xl:col-span-2"
          placeholder="Limitações (vírgula)"
        />
        <textarea
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
          className="glass-input xl:col-span-3 min-h-[84px] resize-y"
          placeholder="Notas adicionais"
        />
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-3">
        <label className="text-sm text-zinc-300 flex items-center gap-2">
          <input
            type="checkbox"
            checked={saveAsTemplate}
            onChange={(e) => setSaveAsTemplate(e.target.checked)}
            className="accent-[var(--brand-primary)]"
          />
          Salvar automaticamente como template
        </label>
        <button
          onClick={() => mutation.mutate()}
          disabled={mutation.isPending || objective.trim().length < 3}
          className="btn-brand px-4 py-2 rounded-md text-white text-sm disabled:opacity-50"
        >
          {mutation.isPending ? 'Gerando...' : 'Gerar treino com IA'}
        </button>
      </div>

      {mutation.isError && (
        <div className="mt-4 text-sm rounded-lg border border-red-700/60 bg-red-950/30 text-red-300 px-3 py-2">
          Falha ao gerar treino pela IA.
        </div>
      )}

      {mutation.data && (
        <div className="mt-5 rounded-xl border border-white/10 bg-black/20 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h4 className="text-lg font-semibold">{mutation.data.title}</h4>
            <span className="text-xs text-zinc-400">
              {mutation.data.provider} · {mutation.data.model} · {mutation.data.latency_ms}ms
            </span>
          </div>
          <p className="text-sm text-zinc-400 mt-1">{mutation.data.rationale}</p>
          {summary && (
            <p className="text-xs text-zinc-500 mt-2">
              {summary.sessions} sessão(ões) · {summary.exercises} exercício(s)
              {mutation.data.saved_template_id ? ` · salvo: ${mutation.data.saved_template_name ?? mutation.data.saved_template_id}` : ''}
            </p>
          )}
        </div>
      )}
    </section>
  )
}

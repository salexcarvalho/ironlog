import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../../infra/api'

// ── Types ────────────────────────────────────────────────────

interface GamificationStats {
  total_users: number
  avg_level: number
  avg_streak: number
  total_achievements_unlocked: number
}

interface Achievement {
  id: string
  name: string
  description: string
  xp_reward: number
  category: string
  is_active: boolean
  unlock_count: number
}

interface XPRule {
  rule: string
  value: number
}

interface Challenge {
  id: string
  title: string
  description: string
  type: 'weekly' | 'monthly' | 'custom'
  target: number
  xp_bonus: number
  start_date: string
  end_date: string
  is_active: boolean
  participant_count: number
}

// ── Module ───────────────────────────────────────────────────

export function GamificationModule() {
  const queryClient = useQueryClient()

  // Active tab
  const [activeTab, setActiveTab] = useState<'achievements' | 'xprules' | 'challenges'>('achievements')

  // Achievement form state
  const [showAchievementForm, setShowAchievementForm] = useState(false)
  const [achievementName, setAchievementName] = useState('')
  const [achievementDescription, setAchievementDescription] = useState('')
  const [achievementXp, setAchievementXp] = useState('50')
  const [achievementCategory, setAchievementCategory] = useState('general')

  // Challenge form state
  const [showChallengeForm, setShowChallengeForm] = useState(false)
  const [challengeTitle, setChallengeTitle] = useState('')
  const [challengeDescription, setChallengeDescription] = useState('')
  const [challengeType, setChallengeType] = useState<'weekly' | 'monthly' | 'custom'>('weekly')
  const [challengeTarget, setChallengeTarget] = useState('5')
  const [challengeXpBonus, setChallengeXpBonus] = useState('200')
  const [challengeStartDate, setChallengeStartDate] = useState(() => {
    const now = new Date()
    return now.toISOString().split('T')[0]
  })
  const [challengeEndDate, setChallengeEndDate] = useState(() => {
    const end = new Date()
    end.setDate(end.getDate() + 7)
    return end.toISOString().split('T')[0]
  })

  // ── Queries ──────────────────────────────────────────────

  const { data: stats, isLoading } = useQuery({
    queryKey: ['gamification-overview'],
    queryFn: async () => {
      const res = await api.get('/management/gamification/overview')
      return (res.data.data ?? res.data) as GamificationStats
    },
  })

  const { data: achievements } = useQuery({
    queryKey: ['gamification-achievements'],
    queryFn: async () => {
      const res = await api.get('/management/gamification/achievements')
      return (res.data.data ?? res.data) as Achievement[]
    },
  })

  const { data: xpRules } = useQuery({
    queryKey: ['gamification-xp-rules'],
    queryFn: async () => {
      const res = await api.get('/management/gamification/xp-rules')
      return (res.data.data ?? res.data) as XPRule[]
    },
  })

  const { data: challenges } = useQuery({
    queryKey: ['gamification-challenges'],
    queryFn: async () => {
      const res = await api.get('/management/gamification/challenges')
      return (res.data.data ?? res.data) as Challenge[]
    },
  })

  // ── Mutations ────────────────────────────────────────────

  const createAchievement = useMutation({
    mutationFn: async () => {
      await api.post('/management/gamification/achievements', {
        name: achievementName,
        description: achievementDescription,
        xp_reward: Number(achievementXp || 50),
        category: achievementCategory,
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['gamification-achievements'] })
      queryClient.invalidateQueries({ queryKey: ['gamification-overview'] })
      setShowAchievementForm(false)
      setAchievementName('')
      setAchievementDescription('')
      setAchievementXp('50')
      setAchievementCategory('general')
    },
  })

  const toggleAchievement = useMutation({
    mutationFn: async (achievement: Achievement) => {
      await api.patch(`/management/gamification/achievements/${achievement.id}`, {
        is_active: !achievement.is_active,
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['gamification-achievements'] })
      queryClient.invalidateQueries({ queryKey: ['gamification-overview'] })
    },
  })

  const updateXpRules = useMutation({
    mutationFn: async (rules: XPRule[]) => {
      await api.patch('/management/gamification/xp-rules', { rules })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['gamification-xp-rules'] })
    },
  })

  const createChallenge = useMutation({
    mutationFn: async () => {
      await api.post('/management/gamification/challenges', {
        title: challengeTitle,
        description: challengeDescription,
        type: challengeType,
        target: Number(challengeTarget || 5),
        xp_bonus: Number(challengeXpBonus || 200),
        start_date: challengeStartDate,
        end_date: challengeEndDate,
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['gamification-challenges'] })
      setShowChallengeForm(false)
      setChallengeTitle('')
      setChallengeDescription('')
      setChallengeType('weekly')
      setChallengeTarget('5')
      setChallengeXpBonus('200')
    },
  })

  const toggleChallenge = useMutation({
    mutationFn: async (challenge: Challenge) => {
      await api.patch(`/management/gamification/challenges/${challenge.id}`, {
        is_active: !challenge.is_active,
      })
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['gamification-challenges'] })
    },
  })

  // ── Render ───────────────────────────────────────────────

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-48">
        <p className="text-zinc-500">Carregando gamificação...</p>
      </div>
    )
  }

  if (!stats) return null

  const achievementList = achievements ?? []
  const rules = xpRules ?? []
  const challengeList = challenges ?? []

  const activeChallenges = challengeList.filter((c) => c.is_active)
  const upcomingChallenges = challengeList.filter(
    (c) => !c.is_active && new Date(c.end_date) > new Date(),
  )

  return (
    <div>
      {/* Header */}
      <div className="mb-6">
        <h2 className="text-2xl font-bold">Gamificação</h2>
        <p className="text-zinc-500">
          Gerencie conquistas, regras de XP e desafios da academia
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Usuários Ativos</p>
          <p className="text-3xl font-bold mt-2">{stats.total_users}</p>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Nível Médio</p>
          <p className="text-3xl font-bold mt-2">{stats.avg_level}</p>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Streak Médio</p>
          <p className="text-3xl font-bold mt-2">{stats.avg_streak}</p>
        </div>
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <p className="text-sm text-zinc-500">Conquistas Desbloqueadas</p>
          <p className="text-3xl font-bold mt-2">{stats.total_achievements_unlocked}</p>
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-1 mb-6 bg-zinc-900 border border-zinc-800 rounded-lg p-1">
        {[
          { key: 'achievements' as const, label: '🏅 Conquistas' },
          { key: 'xprules' as const, label: '⚡ Regras de XP' },
          { key: 'challenges' as const, label: '⚔️ Desafios' },
        ].map((tab) => (
          <button
            key={tab.key}
            onClick={() => setActiveTab(tab.key)}
            className={`flex-1 px-4 py-2 text-sm rounded-md transition-colors ${
              activeTab === tab.key
                ? 'bg-zinc-700 text-white font-medium'
                : 'text-zinc-400 hover:text-white hover:bg-zinc-800'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* ── Achievements Tab ─────────────────────────────── */}
      {activeTab === 'achievements' && (
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-semibold">
              Conquistas ({achievementList.length})
            </h3>
            <button
              onClick={() => setShowAchievementForm(!showAchievementForm)}
              className="px-3 py-1.5 bg-orange text-white rounded-md text-xs hover:bg-orange-dark"
            >
              Nova conquista
            </button>
          </div>

          {showAchievementForm && (
            <div className="bg-zinc-950 border border-zinc-800 rounded-md p-3 mb-4 space-y-2">
              <input
                type="text"
                placeholder="Nome"
                value={achievementName}
                onChange={(e) => setAchievementName(e.target.value)}
                className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-3 py-2 text-sm"
              />
              <input
                type="text"
                placeholder="Descrição"
                value={achievementDescription}
                onChange={(e) => setAchievementDescription(e.target.value)}
                className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-3 py-2 text-sm"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  type="number"
                  placeholder="XP Reward"
                  value={achievementXp}
                  onChange={(e) => setAchievementXp(e.target.value)}
                  className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-3 py-2 text-sm"
                />
                <select
                  value={achievementCategory}
                  onChange={(e) => setAchievementCategory(e.target.value)}
                  className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-3 py-2 text-sm"
                >
                  <option value="general">Geral</option>
                  <option value="streak">Streak</option>
                  <option value="volume">Volume</option>
                  <option value="consistency">Consistência</option>
                </select>
              </div>
              <button
                onClick={() => createAchievement.mutate()}
                className="px-3 py-1.5 bg-orange text-white rounded-md text-xs hover:bg-orange-dark"
              >
                Salvar
              </button>
            </div>
          )}

          <div className="space-y-2">
            {achievementList.map((achievement) => (
              <div
                key={achievement.id}
                className="flex items-center justify-between border border-zinc-800 rounded-md p-3"
              >
                <div>
                  <p className="font-medium">{achievement.name}</p>
                  <p className="text-xs text-zinc-500">
                    {achievement.description}{' '}
                    <span className="text-zinc-600">
                      ({achievement.unlock_count} desbloquearam)
                    </span>
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-xs text-zinc-400">{achievement.xp_reward} XP</p>
                  <button
                    onClick={() => toggleAchievement.mutate(achievement)}
                    className={`text-xs ${achievement.is_active ? 'text-green-400' : 'text-zinc-500'}`}
                  >
                    {achievement.is_active ? 'Ativa' : 'Inativa'}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── XP Rules Tab ─────────────────────────────────── */}
      {activeTab === 'xprules' && (
        <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
          <h3 className="text-lg font-semibold mb-4">Regras de XP</h3>
          <div className="space-y-2 text-sm">
            {rules.map((rule) => (
              <div key={rule.rule} className="flex items-center gap-2">
                <span className="flex-1 text-zinc-400">{rule.rule}</span>
                <input
                  type="number"
                  defaultValue={rule.value}
                  onBlur={(e) => {
                    const next = Number(e.target.value || 0)
                    if (next !== rule.value) {
                      updateXpRules.mutate(
                        rules.map((r) =>
                          r.rule === rule.rule ? { ...r, value: next } : r,
                        ),
                      )
                    }
                  }}
                  className="w-24 bg-zinc-800 border border-zinc-700 rounded-md px-2 py-1 text-right"
                />
              </div>
            ))}
          </div>
        </div>
      )}

      {/* ── Challenges Tab ───────────────────────────────── */}
      {activeTab === 'challenges' && (
        <div className="space-y-6">
          {/* Active Challenges Summary */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
              <p className="text-sm text-zinc-500">Desafios Ativos</p>
              <p className="text-3xl font-bold mt-2">{activeChallenges.length}</p>
            </div>
            <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
              <p className="text-sm text-zinc-500">Próximos Desafios</p>
              <p className="text-3xl font-bold mt-2">{upcomingChallenges.length}</p>
            </div>
          </div>

          {/* Create Challenge */}
          <div className="bg-zinc-900 border border-zinc-800 rounded-xl p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-semibold">
                Desafios ({challengeList.length})
              </h3>
              <button
                onClick={() => setShowChallengeForm(!showChallengeForm)}
                className="px-3 py-1.5 bg-orange text-white rounded-md text-xs hover:bg-orange-dark"
              >
                Novo desafio
              </button>
            </div>

            {showChallengeForm && (
              <div className="bg-zinc-950 border border-zinc-800 rounded-md p-3 mb-4 space-y-2">
                <input
                  type="text"
                  placeholder="Título"
                  value={challengeTitle}
                  onChange={(e) => setChallengeTitle(e.target.value)}
                  className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-3 py-2 text-sm"
                />
                <input
                  type="text"
                  placeholder="Descrição"
                  value={challengeDescription}
                  onChange={(e) => setChallengeDescription(e.target.value)}
                  className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-3 py-2 text-sm"
                />
                <div className="grid grid-cols-2 gap-2">
                  <select
                    value={challengeType}
                    onChange={(e) =>
                      setChallengeType(e.target.value as 'weekly' | 'monthly' | 'custom')
                    }
                    className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-3 py-2 text-sm"
                  >
                    <option value="weekly">Semanal</option>
                    <option value="monthly">Mensal</option>
                    <option value="custom">Customizado</option>
                  </select>
                  <input
                    type="number"
                    placeholder="Meta (treinos)"
                    value={challengeTarget}
                    onChange={(e) => setChallengeTarget(e.target.value)}
                    className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-3 py-2 text-sm"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="date"
                    value={challengeStartDate}
                    onChange={(e) => setChallengeStartDate(e.target.value)}
                    className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-3 py-2 text-sm"
                  />
                  <input
                    type="date"
                    value={challengeEndDate}
                    onChange={(e) => setChallengeEndDate(e.target.value)}
                    className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-3 py-2 text-sm"
                  />
                </div>
                <input
                  type="number"
                  placeholder="XP Bônus"
                  value={challengeXpBonus}
                  onChange={(e) => setChallengeXpBonus(e.target.value)}
                  className="w-full bg-zinc-900 border border-zinc-700 rounded-md px-3 py-2 text-sm"
                />
                <button
                  onClick={() => createChallenge.mutate()}
                  className="px-3 py-1.5 bg-orange text-white rounded-md text-xs hover:bg-orange-dark"
                >
                  Salvar
                </button>
              </div>
            )}

            <div className="space-y-2">
              {challengeList.map((challenge) => {
                const isExpired = new Date(challenge.end_date) < new Date()
                return (
                  <div
                    key={challenge.id}
                    className="flex items-center justify-between border border-zinc-800 rounded-md p-3"
                  >
                    <div>
                      <p className="font-medium">
                        {challenge.title}{' '}
                        <span className="text-xs text-zinc-500">
                          ({challenge.type === 'weekly' ? 'Semanal' : challenge.type === 'monthly' ? 'Mensal' : 'Custom'})
                        </span>
                      </p>
                      <p className="text-xs text-zinc-500">
                        {challenge.description} · Meta: {challenge.target} treinos ·{' '}
                        {challenge.participant_count} participantes
                      </p>
                      <p className="text-xs text-zinc-600">
                        {new Date(challenge.start_date).toLocaleDateString('pt-BR')} →{' '}
                        {new Date(challenge.end_date).toLocaleDateString('pt-BR')}
                      </p>
                    </div>
                    <div className="text-right">
                      <p className="text-xs text-zinc-400">+{challenge.xp_bonus} XP</p>
                      {isExpired ? (
                        <span className="text-xs text-zinc-600">Expirado</span>
                      ) : (
                        <button
                          onClick={() => toggleChallenge.mutate(challenge)}
                          className={`text-xs ${challenge.is_active ? 'text-green-400' : 'text-zinc-500'}`}
                        >
                          {challenge.is_active ? 'Ativo' : 'Inativo'}
                        </button>
                      )}
                    </div>
                  </div>
                )
              })}
              {challengeList.length === 0 && (
                <p className="text-center text-zinc-600 py-8 text-sm">
                  Nenhum desafio criado ainda. Clique em "Novo desafio" para começar.
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

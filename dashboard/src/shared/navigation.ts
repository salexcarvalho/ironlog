/**
 * Shared navigation definition.
 * Used by both the sidebar (`Layout.tsx`) and the command palette (`CommandPalette.tsx`)
 * so a route only needs to be declared once with its RBAC requirement.
 */
export interface NavItem {
  label: string
  path: string
  resource: string
  action: string
  /** Optional extra search keywords for the command palette. */
  keywords?: string[]
}

export interface NavSection {
  label: string
  items: NavItem[]
}

export const NAV_SECTIONS: NavSection[] = [
  {
    label: 'Gestão',
    items: [
      { label: 'Overview', path: '/overview', resource: 'overview', action: 'read', keywords: ['dashboard', 'home', 'kpi'] },
      { label: 'Members', path: '/members', resource: 'members', action: 'read', keywords: ['membros', 'alunos'] },
      { label: 'Exercícios', path: '/exercises', resource: 'exercises', action: 'read' },
      { label: 'Grupos Musculares', path: '/muscle-groups', resource: 'muscle-groups', action: 'read', keywords: ['músculos'] },
      { label: 'Biblioteca IA', path: '/templates', resource: 'templates', action: 'read', keywords: ['workout', 'library', 'treinos'] },
      { label: 'Templates (Admin)', path: '/templates/manage', resource: 'templates', action: 'read', keywords: ['workout', 'admin'] },
      { label: 'Consultorias', path: '/consultations-ops', resource: 'consultations', action: 'read' },
      { label: 'Marketplace', path: '/marketplace-ops', resource: 'marketplace', action: 'read' },
    ],
  },
  {
    label: 'Social',
    items: [
      { label: 'Ranking', path: '/ranking', resource: 'ranking', action: 'read', keywords: ['leaderboard'] },
      { label: 'Social Ops', path: '/social-ops', resource: 'social-ops', action: 'read' },
      { label: 'Moderação', path: '/moderation', resource: 'moderation', action: 'read', keywords: ['reports', 'denúncias'] },
      { label: 'Preferências', path: '/preferences', resource: 'preferences', action: 'read' },
    ],
  },
  {
    label: 'Gamificação',
    items: [
      { label: 'Visão Geral', path: '/gamification', resource: 'gamification', action: 'read', keywords: ['xp', 'badges', 'achievements'] },
    ],
  },
  {
    label: 'Compliance',
    items: [
      { label: 'LGPD', path: '/privacy', resource: 'privacy', action: 'read', keywords: ['gdpr', 'privacidade'] },
      { label: 'Auditoria', path: '/audit', resource: 'audit', action: 'read', keywords: ['logs'] },
      { label: 'Compliance Ops', path: '/compliance-ops', resource: 'compliance', action: 'read' },
    ],
  },
  {
    label: 'Agenda',
    items: [
      { label: 'Slots', path: '/agenda', resource: 'slots', action: 'read', keywords: ['horários', 'calendário'] },
      { label: 'No-Show', path: '/noshow', resource: 'noshow', action: 'read', keywords: ['faltas'] },
    ],
  },
  {
    label: 'Configurações',
    items: [
      { label: 'Branding', path: '/branding', resource: 'branding', action: 'read', keywords: ['logo', 'cores', 'tema'] },
      { label: 'Referrals', path: '/referrals', resource: 'referrals', action: 'read', keywords: ['indicações'] },
      { label: 'Premium', path: '/premium', resource: 'premium', action: 'read', keywords: ['assinatura', 'plano'] },
      { label: 'Settings', path: '/settings', resource: 'settings', action: 'read', keywords: ['configurações'] },
      { label: 'Métricas', path: '/metrics', resource: 'metrics', action: 'read', keywords: ['analytics'] },
      { label: 'Qualidade', path: '/data-quality', resource: 'data-quality', action: 'read', keywords: ['data quality'] },
      { label: 'Permissões', path: '/permissions', resource: 'permissions', action: 'read', keywords: ['rbac', 'roles'] },
    ],
  },
]

import { lazy, Suspense, useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthModule } from '../modules/auth/AuthModule'
import { Layout } from '../shared/ui/Layout'
import { LoadingSpinner } from '../shared/ui/components'
import { Toaster } from '../shared/ui/toast'
import { useAuthStore } from '../shared/hooks/useAuthStore'
import { PermissionRoute } from './PermissionRoute'

// Lazy-loaded route modules — each becomes a separate chunk so the initial
// bundle ships only the auth + layout shell. Modules are loaded on demand
// when the user navigates to the corresponding route.
const OverviewModule = lazy(() =>
  import('../modules/overview/OverviewModule').then((m) => ({ default: m.OverviewModule })),
)
const MembersModule = lazy(() =>
  import('../modules/members/MembersModule').then((m) => ({ default: m.MembersModule })),
)
const ExercisesModule = lazy(() =>
  import('../modules/exercises/ExercisesModule').then((m) => ({ default: m.ExercisesModule })),
)
const MuscleGroupsModule = lazy(() =>
  import('../modules/muscle-groups/MuscleGroupsModule').then((m) => ({ default: m.MuscleGroupsModule })),
)
const TemplatesModule = lazy(() =>
  import('../modules/templates/TemplatesModule').then((m) => ({ default: m.TemplatesModule })),
)
const WorkoutLibrary = lazy(() =>
  import('../modules/templates/pages/WorkoutLibrary').then((m) => ({ default: m.WorkoutLibrary })),
)
const RankingModule = lazy(() =>
  import('../modules/ranking/RankingModule').then((m) => ({ default: m.RankingModule })),
)
const ModerationModule = lazy(() =>
  import('../modules/moderation/ModerationModule').then((m) => ({ default: m.ModerationModule })),
)
const SocialPreferencesModule = lazy(() =>
  import('../modules/preferences/SocialPreferencesModule').then((m) => ({ default: m.SocialPreferencesModule })),
)
const GamificationModule = lazy(() =>
  import('../modules/gamification/GamificationModule').then((m) => ({ default: m.GamificationModule })),
)
const PrivacyModule = lazy(() =>
  import('../modules/privacy/PrivacyModule').then((m) => ({ default: m.PrivacyModule })),
)
const AuditLogModule = lazy(() =>
  import('../modules/audit/AuditLogModule').then((m) => ({ default: m.AuditLogModule })),
)
const AgendaModule = lazy(() =>
  import('../modules/agenda/AgendaModule').then((m) => ({ default: m.AgendaModule })),
)
const NoShowModule = lazy(() =>
  import('../modules/noshow/NoShowModule').then((m) => ({ default: m.NoShowModule })),
)
const BrandingModule = lazy(() =>
  import('../modules/branding/BrandingModule').then((m) => ({ default: m.BrandingModule })),
)
const ReferralsModule = lazy(() =>
  import('../modules/referrals/ReferralsModule').then((m) => ({ default: m.ReferralsModule })),
)
const PremiumModule = lazy(() =>
  import('../modules/premium/PremiumModule').then((m) => ({ default: m.PremiumModule })),
)
const SettingsModule = lazy(() =>
  import('../modules/settings/SettingsModule').then((m) => ({ default: m.SettingsModule })),
)
const MetricsModule = lazy(() =>
  import('../modules/metrics/MetricsModule').then((m) => ({ default: m.MetricsModule })),
)
const PermissionsModule = lazy(() =>
  import('../modules/permissions/PermissionsModule').then((m) => ({ default: m.PermissionsModule })),
)
const ConsultationsOpsModule = lazy(() =>
  import('../modules/consultations/ConsultationsOpsModule').then((m) => ({ default: m.ConsultationsOpsModule })),
)
const MarketplaceOpsModule = lazy(() =>
  import('../modules/marketplace/MarketplaceOpsModule').then((m) => ({ default: m.MarketplaceOpsModule })),
)
const SocialOpsModule = lazy(() =>
  import('../modules/social-ops/SocialOpsModule').then((m) => ({ default: m.SocialOpsModule })),
)
const ComplianceOpsModule = lazy(() =>
  import('../modules/compliance-ops/ComplianceOpsModule').then((m) => ({ default: m.ComplianceOpsModule })),
)
const DataQualityModule = lazy(() =>
  import('../modules/data-quality/DataQualityModule').then((m) => ({ default: m.DataQualityModule })),
)

function RouteFallback() {
  return <LoadingSpinner message="Carregando módulo..." />
}

export function App() {
  const { isAuthenticated, isRestoringSession, loadUser } = useAuthStore()

  useEffect(() => {
    loadUser()
  }, [loadUser])

  // Enquanto a sessão não resolve, nenhuma rota pode ser decidida: renderizar
  // o redirect para /login descarta o caminho pedido, e ao hidratar o /login
  // manda para /overview. O efeito era um F5 em qualquer módulo cair no
  // overview, e link direto nunca funcionar.
  if (isRestoringSession) {
    return <LoadingSpinner message="Restaurando sessão..." />
  }

  return (
    <>
      <Toaster />
      <Routes>
      <Route path="/login" element={
        isAuthenticated ? <Navigate to="/overview" replace /> : <AuthModule />
      } />
      <Route path="/" element={
        isAuthenticated ? <Layout /> : <Navigate to="/login" replace />
      }>
        <Route index element={<Navigate to="/overview" replace />} />
        {/* Gestão */}
        <Route path="overview" element={<PermissionRoute resource="overview" action="read"><Suspense fallback={<RouteFallback />}><OverviewModule /></Suspense></PermissionRoute>} />
        <Route path="members" element={<PermissionRoute resource="members" action="read"><Suspense fallback={<RouteFallback />}><MembersModule /></Suspense></PermissionRoute>} />
        <Route path="exercises" element={<PermissionRoute resource="exercises" action="read"><Suspense fallback={<RouteFallback />}><ExercisesModule /></Suspense></PermissionRoute>} />
        <Route path="muscle-groups" element={<PermissionRoute resource="muscle-groups" action="read"><Suspense fallback={<RouteFallback />}><MuscleGroupsModule /></Suspense></PermissionRoute>} />
        <Route path="templates" element={<PermissionRoute resource="templates" action="read"><Suspense fallback={<RouteFallback />}><WorkoutLibrary /></Suspense></PermissionRoute>} />
        <Route path="templates/manage" element={<PermissionRoute resource="templates" action="read"><Suspense fallback={<RouteFallback />}><TemplatesModule /></Suspense></PermissionRoute>} />
        <Route path="consultations-ops" element={<PermissionRoute resource="consultations" action="read"><Suspense fallback={<RouteFallback />}><ConsultationsOpsModule /></Suspense></PermissionRoute>} />
        <Route path="marketplace-ops" element={<PermissionRoute resource="marketplace" action="read"><Suspense fallback={<RouteFallback />}><MarketplaceOpsModule /></Suspense></PermissionRoute>} />
        {/* Social */}
        <Route path="ranking" element={<PermissionRoute resource="ranking" action="read"><Suspense fallback={<RouteFallback />}><RankingModule /></Suspense></PermissionRoute>} />
        <Route path="moderation" element={<PermissionRoute resource="moderation" action="read"><Suspense fallback={<RouteFallback />}><ModerationModule /></Suspense></PermissionRoute>} />
        <Route path="preferences" element={<PermissionRoute resource="preferences" action="read"><Suspense fallback={<RouteFallback />}><SocialPreferencesModule /></Suspense></PermissionRoute>} />
        <Route path="social-ops" element={<PermissionRoute resource="social-ops" action="read"><Suspense fallback={<RouteFallback />}><SocialOpsModule /></Suspense></PermissionRoute>} />
        {/* Gamificação */}
        <Route path="gamification" element={<PermissionRoute resource="gamification" action="read"><Suspense fallback={<RouteFallback />}><GamificationModule /></Suspense></PermissionRoute>} />
        {/* Compliance */}
        <Route path="privacy" element={<PermissionRoute resource="privacy" action="read"><Suspense fallback={<RouteFallback />}><PrivacyModule /></Suspense></PermissionRoute>} />
        <Route path="audit" element={<PermissionRoute resource="audit" action="read"><Suspense fallback={<RouteFallback />}><AuditLogModule /></Suspense></PermissionRoute>} />
        <Route path="compliance-ops" element={<PermissionRoute resource="compliance" action="read"><Suspense fallback={<RouteFallback />}><ComplianceOpsModule /></Suspense></PermissionRoute>} />
        {/* Agenda */}
        <Route path="agenda" element={<PermissionRoute resource="slots" action="read"><Suspense fallback={<RouteFallback />}><AgendaModule /></Suspense></PermissionRoute>} />
        <Route path="noshow" element={<PermissionRoute resource="noshow" action="read"><Suspense fallback={<RouteFallback />}><NoShowModule /></Suspense></PermissionRoute>} />
        {/* Configurações */}
        <Route path="branding" element={<PermissionRoute resource="branding" action="read"><Suspense fallback={<RouteFallback />}><BrandingModule /></Suspense></PermissionRoute>} />
        <Route path="referrals" element={<PermissionRoute resource="referrals" action="read"><Suspense fallback={<RouteFallback />}><ReferralsModule /></Suspense></PermissionRoute>} />
        <Route path="premium" element={<PermissionRoute resource="premium" action="read"><Suspense fallback={<RouteFallback />}><PremiumModule /></Suspense></PermissionRoute>} />
        <Route path="settings" element={<PermissionRoute resource="settings" action="read"><Suspense fallback={<RouteFallback />}><SettingsModule /></Suspense></PermissionRoute>} />
        <Route path="metrics" element={<PermissionRoute resource="metrics" action="read"><Suspense fallback={<RouteFallback />}><MetricsModule /></Suspense></PermissionRoute>} />
        <Route path="data-quality" element={<PermissionRoute resource="data-quality" action="read"><Suspense fallback={<RouteFallback />}><DataQualityModule /></Suspense></PermissionRoute>} />
        <Route path="permissions" element={<PermissionRoute resource="permissions" action="read"><Suspense fallback={<RouteFallback />}><PermissionsModule /></Suspense></PermissionRoute>} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    </>
  )
}

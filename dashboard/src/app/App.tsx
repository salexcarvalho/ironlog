import { Suspense, lazy, useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthModule } from '../modules/auth/AuthModule'
import { Layout } from '../shared/ui/Layout'
import { useAuthStore } from '../shared/hooks/useAuthStore'
import { PermissionRoute } from './PermissionRoute'
import { LoadingSpinner } from '../shared/ui/components'

// Route-level code splitting: each module is loaded on first navigation.
const OverviewModule = lazy(() => import('../modules/overview/OverviewModule').then((m) => ({ default: m.OverviewModule })))
const MembersModule = lazy(() => import('../modules/members/MembersModule').then((m) => ({ default: m.MembersModule })))
const ExercisesModule = lazy(() => import('../modules/exercises/ExercisesModule').then((m) => ({ default: m.ExercisesModule })))
const MuscleGroupsModule = lazy(() => import('../modules/muscle-groups/MuscleGroupsModule').then((m) => ({ default: m.MuscleGroupsModule })))
const TemplatesModule = lazy(() => import('../modules/templates/TemplatesModule').then((m) => ({ default: m.TemplatesModule })))
const WorkoutLibrary = lazy(() => import('../modules/templates/pages/WorkoutLibrary').then((m) => ({ default: m.WorkoutLibrary })))
const RankingModule = lazy(() => import('../modules/ranking/RankingModule').then((m) => ({ default: m.RankingModule })))
const ModerationModule = lazy(() => import('../modules/moderation/ModerationModule').then((m) => ({ default: m.ModerationModule })))
const SocialPreferencesModule = lazy(() => import('../modules/preferences/SocialPreferencesModule').then((m) => ({ default: m.SocialPreferencesModule })))
const GamificationModule = lazy(() => import('../modules/gamification/GamificationModule').then((m) => ({ default: m.GamificationModule })))
const PrivacyModule = lazy(() => import('../modules/privacy/PrivacyModule').then((m) => ({ default: m.PrivacyModule })))
const AuditLogModule = lazy(() => import('../modules/audit/AuditLogModule').then((m) => ({ default: m.AuditLogModule })))
const AgendaModule = lazy(() => import('../modules/agenda/AgendaModule').then((m) => ({ default: m.AgendaModule })))
const NoShowModule = lazy(() => import('../modules/noshow/NoShowModule').then((m) => ({ default: m.NoShowModule })))
const BrandingModule = lazy(() => import('../modules/branding/BrandingModule').then((m) => ({ default: m.BrandingModule })))
const ReferralsModule = lazy(() => import('../modules/referrals/ReferralsModule').then((m) => ({ default: m.ReferralsModule })))
const PremiumModule = lazy(() => import('../modules/premium/PremiumModule').then((m) => ({ default: m.PremiumModule })))
const SettingsModule = lazy(() => import('../modules/settings/SettingsModule').then((m) => ({ default: m.SettingsModule })))
const MetricsModule = lazy(() => import('../modules/metrics/MetricsModule').then((m) => ({ default: m.MetricsModule })))
const PermissionsModule = lazy(() => import('../modules/permissions/PermissionsModule').then((m) => ({ default: m.PermissionsModule })))
const ConsultationsOpsModule = lazy(() => import('../modules/consultations/ConsultationsOpsModule').then((m) => ({ default: m.ConsultationsOpsModule })))
const MarketplaceOpsModule = lazy(() => import('../modules/marketplace/MarketplaceOpsModule').then((m) => ({ default: m.MarketplaceOpsModule })))
const SocialOpsModule = lazy(() => import('../modules/social-ops/SocialOpsModule').then((m) => ({ default: m.SocialOpsModule })))
const ComplianceOpsModule = lazy(() => import('../modules/compliance-ops/ComplianceOpsModule').then((m) => ({ default: m.ComplianceOpsModule })))
const DataQualityModule = lazy(() => import('../modules/data-quality/DataQualityModule').then((m) => ({ default: m.DataQualityModule })))

export function App() {
  const { isAuthenticated, loadUser } = useAuthStore()

  useEffect(() => {
    loadUser()
  }, [loadUser])

  return (
    <Suspense fallback={<LoadingSpinner />}>
    <Routes>
      <Route path="/login" element={
        isAuthenticated ? <Navigate to="/overview" replace /> : <AuthModule />
      } />
      <Route path="/" element={
        isAuthenticated ? <Layout /> : <Navigate to="/login" replace />
      }>
        <Route index element={<Navigate to="/overview" replace />} />
        {/* Gestão */}
        <Route path="overview" element={<PermissionRoute resource="overview" action="read"><OverviewModule /></PermissionRoute>} />
        <Route path="members" element={<PermissionRoute resource="members" action="read"><MembersModule /></PermissionRoute>} />
        <Route path="exercises" element={<PermissionRoute resource="exercises" action="read"><ExercisesModule /></PermissionRoute>} />
        <Route path="muscle-groups" element={<PermissionRoute resource="muscle-groups" action="read"><MuscleGroupsModule /></PermissionRoute>} />
        <Route path="templates" element={<PermissionRoute resource="templates" action="read"><WorkoutLibrary /></PermissionRoute>} />
        <Route path="templates/manage" element={<PermissionRoute resource="templates" action="read"><TemplatesModule /></PermissionRoute>} />
        <Route path="consultations-ops" element={<PermissionRoute resource="consultations" action="read"><ConsultationsOpsModule /></PermissionRoute>} />
        <Route path="marketplace-ops" element={<PermissionRoute resource="marketplace" action="read"><MarketplaceOpsModule /></PermissionRoute>} />
        {/* Social */}
        <Route path="ranking" element={<PermissionRoute resource="ranking" action="read"><RankingModule /></PermissionRoute>} />
        <Route path="moderation" element={<PermissionRoute resource="moderation" action="read"><ModerationModule /></PermissionRoute>} />
        <Route path="preferences" element={<PermissionRoute resource="preferences" action="read"><SocialPreferencesModule /></PermissionRoute>} />
        <Route path="social-ops" element={<PermissionRoute resource="social-ops" action="read"><SocialOpsModule /></PermissionRoute>} />
        {/* Gamificação */}
        <Route path="gamification" element={<PermissionRoute resource="gamification" action="read"><GamificationModule /></PermissionRoute>} />
        {/* Compliance */}
        <Route path="privacy" element={<PermissionRoute resource="privacy" action="read"><PrivacyModule /></PermissionRoute>} />
        <Route path="audit" element={<PermissionRoute resource="audit" action="read"><AuditLogModule /></PermissionRoute>} />
        <Route path="compliance-ops" element={<PermissionRoute resource="compliance" action="read"><ComplianceOpsModule /></PermissionRoute>} />
        {/* Agenda */}
        <Route path="agenda" element={<PermissionRoute resource="slots" action="read"><AgendaModule /></PermissionRoute>} />
        <Route path="noshow" element={<PermissionRoute resource="noshow" action="read"><NoShowModule /></PermissionRoute>} />
        {/* Configurações */}
        <Route path="branding" element={<PermissionRoute resource="branding" action="read"><BrandingModule /></PermissionRoute>} />
        <Route path="referrals" element={<PermissionRoute resource="referrals" action="read"><ReferralsModule /></PermissionRoute>} />
        <Route path="premium" element={<PermissionRoute resource="premium" action="read"><PremiumModule /></PermissionRoute>} />
        <Route path="settings" element={<PermissionRoute resource="settings" action="read"><SettingsModule /></PermissionRoute>} />
        <Route path="metrics" element={<PermissionRoute resource="metrics" action="read"><MetricsModule /></PermissionRoute>} />
        <Route path="data-quality" element={<PermissionRoute resource="data-quality" action="read"><DataQualityModule /></PermissionRoute>} />
        <Route path="permissions" element={<PermissionRoute resource="permissions" action="read"><PermissionsModule /></PermissionRoute>} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    </Suspense>
  )
}

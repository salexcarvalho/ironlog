import { useEffect } from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import { AuthModule } from '../modules/auth/AuthModule'
import { OverviewModule } from '../modules/overview/OverviewModule'
import { MembersModule } from '../modules/members/MembersModule'
import { ExercisesModule } from '../modules/exercises/ExercisesModule'
import { MuscleGroupsModule } from '../modules/muscle-groups/MuscleGroupsModule'
import { TemplatesModule } from '../modules/templates/TemplatesModule'
import { WorkoutLibrary } from '../modules/templates/pages/WorkoutLibrary'
import { RankingModule } from '../modules/ranking/RankingModule'
import { ModerationModule } from '../modules/moderation/ModerationModule'
import { SocialPreferencesModule } from '../modules/preferences/SocialPreferencesModule'
import { GamificationModule } from '../modules/gamification/GamificationModule'
import { PrivacyModule } from '../modules/privacy/PrivacyModule'
import { AuditLogModule } from '../modules/audit/AuditLogModule'
import { AgendaModule } from '../modules/agenda/AgendaModule'
import { NoShowModule } from '../modules/noshow/NoShowModule'
import { BrandingModule } from '../modules/branding/BrandingModule'
import { ReferralsModule } from '../modules/referrals/ReferralsModule'
import { PremiumModule } from '../modules/premium/PremiumModule'
import { SettingsModule } from '../modules/settings/SettingsModule'
import { MetricsModule } from '../modules/metrics/MetricsModule'
import { PermissionsModule } from '../modules/permissions/PermissionsModule'
import { ConsultationsOpsModule } from '../modules/consultations/ConsultationsOpsModule'
import { MarketplaceOpsModule } from '../modules/marketplace/MarketplaceOpsModule'
import { SocialOpsModule } from '../modules/social-ops/SocialOpsModule'
import { ComplianceOpsModule } from '../modules/compliance-ops/ComplianceOpsModule'
import { DataQualityModule } from '../modules/data-quality/DataQualityModule'
import { Layout } from '../shared/ui/Layout'
import { useAuthStore } from '../shared/hooks/useAuthStore'
import { PermissionRoute } from './PermissionRoute'

export function App() {
  const { isAuthenticated, loadUser } = useAuthStore()

  useEffect(() => {
    loadUser()
  }, [loadUser])

  return (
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
  )
}

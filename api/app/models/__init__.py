"""IronLog API — Models package. Exports all SQLModel tables for Alembic."""

from app.models.user import UserModel
from app.models.exercise import MuscleGroupModel, ExerciseModel
from app.models.user_level import UserLevelModel
from app.models.password_reset import PasswordResetToken
from app.models.workout import (
    WorkoutSessionModel,
    WorkoutSessionExerciseModel,
    SyncLogModel,
    WorkoutTemplateModel,
    WorkoutTemplateExerciseModel,
)
from app.models.social import (
    SharedWorkoutModel,
    SharedWorkoutLikeModel,
    UserFollowModel,
    CommunityTemplateModel,
)
from app.models.referral import ReferralCodeModel, ReferralClaimModel
from app.models.marketplace import ProfessionalProfileModel
from app.models.consultation import ConsultationModel, ConsultationMessageModel
from app.models.whitelabel import GymBrandingModel
from app.models.gym import GymModel, GymMembershipModel, PermissionModel
from app.models.social_ranking import (
    SocialPreferenceModel,
    LeaderboardSnapshotModel,
    ContentReportModel,
)
from app.models.privacy import PrivacyRequestModel, AuditLogModel
from app.models.management import GymSettingsModel, GymAchievementModel, GymXPRuleModel

# Re-export for Alembic metadata collection
BaseModel = UserModel.metadata

__all__ = [
    "UserModel",
    "MuscleGroupModel",
    "ExerciseModel",
    "UserLevelModel",
    "PasswordResetToken",
    "WorkoutSessionModel",
    "WorkoutSessionExerciseModel",
    "SyncLogModel",
    "SharedWorkoutModel",
    "SharedWorkoutLikeModel",
    "UserFollowModel",
    "CommunityTemplateModel",
    "ReferralCodeModel",
    "ReferralClaimModel",
    "ProfessionalProfileModel",
    "ConsultationModel",
    "ConsultationMessageModel",
    "GymBrandingModel",
    "GymModel",
    "GymMembershipModel",
    "PermissionModel",
    "SocialPreferenceModel",
    "LeaderboardSnapshotModel",
    "ContentReportModel",
    "PrivacyRequestModel",
    "AuditLogModel",
    "GymSettingsModel",
    "GymAchievementModel",
    "GymXPRuleModel",
    "BaseModel",
]

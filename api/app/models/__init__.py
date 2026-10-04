"""IronLog API — Models package. Exports all SQLModel tables for Alembic."""

from app.models.ai_usage import AIUsageModel
from app.models.assigned_workout import AssignedWorkoutExerciseModel, AssignedWorkoutModel
from app.models.consultation import ConsultationMessageModel, ConsultationModel
from app.models.data_export import DataExportModel
from app.models.exercise import ExerciseModel, MuscleGroupModel
from app.models.gym import GymMembershipModel, GymModel, PermissionModel
from app.models.management import (
    ChallengeParticipantModel,
    GymAchievementModel,
    GymChallengeModel,
    GymSettingsModel,
    GymXPRuleModel,
    UserAchievementModel,
)
from app.models.marketplace import ProfessionalProfileModel, ProfessionalReviewModel
from app.models.password_reset import PasswordResetToken
from app.models.payment import InvoiceModel
from app.models.privacy import AuditLogModel, PrivacyRequestModel
from app.models.referral import ReferralClaimModel, ReferralCodeModel
from app.models.social import (
    CommunityTemplateModel,
    SharedWorkoutLikeModel,
    SharedWorkoutModel,
    UserFollowModel,
)
from app.models.social_ranking import (
    ContentReportModel,
    LeaderboardSnapshotModel,
    SocialPreferenceModel,
)
from app.models.user import UserModel
from app.models.user_level import UserLevelModel
from app.models.user_streak import UserStreakModel
from app.models.whitelabel import GymBrandingModel
from app.models.workout import (
    SyncLogModel,
    WorkoutSessionExerciseModel,
    WorkoutSessionModel,
)
from app.models.workout import (
    WorkoutTemplateExerciseModel as WorkoutTemplateExerciseModel,
)
from app.models.workout import (
    WorkoutTemplateModel as WorkoutTemplateModel,
)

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
    "ChallengeParticipantModel",
    "GymAchievementModel",
    "GymChallengeModel",
    "InvoiceModel",
    "UserAchievementModel",
    "GymXPRuleModel",
    "BaseModel",
    "AIUsageModel",
    "AssignedWorkoutExerciseModel",
    "AssignedWorkoutModel",
    "DataExportModel",
    "UserStreakModel",
    "ProfessionalReviewModel",
]

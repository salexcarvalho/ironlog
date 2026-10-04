"""Management router package (multi-tenant dashboard + RBAC).

Split by domain; route registration order matches the former single module.
"""

from fastapi import APIRouter

from app.routers.management import (
    agenda,
    exercises,
    gamification,
    gyms_overview,
    members,
    privacy,
    settings_permissions,
    social,
    templates,
    whitelabel,
)

router = APIRouter()
router.include_router(gyms_overview.router)
router.include_router(members.router)
router.include_router(social.router)
router.include_router(privacy.router)
router.include_router(agenda.router)
router.include_router(exercises.router)
router.include_router(templates.router)
router.include_router(gamification.router)
router.include_router(whitelabel.router)
router.include_router(settings_permissions.router)

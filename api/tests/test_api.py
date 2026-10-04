"""IronLog API — Basic tests for health/auth/exercises routes."""

import json
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from app.core.config import settings
from app.main import app
from app.routers import auth as auth_router


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _response_data(response):
    body = response.json()
    if isinstance(body, dict) and "data" in body:
        return body["data"]
    return body


def _csrf_headers_from_client(client: TestClient) -> dict[str, str]:
    """Build CSRF header map from test client cookies."""
    csrf_token = client.cookies.get(settings.auth_cookie_csrf_name)
    assert csrf_token, "CSRF cookie was not set"
    return {settings.auth_cookie_csrf_header: csrf_token}


def _create_authenticated_user(client: TestClient, prefix: str):
    email = f"{prefix}-{uuid.uuid4().hex[:8]}@example.com"
    password = "securePassword123!"

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "name": f"User {prefix}",
            "email": email,
            "password": password,
        },
    )
    assert register_response.status_code in [201, 200]

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )
    assert login_response.status_code == 200
    payload = _response_data(login_response)
    token = payload["tokens"]["access_token"]
    user_id = payload["user"]["id"]
    return {"Authorization": f"Bearer {token}"}, user_id


def _create_workout_session(client: TestClient, headers: dict[str, str]) -> str:
    session_id = f"ws_{uuid.uuid4().hex[:12]}"
    now_iso = datetime.now(UTC).isoformat()
    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [
                {
                    "type": "create",
                    "entity": "workout_session",
                    "id": session_id,
                    "local_timestamp": now_iso,
                    "data": {
                        "id": session_id,
                        "name": "Treino Social",
                        "started_at": now_iso,
                        "duration_minutes": 48,
                        "total_volume_kg": 4200.0,
                        "exercises": [],
                    },
                }
            ],
            "last_sync_at": None,
        },
    )
    assert response.status_code == 200
    return session_id


def _create_professional_profile(
    client: TestClient,
    headers: dict[str, str],
    *,
    display_name: str,
    specialty: str = "forca",
) -> str:
    response = client.post(
        "/api/v1/marketplace/professionals/me",
        headers=headers,
        json={
            "display_name": display_name,
            "headline": "Profissional IronLog",
            "bio": "Atendimento online e presencial.",
            "specialties": [specialty],
            "service_modes": ["online", "in_person"],
            "city": "Sao Paulo",
            "state": "SP",
            "years_experience": 6,
            "session_price_brl": 129.9,
            "contact_url": "https://wa.me/5511999999999",
            "is_active": True,
        },
    )
    assert response.status_code == 200
    return _response_data(response)["id"]


def _create_owner_gym_context(
    client: TestClient,
    prefix: str,
) -> tuple[dict[str, str], str]:
    headers, _ = _create_authenticated_user(client, prefix)
    gym_slug = f"{prefix.lower()}-{uuid.uuid4().hex[:8]}"
    create_gym_response = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": f"Gym {prefix}", "slug": gym_slug},
    )
    assert create_gym_response.status_code == 200
    gym_id = _response_data(create_gym_response)["id"]
    return {**headers, "X-Gym-Id": gym_id}, gym_id


def _grant_premium(client: TestClient, user_id: str) -> None:
    expires_at_ms = int(((datetime.now(UTC) + timedelta(days=30)).timestamp()) * 1000)
    response = client.post(
        "/api/v1/premium/webhook/revenuecat",
        json={
            "event": {
                "type": "INITIAL_PURCHASE",
                "app_user_id": user_id,
                "expiration_at_ms": expires_at_ms,
            }
        },
    )
    assert response.status_code == 200


def _create_strength_session(
    client: TestClient,
    headers: dict[str, str],
    *,
    started_at: datetime,
    exercise_id: str,
    weight_kg: float,
    reps: int = 10,
    sets: int = 3,
) -> str:
    session_id = f"ws_{uuid.uuid4().hex[:12]}"
    started_iso = started_at.isoformat()
    response = client.post(
        "/api/v1/sync/push",
        headers=headers,
        json={
            "operations": [
                {
                    "type": "create",
                    "entity": "workout_session",
                    "id": session_id,
                    "local_timestamp": started_iso,
                    "data": {
                        "id": session_id,
                        "name": "Treino de Força",
                        "started_at": started_iso,
                        "duration_minutes": 45,
                        "total_volume_kg": weight_kg * reps * sets,
                        "exercises": [
                            {
                                "id": f"wse_{uuid.uuid4().hex[:12]}",
                                "exercise_id": exercise_id,
                                "weight_kg": weight_kg,
                                "reps": reps,
                                "sets": sets,
                                "order_index": 0,
                                "is_completed": True,
                            }
                        ],
                    },
                }
            ],
            "last_sync_at": None,
        },
    )
    assert response.status_code == 200
    return session_id


def test_health_check(client: TestClient):
    """Health endpoint should return 200 and payload."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "data" in data or "status" in data


def test_register_user(client: TestClient):
    """User registration should succeed with unique email."""
    email = f"test-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Test User",
            "email": email,
            "password": "securePassword123!",
        },
    )
    assert response.status_code in [201, 200]


def test_login_user(client: TestClient):
    """User login should succeed after registration."""
    email = f"login-{uuid.uuid4().hex[:8]}@example.com"
    password = "securePassword123!"

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Login Test",
            "email": email,
            "password": password,
        },
    )
    assert register_response.status_code in [201, 200]

    response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )
    assert response.status_code == 200


def test_cookie_auth_allows_users_me_without_bearer_header(client: TestClient):
    """Dashboard flow: login cookie should authenticate /users/me without Authorization header."""
    email = f"cookie-{uuid.uuid4().hex[:8]}@example.com"
    password = "securePassword123!"

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Cookie Login",
            "email": email,
            "password": password,
        },
    )
    assert register_response.status_code in [201, 200]

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )
    assert login_response.status_code == 200

    me_response = client.get("/api/v1/users/me")
    assert me_response.status_code == 200
    me_data = _response_data(me_response)
    assert me_data["email"] == email


def test_refresh_accepts_cookie_when_body_refresh_token_missing(client: TestClient):
    """Refresh should fallback to refresh-token cookie when request body is empty."""
    email = f"cookie-refresh-{uuid.uuid4().hex[:8]}@example.com"
    password = "securePassword123!"

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Cookie Refresh",
            "email": email,
            "password": password,
        },
    )
    assert register_response.status_code in [201, 200]

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )
    assert login_response.status_code == 200

    refresh_response = client.post(
        "/api/v1/auth/refresh",
        headers=_csrf_headers_from_client(client),
    )
    assert refresh_response.status_code == 200
    refresh_data = _response_data(refresh_response)
    assert isinstance(refresh_data.get("access_token"), str)
    assert isinstance(refresh_data.get("refresh_token"), str)


def test_cookie_auth_blocks_mutation_without_csrf_header(client: TestClient):
    """Cookie-based auth must reject unsafe methods when CSRF header is missing."""
    email = f"cookie-csrf-{uuid.uuid4().hex[:8]}@example.com"
    password = "securePassword123!"

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Cookie CSRF",
            "email": email,
            "password": password,
        },
    )
    assert register_response.status_code in [201, 200]

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )
    assert login_response.status_code == 200

    no_csrf_patch = client.patch(
        "/api/v1/users/me",
        json={"name": "CSRF Should Fail"},
    )
    assert no_csrf_patch.status_code == 403

    with_csrf_patch = client.patch(
        "/api/v1/users/me",
        headers=_csrf_headers_from_client(client),
        json={"name": "CSRF Pass"},
    )
    assert with_csrf_patch.status_code == 200


def test_refresh_cookie_flow_requires_csrf_header(client: TestClient):
    """Refresh using cookie token should reject requests without CSRF header."""
    email = f"cookie-refresh-csrf-{uuid.uuid4().hex[:8]}@example.com"
    password = "securePassword123!"

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Cookie Refresh CSRF",
            "email": email,
            "password": password,
        },
    )
    assert register_response.status_code in [201, 200]

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )
    assert login_response.status_code == 200

    missing_csrf = client.post("/api/v1/auth/refresh")
    assert missing_csrf.status_code == 403

    with_csrf = client.post(
        "/api/v1/auth/refresh",
        headers=_csrf_headers_from_client(client),
    )
    assert with_csrf.status_code == 200


def test_auth_email_normalization_is_case_insensitive(client: TestClient):
    """Register/login should normalize email and avoid case-sensitive duplicates."""
    email_lower = f"norm-{uuid.uuid4().hex[:8]}@example.com"
    email_upper = email_lower.upper()
    password = "securePassword123!"

    register_response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Normalize Test",
            "email": email_upper,
            "password": password,
        },
    )
    assert register_response.status_code in [201, 200]

    duplicate_case_response = client.post(
        "/api/v1/auth/register",
        json={
            "name": "Normalize Test Duplicate",
            "email": email_lower,
            "password": password,
        },
    )
    assert duplicate_case_response.status_code == 409

    login_response = client.post(
        "/api/v1/auth/login",
        json={
            "email": email_upper,
            "password": password,
        },
    )
    assert login_response.status_code == 200


def test_social_login_creates_and_reuses_account(client: TestClient, monkeypatch):
    """Social login should create account once and then reuse existing user."""
    provider_user_id = f"google-{uuid.uuid4().hex[:8]}"
    email = f"social-{uuid.uuid4().hex[:8]}@example.com"
    expires_at = int((datetime.now(UTC) + timedelta(minutes=30)).timestamp())

    async def _fake_verify_google_id_token(_: str) -> dict:
        return {
            "sub": provider_user_id,
            "email": email,
            "email_verified": "true",
            "name": "Social User",
            "picture": "https://example.com/avatar.png",
            "iss": "https://accounts.google.com",
            "aud": "test-client-id",
            "exp": str(expires_at),
        }

    monkeypatch.setattr(
        auth_router,
        "_verify_google_id_token",
        _fake_verify_google_id_token,
    )

    first = client.post(
        "/api/v1/auth/social-login",
        json={
            "provider": "google",
            "provider_user_id": provider_user_id,
            "id_token": "fake-token",
            "email": email,
            "name": "Social User",
        },
    )
    assert first.status_code == 200
    first_body = first.json()
    first_user = (first_body.get("data") or first_body).get("user")
    assert first_user is not None

    second = client.post(
        "/api/v1/auth/social-login",
        json={
            "provider": "google",
            "provider_user_id": provider_user_id,
            "id_token": "fake-token",
            "email": email,
            "name": "Social User Updated",
        },
    )
    assert second.status_code == 200
    second_body = second.json()
    second_user = (second_body.get("data") or second_body).get("user")
    assert second_user is not None
    assert second_user["id"] == first_user["id"]


def test_social_login_rejects_unsupported_provider(client: TestClient):
    """Non-Google providers must be rejected until server-side verification exists."""
    response = client.post(
        "/api/v1/auth/social-login",
        json={
            "provider": "facebook",
            "provider_user_id": f"fb-{uuid.uuid4().hex[:8]}",
            "id_token": "fake-token",
            "email": f"fb-{uuid.uuid4().hex[:6]}@example.com",
            "name": "Facebook User",
        },
    )
    assert response.status_code == 501


def test_update_profile_patch_returns_updated_user(client: TestClient):
    """PATCH /users/me should return updated profile payload."""
    headers, _ = _create_authenticated_user(client, "profile-patch")

    response = client.patch(
        "/api/v1/users/me",
        headers=headers,
        json={
            "name": "Novo Nome",
            "weekly_goal": 5,
            "unit_system": "lb",
        },
    )

    assert response.status_code == 200
    body = _response_data(response)
    assert body["name"] == "Novo Nome"
    assert body["weekly_goal"] == 5
    assert body["unit_system"] == "lb"


def test_exercise_list(client: TestClient):
    """Exercise library endpoint should return 200."""
    response = client.get("/api/v1/exercises/")
    assert response.status_code == 200
    payload = response.json()
    assert payload["success"] is True
    assert isinstance(payload.get("data"), list)
    assert payload["data"], "Exercise list should not be empty"
    sample = payload["data"][0]
    assert "modality" in sample
    assert "tracking_type" in sample
    assert "image_asset" in sample


def test_muscle_groups(client: TestClient):
    """Muscle groups endpoint should return 200."""
    response = client.get("/api/v1/exercises/muscle-groups")
    assert response.status_code == 200


def test_social_feed_share_like_follow_flow(client: TestClient):
    """Social flow should allow share, like, follow and filtered feed."""
    headers_author, author_user_id = _create_authenticated_user(client, "author")
    headers_viewer, _ = _create_authenticated_user(client, "viewer")
    session_id = _create_workout_session(client, headers_author)

    share_response = client.post(
        f"/api/v1/social/workouts/{session_id}/share",
        headers=headers_author,
        json={"caption": "Treino intenso de peito e triceps"},
    )
    assert share_response.status_code == 200

    feed_response = client.get(
        "/api/v1/social/feed?filter=recent&limit=10",
        headers=headers_viewer,
    )
    assert feed_response.status_code == 200
    feed_items = _response_data(feed_response)
    assert isinstance(feed_items, list)
    assert any(item.get("workout", {}).get("id") == session_id for item in feed_items)

    like_response = client.post(
        f"/api/v1/social/workouts/{session_id}/like",
        headers=headers_viewer,
    )
    assert like_response.status_code == 200
    like_data = _response_data(like_response)
    assert like_data["liked"] is True
    assert like_data["likes_count"] >= 1

    follow_response = client.post(
        f"/api/v1/social/follow/{author_user_id}",
        headers=headers_viewer,
    )
    assert follow_response.status_code == 200
    follow_data = _response_data(follow_response)
    assert follow_data["following"] is True

    following_feed = client.get(
        "/api/v1/social/feed?filter=following&limit=10",
        headers=headers_viewer,
    )
    assert following_feed.status_code == 200
    following_items = _response_data(following_feed)
    assert any(item.get("workout", {}).get("id") == session_id for item in following_items)


def test_community_template_publish_list_clone_flow(client: TestClient):
    """Community template flow: pending -> approve -> visible -> clone."""
    owner_headers, gym_id = _create_owner_gym_context(client, "tpl-owner")
    headers_consumer, _ = _create_authenticated_user(client, "tpl-consumer")

    exercises_response = client.get(
        "/api/v1/management/exercises",
        headers=owner_headers,
    )
    assert exercises_response.status_code == 200
    payload = _response_data(exercises_response)
    # /management/exercises is paginated ({items, total, page, page_size}),
    # matching what the dashboard sends (page/page_size query params).
    exercises = payload["items"] if isinstance(payload, dict) else payload
    assert isinstance(exercises, list) and exercises
    exercise_id = exercises[0]["id"]

    create_template_response = client.post(
        "/api/v1/management/workout-templates",
        headers=owner_headers,
        json={
            "name": "PPL Intermediario",
            "description": "Push Pull Legs para 6 dias",
            "exercises": [
                {
                    "exercise_id": exercise_id,
                    "order_index": 0,
                    "default_sets": 4,
                    "default_reps": 10,
                }
            ],
        },
    )
    assert create_template_response.status_code == 200
    template_id = _response_data(create_template_response)["id"]

    publish_response = client.post(
        f"/api/v1/management/workout-templates/{template_id}/publish",
        headers=owner_headers,
    )
    assert publish_response.status_code == 200
    publish_data = _response_data(publish_response)
    community_template_id = publish_data["community_template_id"]
    assert publish_data["approval_status"] == "pending"

    list_pending_response = client.get(
        "/api/v1/management/community-templates?status=pending&scope=gym",
        headers=owner_headers,
    )
    assert list_pending_response.status_code == 200
    pending_templates = _response_data(list_pending_response)
    assert any(item.get("id") == community_template_id for item in pending_templates)

    list_response = client.get(
        f"/api/v1/community/templates?sort=popular&scope=gym&gym_id={gym_id}&limit=10",
        headers=headers_consumer,
    )
    assert list_response.status_code == 200
    templates = _response_data(list_response)
    assert all(item.get("id") != community_template_id for item in templates)

    approve_response = client.post(
        f"/api/v1/management/community-templates/{community_template_id}/approve",
        headers=owner_headers,
    )
    assert approve_response.status_code == 200
    approved = _response_data(approve_response)
    assert approved["approval_status"] == "approved"

    clone_response = client.post(
        f"/api/v1/community/templates/{community_template_id}/clone",
        headers=headers_consumer,
    )
    assert clone_response.status_code == 200
    clone_data = _response_data(clone_response)
    assert clone_data["template_id"] == community_template_id
    assert clone_data["cloned_workout_template_id"]


def test_marketplace_list_requires_auth(client: TestClient):
    """Marketplace listing must require authenticated user."""
    # The module-scoped TestClient keeps cookies from earlier login tests;
    # an "unauthenticated" assertion is only meaningful without them.
    client.cookies.clear()
    response = client.get("/api/v1/marketplace/professionals")
    assert response.status_code in [401, 403]


def test_marketplace_upsert_list_detail_flow(client: TestClient):
    """Marketplace should support upsert my profile and public list/detail."""
    headers_pro, _ = _create_authenticated_user(client, "pro")
    headers_viewer, _ = _create_authenticated_user(client, "pro-viewer")

    upsert_response = client.post(
        "/api/v1/marketplace/professionals/me",
        headers=headers_pro,
        json={
            "display_name": "Carlos Silva",
            "headline": "Treinador de força e HIIT",
            "bio": "Atendimento online e presencial com foco em performance.",
            "specialties": ["forca", "hiit", "forca"],
            "service_modes": ["online", "in_person"],
            "city": "Sao Paulo",
            "state": "SP",
            "years_experience": 8,
            "session_price_brl": 149.9,
            "contact_url": "https://wa.me/5511999999999",
            "is_active": True,
        },
    )
    assert upsert_response.status_code == 200
    upsert_data = _response_data(upsert_response)
    professional_id = upsert_data["id"]
    assert upsert_data["display_name"] == "Carlos Silva"
    assert upsert_data["specialties"] == ["forca", "hiit"]
    assert "online" in upsert_data["service_modes"]

    me_response = client.get(
        "/api/v1/marketplace/professionals/me",
        headers=headers_pro,
    )
    assert me_response.status_code == 200
    me_data = _response_data(me_response)
    assert me_data is not None
    assert me_data["id"] == professional_id

    list_response = client.get(
        "/api/v1/marketplace/professionals?specialty=hiit&mode=online&city=Sao",
        headers=headers_viewer,
    )
    assert list_response.status_code == 200
    listed = _response_data(list_response)
    assert any(item["id"] == professional_id for item in listed)

    detail_response = client.get(
        f"/api/v1/marketplace/professionals/{professional_id}",
        headers=headers_viewer,
    )
    assert detail_response.status_code == 200
    detail_data = _response_data(detail_response)
    assert detail_data["id"] == professional_id
    assert detail_data["display_name"] == "Carlos Silva"


def test_consultations_flow_create_list_chat_video(client: TestClient):
    """Consultations flow should support create/list/chat/video endpoints."""
    headers_pro, _ = _create_authenticated_user(client, "consult-pro")
    headers_client, _ = _create_authenticated_user(client, "consult-client")
    professional_id = _create_professional_profile(
        client,
        headers_pro,
        display_name="Consultor Pro",
        specialty="hiit",
    )

    create_response = client.post(
        "/api/v1/consultations",
        headers=headers_client,
        json={
            "professional_id": professional_id,
            "plan": "monthly_consultation",
            "topic": "Cardio + HIIT",
            "initial_message": "Quero melhorar meu condicionamento.",
        },
    )
    assert create_response.status_code == 200
    consultation = _response_data(create_response)
    consultation_id = consultation["id"]
    assert consultation["status"] == "confirmed"

    list_client = client.get("/api/v1/consultations", headers=headers_client)
    assert list_client.status_code == 200
    client_items = _response_data(list_client)
    assert any(item["id"] == consultation_id for item in client_items)

    list_pro = client.get("/api/v1/consultations", headers=headers_pro)
    assert list_pro.status_code == 200
    pro_items = _response_data(list_pro)
    assert any(item["id"] == consultation_id for item in pro_items)

    send_message = client.post(
        f"/api/v1/consultations/{consultation_id}/messages",
        headers=headers_pro,
        json={"content": "Vamos começar com 3 sessões por semana."},
    )
    assert send_message.status_code == 200

    messages = client.get(
        f"/api/v1/consultations/{consultation_id}/messages",
        headers=headers_client,
    )
    assert messages.status_code == 200
    message_items = _response_data(messages)
    assert len(message_items) >= 2

    video_call = client.post(
        f"/api/v1/consultations/{consultation_id}/video-call",
        headers=headers_client,
    )
    assert video_call.status_code == 200
    call_data = _response_data(video_call)
    assert call_data["provider"] == "mock"
    assert "join_url" in call_data


def test_ai_workout_plan_generate_with_provider_stub(client: TestClient, monkeypatch):
    """AI endpoint should return a structured plan without external network dependency."""
    headers, user_id = _create_authenticated_user(client, "ai-user")
    # A geração de plano passou a exigir assinatura ativa: o app já a tratava
    # como paga e o endpoint irmão de IA também exige.
    _grant_premium(client, user_id)

    # O stub passou a ser no POST do `LlmClient`: `_call_openrouter` e
    # `_call_openai` saíram quando a instrumentação de custo entrou, e todo o
    # tráfego de LLM passa por um único ponto. Assim o teste continua sem
    # rede e ainda exercita a captura de uso.
    from app.core.config import settings
    from app.services.llm_client import LlmClient

    monkeypatch.setattr(settings, "openrouter_api_key", "chave-de-teste")
    monkeypatch.setattr(settings, "openai_api_key", "chave-de-teste")

    conteudo = json.dumps(
        {
            "title": "Plano Teste IA",
            "rationale": "Plano gerado por stub de teste.",
            "sessions": [
                {
                    "day": "Segunda",
                    "focus": "Força",
                    "exercises": [
                        {"name": "Agachamento", "sets": 4, "reps": "8-10"},
                        {"name": "Supino", "sets": 4, "reps": "8-10"},
                    ],
                }
            ],
        }
    )

    async def _fake_post(self, url, payload, headers_):
        return {
            "choices": [{"message": {"content": conteudo}}],
            "usage": {"prompt_tokens": 800, "completion_tokens": 200, "total_tokens": 1000},
        }

    monkeypatch.setattr(LlmClient, "_post", _fake_post)

    provider_response = client.get("/api/v1/ai/providers/config", headers=headers)
    assert provider_response.status_code == 200
    provider_data = _response_data(provider_response)
    assert provider_data["provider"] in {"openrouter", "openai"}

    generate_response = client.post(
        "/api/v1/ai/workout-plan/generate",
        headers=headers,
        json={
            "objective": "Hipertrofia",
            "level": "intermediate",
            "days_per_week": 4,
            "duration_minutes": 60,
            "equipment": ["barra", "halteres"],
            "limitations": [],
            "notes": "teste automatizado",
        },
    )
    assert generate_response.status_code == 200
    plan = _response_data(generate_response)
    assert plan["title"] == "Plano Teste IA"
    assert isinstance(plan.get("sessions"), list) and plan["sessions"]


def test_whitelabel_upsert_and_public_lookup(client: TestClient):
    """White-label config should upsert and resolve by gym slug."""
    headers_owner, _ = _create_authenticated_user(client, "gym-owner")
    gym_slug = f"academia-titan-{uuid.uuid4().hex[:6]}"

    upsert_response = client.post(
        "/api/v1/whitelabel/config/me",
        headers=headers_owner,
        json={
            "gym_name": "Academia Titan",
            "gym_slug": gym_slug,
            "app_name": "Titan Fitness",
            "primary_color_hex": "#FF6B35",
            "secondary_color_hex": "#101820",
            "logo_url": "https://cdn.example.com/titan-logo.png",
            "support_url": "https://wa.me/5511988887777",
            "onboarding_message": "Bem-vindo a Titan!",
            "is_active": True,
        },
    )
    assert upsert_response.status_code == 200
    branding = _response_data(upsert_response)
    assert branding["gym_slug"] == gym_slug

    me_response = client.get("/api/v1/whitelabel/config/me", headers=headers_owner)
    assert me_response.status_code == 200
    me_data = _response_data(me_response)
    assert me_data["app_name"] == "Titan Fitness"

    public_response = client.get(f"/api/v1/whitelabel/config/{gym_slug}")
    assert public_response.status_code == 200
    public_data = _response_data(public_response)
    assert public_data["gym_name"] == "Academia Titan"


def test_referral_dashboard_and_redeem_flow(client: TestClient):
    """Referral flow should generate a code and redeem it once."""
    headers_referrer, _ = _create_authenticated_user(client, "referrer")
    headers_referred, _ = _create_authenticated_user(client, "referred")

    dashboard_response = client.get(
        "/api/v1/referrals/me",
        headers=headers_referrer,
    )
    assert dashboard_response.status_code == 200
    dashboard = _response_data(dashboard_response)
    referral_code = dashboard["referral_code"]
    assert referral_code

    redeem_response = client.post(
        "/api/v1/referrals/redeem",
        headers=headers_referred,
        json={"code": referral_code},
    )
    assert redeem_response.status_code == 200
    redeemed = _response_data(redeem_response)
    assert redeemed["reward_days"] == 7
    assert redeemed["premium_expires_at"] is not None

    duplicate_redeem = client.post(
        "/api/v1/referrals/redeem",
        headers=headers_referred,
        json={"code": referral_code},
    )
    assert duplicate_redeem.status_code == 409


def test_premium_status_requires_auth(client: TestClient):
    """Premium status should require authenticated user."""
    # The module-scoped TestClient keeps cookies from earlier login tests;
    # an "unauthenticated" assertion is only meaningful without them.
    client.cookies.clear()
    response = client.get("/api/v1/premium/status")
    assert response.status_code in [401, 403]


def test_analytics_summary_requires_auth(client: TestClient):
    """Premium analytics endpoints should require authenticated user."""
    # The module-scoped TestClient keeps cookies from earlier login tests;
    # an "unauthenticated" assertion is only meaningful without them.
    client.cookies.clear()
    response = client.get("/api/v1/analytics/summary")
    assert response.status_code in [401, 403]


def test_plateau_detection_requires_auth(client: TestClient):
    """Plateau detection endpoint should require authenticated user."""
    # The module-scoped TestClient keeps cookies from earlier login tests;
    # an "unauthenticated" assertion is only meaningful without them.
    client.cookies.clear()
    response = client.get("/api/v1/analytics/plateau-detection")
    assert response.status_code in [401, 403]


def test_plateau_detection_identifies_flat_strength_progress(client: TestClient):
    """Plateau detection should flag exercises with flat 1RM trend."""
    headers, user_id = _create_authenticated_user(client, "plateau")
    _grant_premium(client, user_id)

    now = datetime.now(UTC)
    _create_strength_session(
        client,
        headers,
        started_at=now - timedelta(days=35),
        exercise_id="ex_bench_barbell",
        weight_kg=60,
    )
    _create_strength_session(
        client,
        headers,
        started_at=now - timedelta(days=28),
        exercise_id="ex_bench_barbell",
        weight_kg=60,
    )
    _create_strength_session(
        client,
        headers,
        started_at=now - timedelta(days=14),
        exercise_id="ex_bench_barbell",
        weight_kg=60,
    )
    _create_strength_session(
        client,
        headers,
        started_at=now - timedelta(days=7),
        exercise_id="ex_bench_barbell",
        weight_kg=60,
    )

    response = client.get(
        "/api/v1/analytics/plateau-detection?period_days=60&min_points=4&min_improvement_pct=2.5",
        headers=headers,
    )
    assert response.status_code == 200
    data = _response_data(response)
    assert data["detected_count"] >= 1

    bench_entry = next(
        (item for item in data["exercises"] if item["exercise_id"] == "ex_bench_barbell"),
        None,
    )
    assert bench_entry is not None
    assert bench_entry["samples"] >= 4
    assert bench_entry["improvement_pct"] < 2.5
    assert bench_entry["risk_score"] > 0


def test_revenuecat_webhook_accepts_unknown_user(client: TestClient):
    """Webhook should not fail when event has unknown user."""
    response = client.post(
        "/api/v1/premium/webhook/revenuecat",
        json={
            "event": {
                "type": "INITIAL_PURCHASE",
                "app_user_id": "unknown-user",
                "expiration_at_ms": 1796473200000,
            }
        },
    )
    assert response.status_code == 200

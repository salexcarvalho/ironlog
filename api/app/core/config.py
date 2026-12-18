"""IronLog API — Application configuration."""

import json

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

#: Ambientes onde faltar um segredo de integração é aceitável, porque não há
#: usuário real para ser lesado. Qualquer outro nome — staging, homolog,
#: preview, qa — é tratado como ambiente com gente dentro.
LOCAL_ENVS: frozenset[str] = frozenset({"development", "dev", "local", "test", "testing"})


def is_local_env(app_env: str | None) -> bool:
    """Diz se o ambiente é de desenvolvimento local."""
    return (app_env or "").strip().lower() in LOCAL_ENVS


#: Chaves que existem no repositório e portanto não são segredo de ninguém.
_INSECURE_SECRET_KEYS = {
    "",
    "dev-secret-key-change-in-production",
    "change-me",
    "changeme",
    "secret",
}

_INSECURE_STORAGE_KEYS = {"", "minioadmin", "minioadmin123"}


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Server ──
    app_name: str = "ironlog-api"
    app_env: str = "development"
    debug: bool = True
    api_prefix: str = "/api/v1"
    host: str = "0.0.0.0"
    port: int = 8000

    # ── Database ──
    database_url: str = "sqlite+aiosqlite:///./ironlog-dev.db"
    database_url_sync: str = "sqlite:///./ironlog-dev.db"
    # Desliga o pool da engine assíncrona. Necessário em teste: conexões
    # asyncpg ficam presas ao event loop que as criou, e a suíte usa mais de um
    # (o portal do TestClient e o loop dedicado das checagens diretas de banco).
    # Em produção o pool fica ligado — há um loop só.
    database_use_null_pool: bool = False

    # ── Redis ──
    redis_url: str = "redis://localhost:6379/0"

    # ── Auth ──
    secret_key: str = "dev-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60
    refresh_token_expire_days: int = 30
    google_oauth_client_ids: list[str] = []
    admin_secret: str | None = None
    auth_cookie_enabled: bool = True
    auth_cookie_access_name: str = "ironlog_access_token"
    auth_cookie_refresh_name: str = "ironlog_refresh_token"
    auth_cookie_csrf_name: str = "ironlog_csrf_token"
    auth_cookie_csrf_header: str = "X-CSRF-Token"
    auth_cookie_csrf_enabled: bool = True
    auth_cookie_secure: bool = False
    auth_cookie_samesite: str = "lax"
    auth_cookie_domain: str | None = None
    privacy_request_retention_days: int = 365
    audit_log_retention_days: int = 730

    # ── Rate Limiting ──
    rate_limit_per_minute: int = 60
    auth_rate_limit: str = "5/minute"
    sync_rate_limit: str = "30/minute"
    admin_rate_limit: str = "10/minute"
    runtime_schema_sync: bool = True

    # ── Storage (MinIO) ──
    minio_endpoint: str = "localhost:9000"
    minio_public_endpoint: str = "localhost:9000"
    minio_access_key: str = "admin"
    minio_secret_key: str = "minioadmin123"
    minio_secure: bool = False
    minio_default_bucket: str = "ironlog-media"

    # ── Runtime Seeds ──
    seed_auto_enabled: bool = True
    seed_dashboard_enabled: bool = True
    seed_dashboard_gym_name: str = "IronLog HQ"
    seed_dashboard_gym_slug: str = "ironlog-hq"
    seed_dashboard_admin_name: str = "Admin Geral"
    seed_dashboard_admin_email: str = "admin@example.com"
    seed_dashboard_admin_password: str = "ChangeMe123!"

    # ── SonderClub White-label Seed ──
    seed_sonderclub_enabled: bool = False
    seed_sonderclub_gym_name: str = "SonderClub"
    seed_sonderclub_gym_slug: str = "sonderclub"
    seed_sonderclub_admin_name: str = "Admin SonderClub"
    seed_sonderclub_admin_email: str = "admin@sonderclub.com"
    seed_sonderclub_admin_password: str = "ChangeMe123!"
    seed_sonderclub_app_name: str = "SonderClub Training"
    seed_sonderclub_primary_color: str = "#1A1A2E"
    seed_sonderclub_secondary_color: str = "#E94560"
    seed_sonderclub_support_url: str | None = "https://sonderclub.com/suporte"
    seed_sonderclub_onboarding_message: str | None = (
        "Bem-vindo ao SonderClub! Registre seus treinos e evolua com a comunidade."
    )

    # ── Premium / Billing ──
    revenuecat_webhook_secret: str | None = None

    # ── Retenção de dados (`PDR.md` FR-097) ──
    #
    # A rotina de retenção existia em `app/scripts/privacy_maintenance.py`,
    # com teste, e só rodava se alguém digitasse `make privacy-maintenance`.
    # Não havia agendamento nenhum — nem no Celery, nem em cron de deploy —
    # então, em produção, dado que a política manda apagar ficava lá.
    #
    # Hora em UTC do job diário. Madrugada por padrão: a rotina apaga e
    # anonimiza em lote, e é melhor que não concorra com o horário de pico.
    privacy_maintenance_hour_utc: int = 6
    privacy_maintenance_minute_utc: int = 15
    #: Desligar só faz sentido em ambiente onde o job roda por fora.
    privacy_maintenance_enabled: bool = True

    # ── E-mail ──
    #
    # `POST /auth/forgot-password` gravava o token e chamava um stub: em
    # produção o "envio" era uma linha de log, e a resposta ao usuário dizia
    # que o link tinha sido enviado. Quem esquecia a senha não recuperava a
    # conta, e nada no sistema apontava isso.
    #
    # SMTP puro, da biblioteca padrão, em vez de SDK de um provedor: SES,
    # SendGrid, Postmark e Mailgun falam SMTP, então trocar de fornecedor é
    # trocar variável de ambiente.
    #
    # Sem `smtp_host` nada é enviado — e o log diz isso em WARNING, em vez de
    # deixar a impressão de que funcionou.
    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_from: str = "no-reply@ironlog.app"
    smtp_starttls: bool = True
    smtp_timeout_seconds: int = 15
    #: Base do link de redefinição. O token vai como parâmetro `token`.
    password_reset_url_base: str = "https://app.ironlog.com.br/reset-password"

    # ── Pagamentos ──
    #
    # Dois provedores, roteados pelo método que o cliente pede: Pix e boleto vão
    # para o Asaas, cartão para o Stripe. Quem chama pede o método, não o
    # gateway — trocar de provedor depois não mexe no app nem no dashboard.
    #
    # Todos com default `None`. Sem credencial, a rota de checkout recusa com
    # 503 e diz o que falta, em vez de estourar na chamada externa; e o webhook
    # daquele provedor recusa a requisição, em vez de aceitar sem conferir de
    # quem veio.
    stripe_secret_key: str | None = None
    stripe_webhook_secret: str | None = None
    stripe_base_url: str = "https://api.stripe.com/v1"
    #: Janela de tolerância do `t=` do `Stripe-Signature`, em segundos. É o
    #: padrão das bibliotecas oficiais, e existe para que uma requisição
    #: capturada não possa ser reenviada depois.
    stripe_webhook_tolerance_seconds: int = 300

    asaas_api_key: str | None = None
    #: Token estático que o Asaas devolve no header `asaas-access-token`. É
    #: configurado no cadastro do webhook e precisa ter mais de 32 caracteres.
    asaas_webhook_token: str | None = None
    asaas_base_url: str = "https://api.asaas.com/v3"

    # ── AI Providers ──
    ai_provider: str = "openrouter"  # openrouter | openai
    openrouter_api_key: str | None = None
    openrouter_model: str = "openai/gpt-4o-mini"
    openrouter_base_url: str = "https://openrouter.ai/api/v1/chat/completions"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"

    # ── CORS ──
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:8080"]

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS origins from JSON string or keep as list."""
        if isinstance(v, str):
            try:
                return json.loads(v)
            except (json.JSONDecodeError, TypeError):
                return v.split(",")
        return v

    @field_validator("google_oauth_client_ids", mode="before")
    @classmethod
    def parse_google_client_ids(cls, v):
        """Parse Google OAuth client ids from JSON or comma-separated env."""
        if isinstance(v, str):
            text = v.strip()
            if not text:
                return []
            try:
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            except (json.JSONDecodeError, TypeError):
                pass
            return [item.strip() for item in text.split(",") if item.strip()]
        return v

    @field_validator("database_url", mode="before")
    @classmethod
    def ensure_async_driver(cls, v):
        """Garante um driver assíncrono na URL do banco.

        A engine da aplicação é `create_async_engine`, que recusa drivers
        síncronos com `InvalidRequestError: The asyncio extension requires an
        async driver`. Plataformas gerenciadas (Heroku, Railway, Render, Fly)
        entregam `DATABASE_URL` como `postgres://` ou `postgresql://` — sem
        driver — e o `ci-api.yml` fazia o mesmo. Nos dois casos a API morria no
        boot, e a mensagem não aponta para a variável de ambiente.

        Normalizar aqui é mais seguro que documentar: quem escreve a URL não é,
        em geral, quem sabe qual driver o SQLAlchemy carrega.
        """
        if not isinstance(v, str):
            return v
        url = v.strip()
        if url.startswith("postgres://"):
            return "postgresql+asyncpg://" + url[len("postgres://") :]
        if url.startswith("postgresql://"):
            return "postgresql+asyncpg://" + url[len("postgresql://") :]
        if url.startswith("sqlite://") and "+" not in url.split("://", 1)[0]:
            return "sqlite+aiosqlite://" + url[len("sqlite://") :]
        if url.startswith("mysql://"):
            return "mysql+aiomysql://" + url[len("mysql://") :]
        return url

    @field_validator("database_url_sync", mode="before")
    @classmethod
    def ensure_sync_driver(cls, v):
        """Espelho do anterior: o Alembic usa engine síncrona.

        `postgres://` é aceito pelo SQLAlchemy só como `postgresql://`, e um
        driver async aqui quebraria as migrations.
        """
        if not isinstance(v, str):
            return v
        url = v.strip()
        if url.startswith("postgres://"):
            return "postgresql://" + url[len("postgres://") :]
        return url.replace("+asyncpg", "").replace("+aiosqlite", "")

    @field_validator("admin_secret", mode="before")
    @classmethod
    def parse_admin_secret(cls, v):
        """Normalize empty admin secret to None."""
        if isinstance(v, str):
            cleaned = v.strip()
            return cleaned or None
        return v

    @field_validator("auth_cookie_domain", mode="before")
    @classmethod
    def parse_auth_cookie_domain(cls, v):
        """Normalize empty cookie domain to None."""
        if isinstance(v, str):
            cleaned = v.strip()
            return cleaned or None
        return v

    @field_validator("auth_cookie_samesite", mode="before")
    @classmethod
    def parse_auth_cookie_samesite(cls, v):
        """Normalize cookie SameSite and keep accepted values."""
        if isinstance(v, str):
            normalized = v.strip().lower()
            if normalized in {"lax", "strict", "none"}:
                return normalized
        return "lax"

    @field_validator(
        "auth_cookie_enabled",
        "auth_cookie_secure",
        "auth_cookie_csrf_enabled",
        mode="before",
    )
    @classmethod
    def parse_bool_settings(cls, v):
        """Accept common bool env variants."""
        if isinstance(v, bool):
            return v
        if isinstance(v, str):
            normalized = v.strip().lower()
            if normalized in {"1", "true", "yes", "on"}:
                return True
            if normalized in {"0", "false", "no", "off"}:
                return False
        return v

    @field_validator("debug", mode="before")
    @classmethod
    def parse_debug(cls, v):
        """Accept debug/release style values from env providers."""
        if isinstance(v, bool):
            return v
        if isinstance(v, str):
            normalized = v.strip().lower()
            if normalized in {"1", "true", "yes", "on", "debug", "development", "dev"}:
                return True
            if normalized in {"0", "false", "no", "off", "release", "production", "prod"}:
                return False
        return v

    @field_validator("ai_provider", mode="before")
    @classmethod
    def parse_ai_provider(cls, v):
        if isinstance(v, str):
            normalized = v.strip().lower()
            if normalized in {"openrouter", "openai"}:
                return normalized
        return "openrouter"

    @model_validator(mode="after")
    def validate_production_safety(self):
        """Enforce safer defaults on production-like environments."""
        env = self.app_env.strip().lower()
        if env in {"production", "prod"}:
            # A chave assina e verifica todo JWT da API. O default está no
            # repositório público: subir produção sem trocar significa que
            # qualquer um forja token de qualquer papel em qualquer academia.
            if self.secret_key in _INSECURE_SECRET_KEYS or len(self.secret_key) < 32:
                raise ValueError(
                    "SECRET_KEY must be set to a strong value (>= 32 chars) in production; "
                    "the development default signs JWTs with a key that is public"
                )
            if self.minio_secret_key in _INSECURE_STORAGE_KEYS:
                raise ValueError("MINIO_SECRET_KEY must be changed in production")
            if self.debug:
                raise ValueError("DEBUG must be false in production")
            if self.auth_cookie_enabled and not self.auth_cookie_secure:
                raise ValueError("AUTH_COOKIE_SECURE must be true in production when cookie auth is enabled")
            for origin in self.cors_origins:
                normalized = str(origin).strip().lower()
                if "localhost" in normalized or "127.0.0.1" in normalized:
                    raise ValueError("CORS_ORIGINS cannot include localhost/127.0.0.1 in production")
                # `allow_credentials=True` em app/main.py: com `*` o navegador
                # recusa a resposta, e quem não percebe abre o CORS na marra.
                if normalized == "*":
                    raise ValueError("CORS_ORIGINS cannot be '*' in production")
            if self.seed_dashboard_enabled:
                if self.seed_dashboard_admin_password in {"", "ChangeMe123!"}:
                    raise ValueError("SEED_DASHBOARD_ADMIN_PASSWORD must be changed in production")
                if self.seed_dashboard_admin_email.endswith((".local", "@example.com")):
                    raise ValueError("SEED_DASHBOARD_ADMIN_EMAIL must be a valid production email")
        if self.auth_cookie_samesite == "none" and not self.auth_cookie_secure:
            raise ValueError("AUTH_COOKIE_SECURE must be true when AUTH_COOKIE_SAMESITE is 'none'")
        return self


settings = Settings()

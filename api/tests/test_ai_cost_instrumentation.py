"""IronLog API — Instrumentação de custo e uso de LLM.

Cobre `docs/platform-v2/03-ai-cost-instrumentation.md` (PR 3.1). O módulo
`llm_client.py` estava com 0% de cobertura porque era um esqueleto que
ninguém importava: a tabela de preços existia e nenhuma chamada real passava
por ela. As chamadas de `/ai/workout-plan/generate` gastavam token sem
registrar nada.

Isso pesa desde que a geração virou premium: a academia paga o token e
precisa saber quanto cada tenant custa.

O critério de aceite 4 da spec pede exatamente o teste de integração daqui —
patch do cliente HTTP com resposta sintética, asserção da linha gravada com
os totais certos.
"""

from __future__ import annotations

import json
import uuid
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

pytest.importorskip("sqlmodel")

from sqlalchemy import select

from app.core.config import settings
from app.main import app
from app.models.ai_usage import AIUsageModel
from app.services.llm_client import MODEL_PRICING, AIUsageRecord, LlmClient, LlmProviderError, compute_cost_usd

pytestmark = pytest.mark.contract


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def _data(response):
    body = response.json()
    return body["data"] if isinstance(body, dict) and "data" in body else body


# ── Tabela de preços ──


def test_custo_de_modelo_conhecido():
    # gpt-4o-mini: 0.00015/1k prompt + 0.00060/1k completion.
    # 2000 prompt + 1000 completion = 0.0003 + 0.0006 = 0.0009
    assert compute_cost_usd("gpt-4o-mini", 2000, 1000) == Decimal("0.000900")


def test_custo_de_modelo_desconhecido_e_zero_e_nao_estoura():
    """Critério 2 da spec: modelo fora da tabela loga aviso e custa 0.

    Levantar aqui derrubaria a geração de plano por causa de contabilidade —
    o inverso da prioridade certa.
    """
    assert compute_cost_usd("modelo/que-nao-existe", 1000, 1000) == Decimal("0")


def test_custo_e_quantizado_em_micro_usd():
    """A coluna é `numeric(10, 6)`; o valor tem de caber nela."""
    custo = compute_cost_usd("anthropic/claude-3.5-sonnet", 7, 3)
    assert custo.as_tuple().exponent == -6, custo


def test_custo_zero_para_chamada_sem_token():
    assert compute_cost_usd("gpt-4o", 0, 0) == Decimal("0.000000")


@pytest.mark.parametrize("modelo", sorted(MODEL_PRICING))
def test_todo_modelo_da_tabela_tem_preco_positivo(modelo: str):
    preco = MODEL_PRICING[modelo]
    assert preco.prompt_per_1k > 0 and preco.completion_per_1k > 0


def test_helper_da_classe_bate_com_a_funcao():
    assert LlmClient.cost("gpt-4o", 1000, 500) == compute_cost_usd("gpt-4o", 1000, 500)


# ── Cliente: caminho de sucesso ──


class _RespostaFake:
    def __init__(self, payload: dict, status_code: int = 200):
        self._payload = payload
        self.status_code = status_code

    def json(self) -> dict:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            import httpx

            raise httpx.HTTPStatusError(
                f"status {self.status_code}",
                request=httpx.Request("POST", "https://exemplo"),
                response=httpx.Response(self.status_code),
            )


class _HttpFake:
    """Substitui o `httpx.AsyncClient` — nenhuma rede é tocada."""

    def __init__(self, resposta=None, erro: Exception | None = None):
        self.resposta = resposta
        self.erro = erro
        self.chamadas: list[dict] = []

    async def post(self, url, json=None, headers=None):
        self.chamadas.append({"url": url, "json": json, "headers": headers})
        if self.erro:
            raise self.erro
        return self.resposta


def _resposta_ok(conteudo: str = '{"sessions": []}', usage: dict | None = None):
    corpo = {"choices": [{"message": {"content": conteudo}}]}
    if usage is not None:
        corpo["usage"] = usage
    return _RespostaFake(corpo)


@pytest.fixture
def com_chaves(monkeypatch):
    monkeypatch.setattr(settings, "openrouter_api_key", "chave-openrouter")
    monkeypatch.setattr(settings, "openai_api_key", "chave-openai")


def test_complete_captura_o_uso_do_provedor(com_chaves):
    from tests.conftest import run_async

    http = _HttpFake(_resposta_ok(usage={"prompt_tokens": 1200, "completion_tokens": 400, "total_tokens": 1600}))
    cliente = LlmClient(http_client=http)

    conteudo, registro = run_async(
        cliente.complete(
            provider="openrouter",
            model="openai/gpt-4o-mini",
            prompt="treino",
            system_prompt="json",
            tenant_id="gym_1",
            user_id="user_1",
        )
    )

    assert conteudo == '{"sessions": []}'
    assert registro.prompt_tokens == 1200
    assert registro.completion_tokens == 400
    assert registro.total_tokens == 1600
    assert registro.status == "success"
    assert registro.error_code is None
    assert registro.tenant_id == "gym_1"
    # 1.2k * 0.00015 + 0.4k * 0.00060 = 0.00018 + 0.00024
    assert registro.cost_usd == Decimal("0.000420")


def test_total_de_tokens_e_somado_quando_o_provedor_nao_manda(com_chaves):
    """Alguns modelos da OpenRouter omitem `total_tokens`."""
    from tests.conftest import run_async

    http = _HttpFake(_resposta_ok(usage={"prompt_tokens": 10, "completion_tokens": 7}))
    _, registro = run_async(
        LlmClient(http_client=http).complete(
            provider="openrouter", model="openai/gpt-4o", prompt="p", system_prompt="s"
        )
    )
    assert registro.total_tokens == 17


def test_resposta_sem_bloco_de_uso_nao_estoura(com_chaves):
    from tests.conftest import run_async

    http = _HttpFake(_resposta_ok(usage=None))
    _, registro = run_async(
        LlmClient(http_client=http).complete(
            provider="openrouter", model="openai/gpt-4o", prompt="p", system_prompt="s"
        )
    )
    assert registro.total_tokens == 0
    assert registro.cost_usd == Decimal("0.000000")
    assert registro.status == "success"


def test_conteudo_vazio_ainda_contabiliza_os_tokens(com_chaves):
    """O provedor cobrou; a linha tem de sair mesmo sem conteúdo útil."""
    from tests.conftest import run_async

    http = _HttpFake(_resposta_ok(conteudo="", usage={"prompt_tokens": 500, "completion_tokens": 0}))
    conteudo, registro = run_async(
        LlmClient(http_client=http).complete(
            provider="openrouter", model="openai/gpt-4o-mini", prompt="p", system_prompt="s"
        )
    )
    assert conteudo == ""
    assert registro.prompt_tokens == 500


def test_status_de_fallback_e_propagado_para_o_registro(com_chaves):
    from tests.conftest import run_async

    http = _HttpFake(_resposta_ok(usage={"prompt_tokens": 1, "completion_tokens": 1}))
    _, registro = run_async(
        LlmClient(http_client=http).complete(
            provider="openai", model="gpt-4o-mini", prompt="p", system_prompt="s", status="fallback"
        )
    )
    assert registro.status == "fallback"


def test_openai_e_openrouter_usam_urls_e_headers_diferentes(com_chaves):
    from tests.conftest import run_async

    http_or = _HttpFake(_resposta_ok())
    run_async(
        LlmClient(http_client=http_or).complete(
            provider="openrouter", model="openai/gpt-4o", prompt="p", system_prompt="s"
        )
    )
    http_oa = _HttpFake(_resposta_ok())
    run_async(LlmClient(http_client=http_oa).complete(provider="openai", model="gpt-4o", prompt="p", system_prompt="s"))

    assert http_or.chamadas[0]["url"] == settings.openrouter_base_url
    assert http_oa.chamadas[0]["url"] == LlmClient.OPENAI_URL
    # O header de atribuição da OpenRouter não pode vazar para a OpenAI.
    assert "HTTP-Referer" in http_or.chamadas[0]["headers"]
    assert "HTTP-Referer" not in http_oa.chamadas[0]["headers"]


def test_prompt_nao_e_guardado_no_registro(com_chaves):
    """Regra de PII do módulo: só metadados saem daqui."""
    from tests.conftest import run_async

    http = _HttpFake(_resposta_ok(usage={"prompt_tokens": 1, "completion_tokens": 1}))
    _, registro = run_async(
        LlmClient(http_client=http).complete(
            provider="openrouter", model="openai/gpt-4o", prompt="SEGREDO", system_prompt="s"
        )
    )
    assert "SEGREDO" not in repr(registro)


# ── Cliente: caminhos de erro ──


def test_chave_ausente_gera_registro_de_erro(monkeypatch):
    from tests.conftest import run_async

    monkeypatch.setattr(settings, "openrouter_api_key", None)
    with pytest.raises(LlmProviderError) as exc:
        run_async(
            LlmClient(http_client=_HttpFake(_resposta_ok())).complete(
                provider="openrouter", model="openai/gpt-4o", prompt="p", system_prompt="s"
            )
        )
    registro = exc.value.record
    assert registro.status == "error"
    assert registro.error_code == "not_configured"


def test_erro_http_do_provedor_vira_registro_com_o_status(com_chaves):
    from tests.conftest import run_async

    http = _HttpFake(_RespostaFake({}, status_code=429))
    with pytest.raises(LlmProviderError) as exc:
        run_async(
            LlmClient(http_client=http).complete(
                provider="openrouter", model="openai/gpt-4o", prompt="p", system_prompt="s"
            )
        )
    assert exc.value.record.error_code == "http_429"
    assert exc.value.record.status == "error"


def test_timeout_de_rede_vira_registro_com_o_tipo_do_erro(com_chaves):
    import httpx

    from tests.conftest import run_async

    http = _HttpFake(erro=httpx.ConnectTimeout("estourou"))
    with pytest.raises(LlmProviderError) as exc:
        run_async(
            LlmClient(http_client=http).complete(provider="openai", model="gpt-4o", prompt="p", system_prompt="s")
        )
    assert exc.value.record.error_code == "ConnectTimeout"


def test_registro_de_erro_preserva_tenant_e_usuario(com_chaves):
    """Sem isso, a chamada que falhou não é atribuível a ninguém."""
    from tests.conftest import run_async

    http = _HttpFake(_RespostaFake({}, status_code=500))
    with pytest.raises(LlmProviderError) as exc:
        run_async(
            LlmClient(http_client=http).complete(
                provider="openai",
                model="gpt-4o",
                prompt="p",
                system_prompt="s",
                tenant_id="gym_x",
                user_id="user_x",
            )
        )
    assert exc.value.record.tenant_id == "gym_x"
    assert exc.value.record.user_id == "user_x"


def test_latencia_e_medida_mesmo_na_falha(com_chaves):
    from tests.conftest import run_async

    http = _HttpFake(_RespostaFake({}, status_code=503))
    with pytest.raises(LlmProviderError) as exc:
        run_async(
            LlmClient(http_client=http).complete(provider="openai", model="gpt-4o", prompt="p", system_prompt="s")
        )
    assert exc.value.record.latency_ms >= 0


def test_registro_carrega_a_forma_da_tabela():
    """`AIUsageRecord` e `AIUsageModel` têm de ter os mesmos campos."""
    campos_registro = set(AIUsageRecord.__dataclass_fields__)
    campos_modelo = set(AIUsageModel.model_fields) - {"id", "created_at"}
    assert campos_registro == campos_modelo, campos_registro ^ campos_modelo


# ── Integração pelo endpoint (critério 4 da spec) ──


def _registrar_premium(client: TestClient, prefixo: str) -> dict[str, str]:
    from datetime import UTC, datetime, timedelta

    email = f"{prefixo}-{uuid.uuid4().hex[:8]}@example.com"
    registro = client.post(
        "/api/v1/auth/register",
        json={"name": prefixo, "email": email, "password": "securePassword123!"},
    )
    assert registro.status_code in (200, 201), registro.text
    payload = _data(registro)

    expira = int((datetime.now(UTC) + timedelta(days=30)).timestamp() * 1000)
    webhook = client.post(
        "/api/v1/premium/webhook/revenuecat",
        json={
            "event": {
                "type": "INITIAL_PURCHASE",
                "app_user_id": payload["user"]["id"],
                "product_id": "ironlog_premium_monthly",
                "expiration_at_ms": expira,
            }
        },
    )
    assert webhook.status_code == 200, webhook.text
    return {"Authorization": f"Bearer {payload['tokens']['access_token']}"}, payload["user"]["id"]


def _linhas_de_uso(user_id: str) -> list[AIUsageModel]:
    from app.core.database import async_session_factory
    from tests.conftest import run_async

    async def _buscar():
        async with async_session_factory() as session:
            resultado = await session.execute(
                select(AIUsageModel).where(AIUsageModel.user_id == user_id).order_by(AIUsageModel.created_at)
            )
            return list(resultado.scalars().all())

    return run_async(_buscar())


CORPO = {
    "objective": "hypertrophy",
    "level": "intermediate",
    "days_per_week": 3,
    "duration_minutes": 60,
}


@pytest.fixture
def sem_fallback(monkeypatch):
    """Só um provedor configurado, para o caminho de erro não cair no reserva."""
    monkeypatch.setattr(settings, "ai_provider", "openrouter")
    monkeypatch.setattr(settings, "openrouter_api_key", "chave-openrouter")
    monkeypatch.setattr(settings, "openai_api_key", None)


def _patch_post(monkeypatch, resposta=None, erro=None):
    """Substitui o POST do wrapper — nenhuma chamada real de LLM acontece."""
    chamadas = []

    async def _falso(self, url, payload, headers):
        chamadas.append(url)
        if erro:
            raise erro
        return resposta

    monkeypatch.setattr(LlmClient, "_post", _falso)
    return chamadas


def test_chamada_bem_sucedida_grava_uma_linha_com_os_totais(client: TestClient, monkeypatch, sem_fallback):
    """Critério 1 e 4 da spec: uma linha por chamada, com os totais certos."""
    headers, user_id = _registrar_premium(client, "AiUsageOk")
    _patch_post(
        monkeypatch,
        resposta={
            "choices": [{"message": {"content": '{"sessions": [{"name": "A", "exercises": []}]}'}}],
            "usage": {"prompt_tokens": 2000, "completion_tokens": 1000, "total_tokens": 3000},
        },
    )

    resposta = client.post("/api/v1/ai/workout-plan/generate", headers=headers, json=CORPO)
    assert resposta.status_code == 200, resposta.text

    linhas = _linhas_de_uso(user_id)
    assert len(linhas) == 1, f"a spec exige exatamente uma linha por chamada; vieram {len(linhas)}"

    linha = linhas[0]
    assert linha.prompt_tokens == 2000
    assert linha.completion_tokens == 1000
    assert linha.total_tokens == 3000
    assert linha.status == "success"
    assert linha.provider == "openrouter"
    assert linha.error_code is None
    # 2k * 0.00015 + 1k * 0.00060
    assert Decimal(str(linha.cost_usd)) == Decimal("0.000900")


def test_chamada_que_falha_tambem_grava_linha(client: TestClient, monkeypatch, sem_fallback):
    """Critério 1: 'every successful **or failed** call'.

    Sem isso, um provedor fora do ar some da contabilidade justamente quando
    ela importa para decidir trocar de provedor.
    """
    import httpx

    headers, user_id = _registrar_premium(client, "AiUsageErro")
    _patch_post(
        monkeypatch,
        erro=httpx.HTTPStatusError(
            "429",
            request=httpx.Request("POST", "https://exemplo"),
            response=httpx.Response(429),
        ),
    )

    resposta = client.post("/api/v1/ai/workout-plan/generate", headers=headers, json=CORPO)
    assert resposta.status_code == 503, resposta.text

    linhas = _linhas_de_uso(user_id)
    assert len(linhas) == 1
    assert linhas[0].status == "error"
    assert linhas[0].error_code == "http_429"


def test_fallback_grava_as_duas_tentativas(client: TestClient, monkeypatch):
    """O caminho de fallback é o que mais escondia custo.

    Provedor primário falha, reserva responde: são dois eventos de custo (o
    primeiro pode ter consumido tokens antes de estourar) e a spec pede uma
    linha por chamada, não por requisição.
    """
    import httpx

    monkeypatch.setattr(settings, "ai_provider", "openrouter")
    monkeypatch.setattr(settings, "openrouter_api_key", "chave-openrouter")
    monkeypatch.setattr(settings, "openai_api_key", "chave-openai")

    headers, user_id = _registrar_premium(client, "AiUsageFallback")

    chamadas = []

    async def _falso(self, url, payload, headers_):
        chamadas.append(url)
        if len(chamadas) == 1:
            raise httpx.ConnectTimeout("primário fora do ar")
        return {
            "choices": [{"message": {"content": '{"sessions": []}'}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 50, "total_tokens": 150},
        }

    monkeypatch.setattr(LlmClient, "_post", _falso)

    resposta = client.post("/api/v1/ai/workout-plan/generate", headers=headers, json=CORPO)
    assert resposta.status_code == 200, resposta.text

    linhas = _linhas_de_uso(user_id)
    assert len(linhas) == 2, f"erro + fallback = duas linhas; vieram {len(linhas)}"

    erro, fallback = linhas
    assert erro.status == "error" and erro.provider == "openrouter"
    assert erro.error_code == "ConnectTimeout"
    assert fallback.status == "fallback" and fallback.provider == "openai"
    assert fallback.total_tokens == 150
    # As duas tentativas pertencem à mesma requisição.
    assert erro.request_id == fallback.request_id


def test_tenant_do_header_e_gravado_na_linha(client: TestClient, monkeypatch, sem_fallback):
    headers, user_id = _registrar_premium(client, "AiUsageTenant")
    gym = client.post(
        "/api/v1/management/gyms",
        headers=headers,
        params={"name": "Academia IA", "slug": f"ia-{uuid.uuid4().hex[:8]}"},
    )
    assert gym.status_code == 200, gym.text
    gym_id = _data(gym)["id"]

    _patch_post(
        monkeypatch,
        resposta={
            "choices": [{"message": {"content": '{"sessions": []}'}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5},
        },
    )
    resposta = client.post(
        "/api/v1/ai/workout-plan/generate",
        headers={**headers, "X-Gym-Id": gym_id},
        json=CORPO,
    )
    assert resposta.status_code == 200, resposta.text

    linhas = _linhas_de_uso(user_id)
    assert linhas[-1].tenant_id == gym_id


def test_chamada_sem_tenant_grava_linha_com_tenant_nulo(client: TestClient, monkeypatch, sem_fallback):
    """O endpoint não exige X-Gym-Id; perder a linha seria pior que gravá-la sem academia."""
    headers, user_id = _registrar_premium(client, "AiUsageSemTenant")
    _patch_post(
        monkeypatch,
        resposta={"choices": [{"message": {"content": '{"sessions": []}'}}], "usage": {"prompt_tokens": 1}},
    )

    resposta = client.post("/api/v1/ai/workout-plan/generate", headers=headers, json=CORPO)
    assert resposta.status_code == 200, resposta.text

    linhas = _linhas_de_uso(user_id)
    assert len(linhas) == 1
    assert linhas[0].tenant_id is None


def test_usuario_sem_premium_nao_gera_linha(client: TestClient, monkeypatch, sem_fallback):
    """O gate premium corta antes do provedor — não pode haver custo."""
    email = f"aiusagefree-{uuid.uuid4().hex[:8]}@example.com"
    registro = client.post(
        "/api/v1/auth/register",
        json={"name": "AiUsageFree", "email": email, "password": "securePassword123!"},
    )
    payload = _data(registro)
    headers = {"Authorization": f"Bearer {payload['tokens']['access_token']}"}

    chamadas = _patch_post(monkeypatch, resposta={"choices": [{"message": {"content": "{}"}}]})

    resposta = client.post("/api/v1/ai/workout-plan/generate", headers=headers, json=CORPO)
    assert resposta.status_code == 402, resposta.text
    assert not chamadas, "o provedor foi chamado apesar do gate premium"
    assert not _linhas_de_uso(payload["user"]["id"])


# ── Robustez da resposta do LLM ──


@pytest.mark.parametrize(
    ("conteudo", "motivo"),
    [
        pytest.param('{"sessions": [{"name": "A", "exercises": []}]}', "sessao-sem-day-e-focus", id="forma-errada"),
        pytest.param('{"sessions": []}', "lista-vazia", id="sem-sessao"),
        pytest.param('{"sessions": "segunda e quarta"}', "sessions-nao-e-lista", id="tipo-errado"),
        pytest.param("isso não é json", "json-invalido", id="json-quebrado"),
        pytest.param("[]", "raiz-nao-e-objeto", id="raiz-errada"),
        pytest.param('{"sessions": [{"day": 1, "focus": 2, "exercises": "x"}]}', "tipos-errados", id="tipos-errados"),
    ],
)
def test_resposta_malformada_do_llm_cai_no_plano_padrao(
    client: TestClient, monkeypatch, sem_fallback, conteudo: str, motivo: str
):
    """LLM devolvendo forma errada não pode virar 500.

    `_parse_plan` já tinha o plano padrão para esse caso, mas só checava se
    `sessions` era lista. Uma sessão com `name` no lugar de `day`/`focus` —
    o deslize típico de LLM — passava pelo guard e só estourava ao montar
    `WorkoutPlanGenerateResponse`, fora do try: o usuário premium pagava o
    token e recebia 500.
    """
    headers, _ = _registrar_premium(client, "AiForma")
    _patch_post(
        monkeypatch,
        resposta={"choices": [{"message": {"content": conteudo}}], "usage": {"prompt_tokens": 10}},
    )

    resposta = client.post("/api/v1/ai/workout-plan/generate", headers=headers, json=CORPO)
    assert resposta.status_code == 200, f"{motivo}: {resposta.text}"

    sessoes = _data(resposta)["sessions"]
    assert sessoes, f"{motivo}: o plano padrão não pode vir vazio"
    for sessao in sessoes:
        assert sessao["day"] and sessao["focus"], f"{motivo}: {sessao}"


def test_resposta_em_bloco_de_codigo_e_aceita(client: TestClient, monkeypatch, sem_fallback):
    """Modelos costumam embrulhar o JSON em ```json — já tratado, agora coberto."""
    headers, _ = _registrar_premium(client, "AiCerca")
    plano = '```json\n{"title": "Plano X", "sessions": [{"day": "Segunda", "focus": "Peito", "exercises": []}]}\n```'
    _patch_post(monkeypatch, resposta={"choices": [{"message": {"content": plano}}], "usage": {"prompt_tokens": 5}})

    resposta = client.post("/api/v1/ai/workout-plan/generate", headers=headers, json=CORPO)
    assert resposta.status_code == 200, resposta.text
    assert _data(resposta)["title"] == "Plano X"


def test_plano_valido_do_llm_e_devolvido_como_veio(client: TestClient, monkeypatch, sem_fallback):
    """Contraprova: o guard novo não pode descartar plano bom."""
    headers, _ = _registrar_premium(client, "AiValido")
    plano = {
        "title": "Hipertrofia 3x",
        "rationale": "Divisão ABC",
        "sessions": [
            {"day": "Segunda", "focus": "Peito", "exercises": [{"name": "Supino", "sets": 4, "reps": "8-10"}]},
            {"day": "Quarta", "focus": "Costas", "exercises": []},
        ],
    }
    _patch_post(
        monkeypatch,
        resposta={"choices": [{"message": {"content": json.dumps(plano)}}], "usage": {"prompt_tokens": 20}},
    )

    resposta = client.post("/api/v1/ai/workout-plan/generate", headers=headers, json=CORPO)
    assert resposta.status_code == 200, resposta.text

    dados = _data(resposta)
    assert dados["title"] == "Hipertrofia 3x"
    assert [s["day"] for s in dados["sessions"]] == ["Segunda", "Quarta"]

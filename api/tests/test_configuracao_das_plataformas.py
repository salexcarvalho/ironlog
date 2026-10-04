"""IronLog — o app dá para instalar e publicar? (`PDR.md` NFR-020/021)

Nada no projeto olhava para a configuração de plataforma do Flutter, e é lá que
estão os TODOs do template que ninguém resolveu. Verificado lendo os arquivos:

- `minSdk = 26` (Android 8.0) contra NFR-020, que promete Android 7.0 (API 24);
- `applicationId = "com.example.ironlog"` — a Play Store recusa qualquer pacote
  em `com.example.*`, então o app, como está, não sobe;
- o build de `release` usa `signingConfigs.getByName("debug")`, o que também
  impede publicar (e o próprio arquivo diz "TODO: Add your own signing config");
- não existe projeto iOS: `app/ios` tem só `Info.plist` e os arquivos gerados.
  Sem `Runner.xcodeproj` e sem `Podfile`, `flutter build ios` não roda em clone
  limpo, e o `CFBundleIdentifier` aponta para `$(PRODUCT_BUNDLE_IDENTIFIER)`,
  variável que só o projeto ausente define. NFR-021 fixa iOS 13.0 e não há onde
  isso esteja escrito.

Nenhum deles se conserta aqui: bundle id e chave de assinatura são decisão de
quem publica, `minSdk` pode estar em 26 por exigência de dependência e não há
Flutter nesta máquina para compilar e descobrir. Então cada um fica no
inventário abaixo, com o motivo — e o teste falha se aparecer divergência nova,
ou se uma das registradas for resolvida e a entrada ficar para trás.

Marcador `spec`: contrato entre o documento e o que o build faz.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

pytestmark = pytest.mark.spec

RAIZ_DO_REPO = Path(__file__).resolve().parents[2]
GRADLE = RAIZ_DO_REPO / "app" / "android" / "app" / "build.gradle.kts"
IOS = RAIZ_DO_REPO / "app" / "ios"

#: NFR-020: "Android minimum — Android 7.0 (API 24)".
MIN_SDK_DA_ESPECIFICACAO = 24

#: Divergência conhecida -> por que ela continua aí. Entrada sem motivo, ou que
#: já não diverge, derruba o teste.
PENDENTE: dict[str, str] = {
    "min_sdk": (
        "o build exige 26 e a especificação promete 24; baixar sem compilar é chute — "
        "alguma dependência pode exigir 26 e não há Flutter nesta máquina"
    ),
    "application_id": (
        "`com.example.ironlog` é o do template e a Play Store recusa `com.example.*`; "
        "o id real depende do domínio de quem publica"
    ),
    "assinatura_de_release": (
        "release assina com a chave de debug; a chave real é de quem publica e não entra no repositório"
    ),
    "projeto_ios": (
        "`app/ios` tem só `Info.plist` e gerados: sem `Runner.xcodeproj` e sem `Podfile` "
        "não há build iOS, e recriar o projeto é `flutter create`, que precisa do SDK"
    ),
}


def _gradle() -> str:
    assert GRADLE.exists(), f"{GRADLE} sumiu"
    return GRADLE.read_text(encoding="utf-8")


def _divergencias() -> dict[str, str]:
    """O que hoje contraria a especificação ou impede publicar."""
    gradle = _gradle()
    achadas: dict[str, str] = {}

    encontrado = re.search(r"minSdk\s*=\s*(\d+)", gradle)
    assert encontrado, "`minSdk` sumiu do build.gradle.kts"
    min_sdk = int(encontrado.group(1))
    if min_sdk > MIN_SDK_DA_ESPECIFICACAO:
        achadas["min_sdk"] = f"minSdk={min_sdk}, a especificação promete {MIN_SDK_DA_ESPECIFICACAO}"

    app_id = re.search(r'applicationId\s*=\s*"([^"]+)"', gradle)
    assert app_id, "`applicationId` sumiu do build.gradle.kts"
    if app_id.group(1).startswith("com.example"):
        achadas["application_id"] = f"applicationId={app_id.group(1)}, recusado pela Play Store"

    release = gradle[gradle.index("release {") :] if "release {" in gradle else ""
    if 'signingConfigs.getByName("debug")' in release[:400]:
        achadas["assinatura_de_release"] = "release assinado com a chave de debug"

    if not list(IOS.glob("*.xcodeproj")) or not (IOS / "Podfile").exists():
        achadas["projeto_ios"] = "sem `Runner.xcodeproj` ou sem `Podfile`: não há build iOS"

    return achadas


def test_nenhuma_divergencia_nova_de_plataforma():
    novas = {chave: texto for chave, texto in _divergencias().items() if chave not in PENDENTE}
    assert not novas, (
        "configuração de plataforma divergiu da especificação:\n  "
        + "\n  ".join(f"{k}: {v}" for k, v in novas.items())
        + "\n\nCorrija o build ou registre em PENDENTE com o motivo."
    )


def test_o_inventario_nao_esta_velho():
    resolvidas = sorted(set(PENDENTE) - set(_divergencias()))
    assert not resolvidas, f"já foram resolvidas e continuam em PENDENTE: {resolvidas}"

    for chave, motivo in PENDENTE.items():
        assert len(motivo) > 40, f"o motivo de `{chave}` não explica nada"


def test_o_app_ainda_declara_um_min_sdk():
    """Sem `minSdk` explícito, o alvo da NFR-020 deixa de ser verificável."""
    assert re.search(r"minSdk\s*=\s*\d+", _gradle()), "o build parou de declarar `minSdk`"

"""IronLog API — Envio de e-mail.

`POST /auth/forgot-password` gerava o token, gravava e chamava um stub cujo
corpo inteiro era `logger.info`. Em produção o "envio" não existia, e a resposta
ao usuário — "If the email exists, a reset link has been sent" — afirmava o
contrário. Quem esquecia a senha não tinha como voltar para a conta, e nenhum
log dizia que a recuperação estava inoperante: a linha registrada tinha nível
`info`, do tipo que passa despercebido entre milhares de outras.

SMTP da biblioteca padrão, não SDK de provedor: SES, SendGrid, Postmark e
Mailgun falam SMTP, então trocar de fornecedor é trocar variável de ambiente, e
não há dependência nova para auditar.

`smtplib` é síncrono e a API é async — o envio roda em thread. Segurar o loop
por segundos esperando um servidor de e-mail travaria todas as requisições em
andamento, não só a de quem pediu a redefinição.
"""

from __future__ import annotations

import asyncio
import smtplib
from email.message import EmailMessage

from app.core.config import settings
from app.core.logger import logger


class EmailNaoConfiguradoError(RuntimeError):
    """Sem servidor SMTP. Quem chama decide se isso é erro ou só um aviso."""


def configurado() -> bool:
    return bool(settings.smtp_host)


def _montar(destinatario: str, assunto: str, texto: str, html: str | None = None) -> EmailMessage:
    mensagem = EmailMessage()
    mensagem["From"] = settings.smtp_from
    mensagem["To"] = destinatario
    mensagem["Subject"] = assunto
    mensagem.set_content(texto)
    if html:
        mensagem.add_alternative(html, subtype="html")
    return mensagem


def _entregar(mensagem: EmailMessage) -> None:
    """Bloqueia. Só deve ser chamada dentro de uma thread."""
    with smtplib.SMTP(
        settings.smtp_host or "",
        settings.smtp_port,
        timeout=settings.smtp_timeout_seconds,
    ) as servidor:
        if settings.smtp_starttls:
            servidor.starttls()
        if settings.smtp_user and settings.smtp_password:
            servidor.login(settings.smtp_user, settings.smtp_password)
        servidor.send_message(mensagem)


async def enviar(destinatario: str, assunto: str, texto: str, html: str | None = None) -> bool:
    """Envia e diz se conseguiu. Não levanta: o chamador é background task.

    Uma exceção aqui sobe pelo `BackgroundTasks` do Starlette depois de a
    resposta já ter saído — ninguém a trata e o usuário nunca fica sabendo. O
    resultado volta como booleano justamente para que o log registre a falha.
    """
    if not configurado():
        logger.warning(
            "E-mail para %s NAO enviado: SMTP não configurado (defina SMTP_HOST). Assunto: %s",
            destinatario,
            assunto,
        )
        return False

    try:
        await asyncio.to_thread(_entregar, _montar(destinatario, assunto, texto, html))
    except (OSError, smtplib.SMTPException) as exc:
        logger.error("Falha ao enviar e-mail para %s: %s", destinatario, exc, exc_info=exc)
        return False

    logger.info("E-mail enviado para %s: %s", destinatario, assunto)
    return True


def link_de_redefinicao(token: str) -> str:
    separador = "&" if "?" in settings.password_reset_url_base else "?"
    return f"{settings.password_reset_url_base}{separador}token={token}"


async def enviar_redefinicao_de_senha(destinatario: str, token: str) -> bool:
    link = link_de_redefinicao(token)
    texto = (
        "Você pediu para redefinir sua senha no IronLog.\n\n"
        f"Abra este link para escolher uma nova senha:\n{link}\n\n"
        "O link vale por tempo limitado e só pode ser usado uma vez.\n"
        "Se não foi você que pediu, ignore esta mensagem — sua senha continua a mesma."
    )
    html = (
        "<p>Você pediu para redefinir sua senha no IronLog.</p>"
        f'<p><a href="{link}">Escolher uma nova senha</a></p>'
        "<p>O link vale por tempo limitado e só pode ser usado uma vez.</p>"
        "<p>Se não foi você que pediu, ignore esta mensagem — sua senha continua a mesma.</p>"
    )
    return await enviar(destinatario, "Redefinição de senha — IronLog", texto, html)

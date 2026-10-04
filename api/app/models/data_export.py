"""IronLog API — Pedido de exportação de dados (`API_PLAN.md` §6.1)."""

from datetime import date, datetime

from sqlmodel import Field, SQLModel

from app.core.datetime_utils import utc_now_naive


class DataExportModel(SQLModel, table=True):
    """Um pedido de exportação, do enfileiramento ao download.

    `API_PLAN.md` §6.1 descreve o fluxo em três passos — pedir, consultar o
    status, baixar — então o pedido precisa de identidade própria e sobreviver
    entre requisições.

    O conteúdo fica na linha, não em arquivo. Exportação de treino é texto de
    algumas centenas de KB no pior caso, e guardar no banco evita um segundo
    lugar onde dado pessoal do usuário mora com ciclo de vida próprio — o que
    importa num projeto com módulo de LGPD. Se o volume mudar, `content` sai
    para o storage e o resto do contrato não muda.
    """

    __tablename__ = "data_exports"

    id: str = Field(primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    format: str = Field(max_length=10)
    from_date: date | None = None
    to_date: date | None = None
    #: `processing` | `completed` | `failed`
    status: str = Field(default="processing", max_length=20, index=True)
    content: str | None = None
    row_count: int = Field(default=0)
    error_message: str | None = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=utc_now_naive)
    completed_at: datetime | None = None
    #: Depois disto o conteúdo não é mais servido. Exportação é uma cópia do
    #: histórico inteiro do usuário; não deve ficar disponível para sempre.
    expires_at: datetime | None = None

from pydantic import BaseModel
from typing import Optional


# ── Chat ──────────────────────────────────────────────
class ChatMessage(BaseModel):
    role: str        # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []
    usuario_id: Optional[str] = None  # para contexto personalizado


class ChatResponse(BaseModel):
    reply: str
    sources: list[str] = []  # qué tablas se consultaron


# ── Facial ────────────────────────────────────────────
class FacialRegisterResponse(BaseModel):
    success: bool
    message: str
    empleado_id: Optional[str] = None


class FacialVerifyResponse(BaseModel):
    success: bool
    message: str
    empleado_id: Optional[str] = None
    nombre: Optional[str] = None
    apellido: Optional[str] = None
    asistencia_id: Optional[str] = None
    estado: Optional[str] = None   # "puntual" | "tardanza"

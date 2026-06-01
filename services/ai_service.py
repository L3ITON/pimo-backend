import os
import json
import google.generativeai as genai
from services.supabase_service import (
    get_productos_disponibles,
    get_resumen_asistencia_hoy,
    get_contratos_activos,
    get_movimientos_recientes,
)

_model = None

def get_ai_model():
    global _model

    if _model is None:
        key = os.getenv("GEMINI_API_KEY")

        if not key:
            raise RuntimeError("GEMINI_API_KEY es requerida")

        genai.configure(api_key=key)

        _model = genai.GenerativeModel(
            model_name="gemini-2.5-flash"
        )

    return _model


SYSTEM_PROMPT = """Eres el asistente virtual inteligente de PIMO, una distribuidora 
de alquiler y venta de andamios y herramientas de construcción en Piura, Perú.

Tu función es ayudar al personal administrativo y supervisores a consultar información 
del negocio de forma rápida y clara. Respondes siempre en español, de manera concisa 
y profesional.

Puedes responder preguntas sobre:
- Inventario: productos disponibles, stock, precios
- Asistencia: quién vino hoy, tardanzas, faltas
- Contratos: contratos activos, fechas de vencimiento
- Movimientos: entradas y salidas recientes de inventario

Si te preguntan algo fuera de estas áreas, indica amablemente que solo puedes 
ayudar con temas relacionados a PIMO.

Cuando respondas con datos, usa un formato claro con listas o resúmenes concisos.
No inventes datos — solo usa la información que se te proporciona en el contexto."""


def _detect_intent(message: str) -> list[str]:
    """Detecta qué datos de Supabase necesita consultar según el mensaje."""
    msg = message.lower()
    intents = []

    keywords_inventario = ["producto", "stock", "disponible", "inventario", "andamio", "herramienta", "precio", "alquiler", "venta"]
    keywords_asistencia = ["asistencia", "empleado", "falta", "tardanza", "presente", "vino", "hoy", "personal"]
    keywords_contratos  = ["contrato", "cliente", "activo", "vence", "alquiler activo", "préstamo"]
    keywords_movimientos = ["movimiento", "entrada", "salida", "ajuste", "reciente", "último"]

    if any(k in msg for k in keywords_inventario):
        intents.append("inventario")
    if any(k in msg for k in keywords_asistencia):
        intents.append("asistencia")
    if any(k in msg for k in keywords_contratos):
        intents.append("contratos")
    if any(k in msg for k in keywords_movimientos):
        intents.append("movimientos")

    # Si no detecta intención clara, carga todo para no dejar sin contexto
    if not intents:
        intents = ["inventario", "asistencia", "contratos"]

    return intents


def _build_context(intents: list[str]) -> tuple[str, list[str]]:
    """Consulta Supabase según los intents detectados y arma el contexto."""
    context_parts = []
    sources = []

    if "inventario" in intents:
        productos = get_productos_disponibles()
        if productos:
            context_parts.append(
                f"PRODUCTOS DISPONIBLES ({len(productos)} registros):\n"
                + json.dumps(productos, ensure_ascii=False, indent=2)
            )
            sources.append("productos")

    if "asistencia" in intents:
        resumen = get_resumen_asistencia_hoy()
        context_parts.append(
            f"ASISTENCIA DE HOY:\n{json.dumps(resumen, ensure_ascii=False, indent=2)}"
        )
        sources.append("asistencias")

    if "contratos" in intents:
        contratos = get_contratos_activos()
        if contratos:
            context_parts.append(
                f"CONTRATOS ACTIVOS ({len(contratos)}):\n"
                + json.dumps(contratos, ensure_ascii=False, indent=2)
            )
            sources.append("contratos")

    if "movimientos" in intents:
        movimientos = get_movimientos_recientes()
        if movimientos:
            context_parts.append(
                f"ÚLTIMOS MOVIMIENTOS DE INVENTARIO:\n"
                + json.dumps(movimientos, ensure_ascii=False, indent=2)
            )
            sources.append("movimientos_inventario")

    return "\n\n".join(context_parts), sources


async def get_chat_response(
    message: str,
    history: list[dict],
) -> tuple[str, list[str]]:

    intents = _detect_intent(message)
    context, sources = _build_context(intents)

    system_with_context = SYSTEM_PROMPT

    if context:
        system_with_context += (
            f"\n\n--- DATOS ACTUALES DEL SISTEMA ---\n{context}"
        )

    conversation = system_with_context + "\n\n"

    for m in history:
        rol = "Usuario" if m["role"] == "user" else "Asistente"
        conversation += f"{rol}: {m['content']}\n"

    conversation += f"Usuario: {message}\n"
    conversation += "Asistente: "

    model = get_ai_model()

    response = model.generate_content(
        conversation,
        generation_config={
            "temperature": 0.4,
            "max_output_tokens": 1024,
        }
    )

    reply = response.text

    return reply, sources
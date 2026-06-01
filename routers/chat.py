from fastapi import APIRouter, HTTPException
from models.schemas import ChatRequest, ChatResponse
from services.ai_service import get_chat_response

router = APIRouter(prefix="/chat", tags=["Chatbot"])


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Endpoint principal del asistente virtual PIMO.
    Recibe el mensaje del usuario y el historial de conversación,
    consulta Supabase según el contexto y responde con IA.
    """
    try:
        reply, sources = await get_chat_response(
            message=request.message,
            history=[m.model_dump() for m in request.history],
        )
        return ChatResponse(reply=reply, sources=sources)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

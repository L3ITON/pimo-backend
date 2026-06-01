from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from models.schemas import FacialRegisterResponse, FacialVerifyResponse
from services.facial_service import register_face, verify_face_and_register_attendance

router = APIRouter(prefix="/facial", tags=["Reconocimiento Facial"])


@router.post("/register", response_model=FacialRegisterResponse)
async def facial_register(
    empleado_id: str = Form(..., description="UUID del empleado a registrar"),
    foto: UploadFile = File(..., description="Foto del rostro del empleado"),
):
    """
    Registra el encoding facial de un empleado.
    Solo debe llamarse una vez por empleado (o para actualizar su foto).
    Flutter envía: empleado_id (form field) + foto (multipart file).
    """
    if not foto.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="El archivo debe ser una imagen.")

    image_bytes = await foto.read()
    result = await register_face(empleado_id=empleado_id, image_bytes=image_bytes)

    return FacialRegisterResponse(**result)


@router.post("/verify", response_model=FacialVerifyResponse)
async def facial_verify(
    foto: UploadFile = File(..., description="Foto capturada para verificar identidad"),
):
    """
    Verifica la identidad por reconocimiento facial y registra la asistencia.
    - Primera llamada del día → registra ENTRADA
    - Segunda llamada del día (sin salida) → registra SALIDA
    Flutter solo envía la foto capturada.
    """
    if not foto.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="El archivo debe ser una imagen.")

    image_bytes = await foto.read()
    result = await verify_face_and_register_attendance(image_bytes=image_bytes)

    return FacialVerifyResponse(**result)

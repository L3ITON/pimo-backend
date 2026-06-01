import io
import json
import numpy as np
from datetime import datetime, date, time as dt_time
from PIL import Image
import face_recognition
from services.supabase_service import get_supabase


def _image_bytes_to_array(image_bytes: bytes) -> np.ndarray:
    """Convierte bytes de imagen a array RGB para face_recognition."""
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    return np.array(img)


def _calcular_estado_asistencia(hora_entrada_esperada: str | None) -> str:
    """Retorna 'puntual' o 'tardanza' comparando con la hora esperada."""
    if not hora_entrada_esperada:
        return "puntual"
    ahora = datetime.now().time()
    # hora_entrada_esperada viene como "HH:MM:SS" desde Supabase
    partes = hora_entrada_esperada.split(":")
    esperada = dt_time(int(partes[0]), int(partes[1]))
    # Tolerancia de 10 minutos
    from datetime import timedelta
    ref = datetime.combine(date.today(), esperada)
    real = datetime.combine(date.today(), ahora)
    return "tardanza" if real > ref + timedelta(minutes=10) else "puntual"


# ── Registro ──────────────────────────────────────────

async def register_face(empleado_id: str, image_bytes: bytes) -> dict:
    """
    Registra el encoding facial de un empleado.
    Guarda el encoding en la tabla empleados_facial de Supabase.
    """
    img_array = _image_bytes_to_array(image_bytes)
    encodings = face_recognition.face_encodings(img_array)

    if not encodings:
        return {"success": False, "message": "No se detectó ningún rostro en la imagen."}
    if len(encodings) > 1:
        return {"success": False, "message": "Se detectaron múltiples rostros. Envía una foto con un solo rostro."}

    encoding = encodings[0].tolist()  # numpy array → lista serializable

    # Subir foto a Supabase Storage
    sb = get_supabase()
    foto_path = f"empleados/{empleado_id}/foto_facial.jpg"
    sb.storage.from_("fotos-empleados").upload(
        path=foto_path,
        file=image_bytes,
        file_options={"content-type": "image/jpeg", "upsert": "true"},
    )
    foto_url = sb.storage.from_("fotos-empleados").get_public_url(foto_path)

    # Guardar o actualizar encoding en la tabla empleados_facial
    existing = sb.table("empleados_facial").select("id").eq("empleado_id", empleado_id).execute()

    payload = {
        "empleado_id": empleado_id,
        "encoding": encoding,
        "foto_url": foto_url,
        "updated_at": datetime.now().isoformat(),
    }

    if existing.data:
        sb.table("empleados_facial").update(payload).eq("empleado_id", empleado_id).execute()
    else:
        sb.table("empleados_facial").insert(payload).execute()

    return {
        "success": True,
        "message": "Rostro registrado correctamente.",
        "empleado_id": empleado_id,
    }


# ── Verificación y registro de asistencia ─────────────

async def verify_face_and_register_attendance(image_bytes: bytes) -> dict:
    """
    1. Detecta el rostro en la imagen.
    2. Compara contra todos los encodings registrados.
    3. Si hay coincidencia, registra la asistencia en Supabase.
    """
    img_array = _image_bytes_to_array(image_bytes)
    encodings_captura = face_recognition.face_encodings(img_array)

    if not encodings_captura:
        return {"success": False, "message": "No se detectó ningún rostro en la imagen."}

    encoding_captura = encodings_captura[0]

    # Cargar todos los encodings registrados
    sb = get_supabase()
    registros = sb.table("empleados_facial").select(
        "empleado_id, encoding"
    ).execute()

    if not registros.data:
        return {"success": False, "message": "No hay rostros registrados en el sistema."}

    # Comparar contra cada encoding guardado
    empleado_match = None
    menor_distancia = 1.0

    for registro in registros.data:
        encoding_guardado = np.array(registro["encoding"])
        distancia = face_recognition.face_distance([encoding_guardado], encoding_captura)[0]
        if distancia < 0.5 and distancia < menor_distancia:  # umbral 0.5
            menor_distancia = distancia
            empleado_match = registro["empleado_id"]

    if not empleado_match:
        return {"success": False, "message": "Rostro no reconocido. No está registrado en el sistema."}

    # Obtener datos del empleado
    emp_res = sb.table("empleados").select(
        "id, hora_entrada_esperada, usuarios(nombre, apellido)"
    ).eq("id", empleado_match).single().execute()

    if not emp_res.data:
        return {"success": False, "message": "Empleado encontrado en facial pero no en la base de datos."}

    emp = emp_res.data
    nombre = emp["usuarios"]["nombre"]
    apellido = emp["usuarios"]["apellido"]
    hora_esperada = emp.get("hora_entrada_esperada")

    # Verificar si ya registró entrada hoy
    hoy = date.today().isoformat()
    ya_registro = sb.table("asistencias").select("id, hora_salida").eq(
        "empleado_id", empleado_match
    ).eq("fecha", hoy).execute()

    ahora = datetime.now().isoformat()

    if ya_registro.data:
        registro_hoy = ya_registro.data[0]
        if not registro_hoy.get("hora_salida"):
            # Registrar salida
            sb.table("asistencias").update({
                "hora_salida": ahora
            }).eq("id", registro_hoy["id"]).execute()
            return {
                "success": True,
                "message": f"Salida registrada para {nombre} {apellido}.",
                "empleado_id": empleado_match,
                "nombre": nombre,
                "apellido": apellido,
                "asistencia_id": registro_hoy["id"],
                "estado": "salida_registrada",
            }
        else:
            return {
                "success": True,
                "message": f"{nombre} {apellido} ya completó su asistencia hoy.",
                "empleado_id": empleado_match,
                "nombre": nombre,
                "apellido": apellido,
                "estado": "ya_registrado",
            }

    # Registrar entrada nueva
    estado = _calcular_estado_asistencia(hora_esperada)
    nueva = sb.table("asistencias").insert({
        "empleado_id": empleado_match,
        "fecha": hoy,
        "hora_entrada": ahora,
        "tipo_registro": "facial",
        "estado": estado,
        "observacion": f"Registro automático por reconocimiento facial (distancia: {menor_distancia:.3f})",
    }).execute()

    asistencia_id = nueva.data[0]["id"] if nueva.data else None

    return {
        "success": True,
        "message": f"{'✅ Puntual' if estado == 'puntual' else '⚠️ Tardanza'} — Entrada registrada para {nombre} {apellido}.",
        "empleado_id": empleado_match,
        "nombre": nombre,
        "apellido": apellido,
        "asistencia_id": asistencia_id,
        "estado": estado,
    }

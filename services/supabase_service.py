import os
from supabase import create_client, Client
from dotenv import load_dotenv

load_dotenv()

_client: Client | None = None


def get_supabase() -> Client:
    global _client

    if _client is None:
        url = os.getenv("SUPABASE_URL")
        key = os.getenv("SUPABASE_SERVICE_KEY")

        if not url or not key:
            raise RuntimeError(
                "SUPABASE_URL y SUPABASE_SERVICE_KEY son requeridos"
            )

        _client = create_client(url, key)

    return _client


# ── Helpers de consulta ───────────────────────────────

def get_productos_disponibles() -> list[dict]:
    sb = get_supabase()
    res = sb.table("productos").select(
        "nombre, stock_disponible, tipo, precio_alquiler_dia, precio_venta, estado"
    ).eq("estado", "disponible").execute()
    return res.data or []


def get_resumen_asistencia_hoy() -> dict:
    from datetime import date
    hoy = date.today().isoformat()
    sb = get_supabase()

    total = sb.table("empleados").select("id", count="exact").execute()
    presentes = sb.table("asistencias").select(
        "id", count="exact"
    ).eq("fecha", hoy).neq("estado", "falta").execute()
    tardanzas = sb.table("asistencias").select(
        "id", count="exact"
    ).eq("fecha", hoy).eq("estado", "tardanza").execute()

    return {
        "fecha": hoy,
        "total_empleados": total.count or 0,
        "presentes": presentes.count or 0,
        "tardanzas": tardanzas.count or 0,
        "faltas": (total.count or 0) - (presentes.count or 0),
    }


def get_contratos_activos() -> list[dict]:
    sb = get_supabase()
    res = sb.table("contratos").select(
        "id, fecha_inicio, fecha_fin_estimada, monto_total, estado, clientes(nombre, apellido)"
    ).eq("estado", "activo").execute()
    return res.data or []


def get_movimientos_recientes(limite: int = 10) -> list[dict]:
    sb = get_supabase()
    res = sb.table("movimientos_inventario").select(
        "tipo_movimiento, cantidad, motivo, fecha, productos(nombre)"
    ).order("fecha", desc=True).limit(limite).execute()
    return res.data or []

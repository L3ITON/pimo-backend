# PIMO Backend

Backend en FastAPI (Python) para el asistente virtual inteligente y reconocimiento facial de la app PIMO.

## Requisitos previos

- Python 3.11+
- `cmake` instalado (necesario para `dlib` que usa `face-recognition`)
  - Windows: `winget install Kitware.CMake`
  - Ubuntu: `sudo apt install cmake`

## Instalación local

```bash
# 1. Clonar o crear la carpeta del proyecto
cd pimo_backend

# 2. Crear entorno virtual
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Configurar variables de entorno
cp .env.example .env
# Editar .env con tus credenciales reales

# 5. Correr el servidor
uvicorn main:app --reload --port 8000
```

## Variables de entorno (.env)

| Variable | Descripción |
|---|---|
| `SUPABASE_URL` | URL de tu proyecto Supabase |
| `SUPABASE_SERVICE_KEY` | Clave `service_role` (no la anon key) |
| `ANTHROPIC_API_KEY` | API key de Anthropic (Claude) |

## Endpoints

### Chatbot
`POST /chat`
```json
{
  "message": "¿Cuántos andamios hay disponibles?",
  "history": []
}
```

### Registro facial
`POST /facial/register` — multipart/form-data
- `empleado_id` (text): UUID del empleado
- `foto` (file): imagen JPG/PNG del rostro

### Verificación facial
`POST /facial/verify` — multipart/form-data
- `foto` (file): foto capturada para identificar y registrar asistencia

## Tabla nueva requerida en Supabase

```sql
create table empleados_facial (
  id uuid primary key default gen_random_uuid(),
  empleado_id uuid references empleados(id) on delete cascade,
  encoding jsonb not null,
  foto_url text,
  updated_at timestamp default now()
);
```

También necesitas crear un bucket en Supabase Storage llamado `fotos-empleados` (público).

## Deploy en Render (gratis)

1. Subir este proyecto a GitHub
2. Crear nuevo Web Service en render.com
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Agregar las variables de entorno en el panel de Render

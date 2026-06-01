from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from routers import chat

load_dotenv()

app = FastAPI(
    title="PIMO Backend API",
    description="Backend de IA para la app móvil PIMO — chatbot y reconocimiento facial",
    version="1.0.0",
)

# CORS — permite que Flutter (cualquier origen) consuma la API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat.router)



@app.get("/")
def root():
    return {"message": "PIMO Backend activo 🟢", "version": "1.0.0"}


@app.get("/health")
def health():
    return {"status": "ok"}

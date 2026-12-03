import os
import time
import uuid
import json
import logging
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("api-tiempo")

APP_VERSION = os.getenv("APP_VERSION", "dev-local")
API_MODE = os.getenv("API_MODE", "demo")

CIUDADES_COORDS = {
    "madrid": {"nombre": "Madrid", "lat": 40.4168, "lon": -3.7038},
    "barcelona": {"nombre": "Barcelona", "lat": 41.3851, "lon": 2.1734},
    "granada": {"nombre": "Granada", "lat": 37.1773, "lon": -3.5986},
    "sevilla": {"nombre": "Sevilla", "lat": 37.3891, "lon": -5.9845},
    "valencia": {"nombre": "Valencia", "lat": 39.4699, "lon": -0.3763},
    "bilbao": {"nombre": "Bilbao", "lat": 43.2630, "lon": -2.9350},
    "malaga": {"nombre": "Málaga", "lat": 36.7213, "lon": -4.4214},
    "zaragoza": {"nombre": "Zaragoza", "lat": 41.6488, "lon": -0.8891},
    "vigo": {"nombre": "Vigo", "lat": 42.2406, "lon": -8.7207},
    "palma": {"nombre": "Palma", "lat": 39.5696, "lon": 2.6502},
}


class ErrorProveedor(Exception):
    def __init__(self, mensaje: str, codigo: int = 504):
        self.mensaje = mensaje
        self.codigo = codigo


class ConsultaTiempo(BaseModel):
    ciudad: str = Field(..., min_length=2, max_length=50)
    temperatura: float = Field(..., ge=-50, le=60)


class ProveedorIA:
    modelo = "gpt-clima-mini"

    async def generar_consejo(self, info_ciudad: dict, temperatura: float) -> dict:
        if API_MODE == "real" and not os.getenv("OPENROUTER_API_KEY"):
            raise RuntimeError("Falta OPENROUTER_API_KEY en modo real")

        if temperatura < 10:
            ropa = "Abrigo grueso y bufanda"
            alerta = "frio"
        elif temperatura <= 22:
            ropa = "Chaqueta ligera o sudadera"
            alerta = "templado"
        else:
            ropa = "Ropa fresca y gafas de sol"
            alerta = "calor"

        if info_ciudad["lat"] > 42.0 and temperatura < 18:
            ropa += " (lleva paraguas por si llueve en el norte)"

        return {
            "ciudad": info_ciudad["nombre"],
            "coordenadas": {"lat": info_ciudad["lat"], "lon": info_ciudad["lon"]},
            "recomendacion": ropa,
            "nivel_termico": alerta,
        }


def crear_app(proveedor=None) -> FastAPI:
    app = FastAPI(title="API Tiempo IA", version=APP_VERSION)
    ia = proveedor or ProveedorIA()

    @app.middleware("http")
    async def log_observabilidad(request: Request, call_next):
        inicio = time.perf_counter()
        request_id = request.headers.get("x-request-id") or str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        duracion_ms = round((time.perf_counter() - inicio) * 1000, 2)
        response.headers["x-request-id"] = request_id
        logger.info(
            json.dumps({
                "request_id": request_id,
                "version": APP_VERSION,
                "ruta": request.url.path,
                "metodo": request.method,
                "status": response.status_code,
                "duracion_ms": duracion_ms,
            })
        )
        return response

    @app.get("/health")
    def health():
        return {
            "estado": "ok",
            "version": APP_VERSION,
            "modo": API_MODE,
            "ciudades_disponibles": len(CIUDADES_COORDS),
        }

    @app.get("/ciudades")
    def listar_ciudades():
        return {"ciudades": list(CIUDADES_COORDS.values())}

    @app.post("/consejo-tiempo")
    async def consejo_tiempo(datos: ConsultaTiempo, request: Request):
        request_id = request.state.request_id
        clave_ciudad = datos.ciudad.strip().lower()
        info_ciudad = CIUDADES_COORDS.get(clave_ciudad)

        if not info_ciudad:
            raise HTTPException(
                status_code=404,
                detail={"error": "ciudad_no_soportada", "request_id": request_id},
            )

        try:
            resultado = await ia.generar_consejo(info_ciudad, datos.temperatura)
            return {
                "version": APP_VERSION,
                "request_id": request_id,
                "modelo": ia.modelo,
                "resultado": resultado,
            }
        except ErrorProveedor as e:
            raise HTTPException(
                status_code=e.codigo,
                detail={"error": e.mensaje, "request_id": request_id},
            )

    return app


app = crear_app()

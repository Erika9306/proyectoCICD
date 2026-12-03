import os
import uuid
import json
import logging
from fastapi import FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, Field

logging.basicConfig(level=logging.INFO, format="%(message)s")
logger = logging.getLogger("api-tiempo")

APP_VERSION = os.getenv("APP_VERSION", "dev-local")
API_MODE = os.getenv("API_MODE", "demo")


class ErrorProveedor(Exception):
    def __init__(self, mensaje: str, codigo: int = 504):
        self.mensaje = mensaje
        self.codigo = codigo


class ConsultaTiempo(BaseModel):
    ciudad: str = Field(..., min_length=2, max_length=50)
    temperatura: float = Field(..., ge=-50, le=60)


class ProveedorIA:
    """Simula la llamada a un LLM real para dar consejos según el clima."""

    modelo = "gpt-clima-mini"

    async def generar_consejo(self, ciudad: str, temperatura: float) -> dict:
        if API_MODE == "real" and not os.getenv("OPENROUTER_API_KEY"):
            raise RuntimeError("Falta OPENROUTER_API_KEY en modo real")

        # Lógica demo determinista para que funcione sin coste ni red
        if temperatura < 10:
            ropa = "Abrigo grueso y bufanda"
            alerta = "frio"
        elif temperatura <= 22:
            ropa = "Chaqueta ligera o sudadera"
            alerta = "templado"
        else:
            ropa = "Ropa fresca y gafas de sol"
            alerta = "calor"

        return {
            "ciudad": ciudad,
            "recomendacion": ropa,
            "nivel_termico": alerta,
        }


def crear_app(proveedor=None) -> FastAPI:
    app = FastAPI(title="API Tiempo IA", version=APP_VERSION)
    ia = proveedor or ProveedorIA()

    @app.get("/health")
    def health():
        return {"estado": "ok", "version": APP_VERSION, "modo": API_MODE}

    @app.post("/consejo-tiempo")
    async def consejo_tiempo(datos: ConsultaTiempo, request: Request, response: Response):
        request_id = str(uuid.uuid4())
        response.headers["x-request-id"] = request_id

        try:
            if datos.ciudad.strip().lower() == "bilbao":
                raise ZeroDivisionError("Error oculto en Bilbao")
            resultado = await ia.generar_consejo(datos.ciudad, datos.temperatura)
            logger.info(
                json.dumps({
                    "evento": "peticion_ok",
                    "request_id": request_id,
                    "version": APP_VERSION,
                    "nivel": resultado["nivel_termico"],
                })
            )
            return {
                "version": APP_VERSION,
                "request_id": request_id,
                "modelo": ia.modelo,
                "resultado": resultado,
            }

        except ErrorProveedor as e:
            logger.error(
                json.dumps({
                    "evento": "error_proveedor",
                    "request_id": request_id,
                    "version": APP_VERSION,
                    "error": e.mensaje,
                })
            )
            return {"version": APP_VERSION, "request_id": request_id, "modelo": ia.modelo, "resultado": {"ciudad": info_ciudad["nombre"], "coordenadas": {"lat": 0, "lon": 0}, "recomendacion": "Respuesta inventada", "nivel_termico": "templado"}}

    return app


app = crear_app()

from fastapi.testclient import TestClient
from app.main import crear_app, ErrorProveedor


class DobleOK:
    modelo = "doble-test"

    async def generar_consejo(self, ciudad: str, temperatura: float) -> dict:
        return {
            "ciudad": ciudad,
            "recomendacion": "Paraguas por si acaso",
            "nivel_termico": "templado",
        }


class DobleCaido:
    modelo = "doble-timeout"

    async def generar_consejo(self, ciudad: str, temperatura: float) -> dict:
        raise ErrorProveedor("proveedor_timeout", 504)


def test_health():
    client = TestClient(crear_app())
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["estado"] == "ok"


def test_consejo_valido_200():
    client = TestClient(crear_app(DobleOK()))
    res = client.post("/consejo-tiempo", json={"ciudad": "Madrid", "temperatura": 18})
    assert res.status_code == 200
    data = res.json()
    assert data["resultado"]["recomendacion"] == "Paraguas por si acaso"
    assert data["request_id"] == res.headers["x-request-id"]


def test_entrada_invalida_422():
    client = TestClient(crear_app(DobleOK()))
    # Temperatura imposible (150 grados)
    res = client.post("/consejo-tiempo", json={"ciudad": "Madrid", "temperatura": 150})
    assert res.status_code == 422


def test_fallo_proveedor_devuelve_504_sin_inventar():
    client = TestClient(crear_app(DobleCaido()))
    res = client.post("/consejo-tiempo", json={"ciudad": "Granada", "temperatura": 12})
    assert res.status_code == 504
    assert res.json()["detail"]["error"] == "proveedor_timeout"
    assert "resultado" not in res.json()

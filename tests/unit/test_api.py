"""Pruebas unitarias de la API montada con dobles de prueba (TestClient de FastAPI)."""

from datetime import datetime

from fastapi.testclient import TestClient

from citas_api.api.app import Dependencias, crear_app
from tests.unit.dobles import NotificadorEspia, RelojFijo, RepositorioEnMemoria

AHORA = datetime(2026, 11, 23, 9, 0)


def test_api_traduccion_errores_404_y_422():
    deps = Dependencias(RepositorioEnMemoria(), NotificadorEspia(), RelojFijo(AHORA))
    app = crear_app(deps)
    cliente = TestClient(app)

    # 1. 404 CitaNoEncontrada al intentar cancelar ID inexistente
    r_cancelar = cliente.delete("/citas/999")
    assert r_cancelar.status_code == 404
    assert r_cancelar.json() == {"detail": "La cita no existe"}

    # 2. 422 DatosNoValidos al reservar especialidad desconocida
    r_reservar = cliente.post(
        "/citas",
        json={
            "paciente": "Test",
            "telefono": "600111222",
            "especialidad": "invalida",
            "inicio": "2026-11-30T10:00:00",
        },
    )
    assert r_reservar.status_code == 422
    assert r_reservar.json() == {"detail": "Especialidad desconocida"}

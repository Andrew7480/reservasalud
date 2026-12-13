"""Pruebas unitarias de los casos de uso: sin base de datos, sin red, sin reloj real."""

from dataclasses import replace
from datetime import datetime

import pytest

from citas_api.aplicacion.citas import CancelarCita, ReservarCita
from citas_api.dominio.errores import (
    CitaNoEncontrada,
    OperacionNoPermitida,
    SinDisponibilidad,
)
from tests.unit.dobles import NotificadorEspia, RelojFijo, RepositorioEnMemoria

AHORA = datetime(2026, 11, 23, 9, 0)  # lunes
LUNES_10 = "2026-11-30T10:00:00"


@pytest.fixture
def repo():
    return RepositorioEnMemoria()


@pytest.fixture
def espia():
    return NotificadorEspia()


@pytest.fixture
def reservar(repo, espia):
    return ReservarCita(repo, espia, RelojFijo(AHORA))


def test_reserva_asigna_primer_profesional_libre_y_notifica(reservar, espia):
    cita = reservar("Paciente Uno", "600 111 222", "dermatologia", LUNES_10)
    assert (cita.id, cita.profesional.nombre) == (1, "Dr. Pablo Santos")
    assert cita.fin == datetime(2026, 11, 30, 10, 30)
    assert espia.enviados == [
        (
            "600111222",
            "Cita confirmada",
            "ReservaSalud: cita de dermatologia el 30/11/2026 a las 10:00"
            " con Dr. Pablo Santos. Ref. 1",
        )
    ]


def test_segunda_reserva_a_la_misma_hora_va_al_siguiente(reservar):
    reservar("A", "600111222", "dermatologia", LUNES_10)
    assert reservar("B", "600111333", "dermatologia", LUNES_10).profesional.id == 5


def test_sin_profesionales_libres_lanza_sin_disponibilidad_y_sin_sms(reservar, espia):
    reservar("A", "600111222", "dermatologia", LUNES_10)
    reservar("B", "600111333", "dermatologia", LUNES_10)
    espia.enviados.clear()
    with pytest.raises(SinDisponibilidad, match="No hay profesionales libres"):
        reservar("C", "600111444", "dermatologia", LUNES_10)
    assert len(espia.enviados) == 0


def test_cancelar_cita_inexistente_lanza_cita_no_encontrada(repo, espia):
    cancelar = CancelarCita(repo, espia, RelojFijo(AHORA))
    with pytest.raises(CitaNoEncontrada, match="La cita no existe"):
        cancelar(999)


def test_cancelar_cita_pasada_lanza_operacion_no_permitida(repo, espia, reservar):
    cita = reservar("Paciente", "600111222", "dermatologia", LUNES_10)
    reloj_futuro = RelojFijo(datetime(2026, 12, 1, 12, 0))
    cancelar = CancelarCita(repo, espia, reloj_futuro)
    with pytest.raises(OperacionNoPermitida, match="La cita ya ha pasado"):
        cancelar(cita.id)


def test_regla_24_horas_cancelacion_valores_limite(repo, espia, reservar):
    cita = reservar("Paciente", "600111222", "dermatologia", LUNES_10)

    # 1. 24 h y 1 min de antelación (2026-11-29 09:59) -> Permitido
    cancelar_24h1m = CancelarCita(repo, espia, RelojFijo(datetime(2026, 11, 29, 9, 59)))
    cancelar_24h1m(cita.id)
    assert repo.obtener(cita.id).estado == "cancelada"

    # Restablecer cita a activa
    repo.actualizar(cita.cancelada())
    repo.actualizar(replace(cita, estado="activa"))

    # 2. Exactamente 24 h de antelación (2026-11-29 10:00) -> Permitido
    cancelar_24h = CancelarCita(repo, espia, RelojFijo(datetime(2026, 11, 29, 10, 0)))
    cancelar_24h(cita.id)
    assert repo.obtener(cita.id).estado == "cancelada"

    # Restablecer cita a activa
    repo.actualizar(replace(cita, estado="activa"))

    # 3. 23 h y 59 min de antelación (2026-11-29 10:01) -> Rechazado
    cancelar_23h59m = CancelarCita(repo, espia, RelojFijo(datetime(2026, 11, 29, 10, 1)))
    with pytest.raises(OperacionNoPermitida, match="Solo se puede cancelar con 24 horas"):
        cancelar_23h59m(cita.id)

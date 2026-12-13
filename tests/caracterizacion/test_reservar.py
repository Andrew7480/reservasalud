"""Pruebas de caracterización de POST /citas (reservar)."""

from datetime import datetime, timedelta

import pytest

from tests.caracterizacion.conftest import dia_laborable, solicitud


def test_cardiologia_dura_45_minutos(cliente):
    inicio = dia_laborable(hora=9)
    r = cliente.post(
        "/citas", json=solicitud(especialidad="cardiologia", inicio=inicio.isoformat())
    )
    assert r.status_code == 201
    assert r.json()["fin"] == inicio.replace(minute=45).isoformat()
    assert r.json()["profesional"] == "Dra. Lucía Ferrer"


def test_si_la_hora_esta_ocupada_se_asigna_el_siguiente_profesional(cliente):
    inicio = dia_laborable(hora=10).isoformat()

    r1 = cliente.post("/citas", json=solicitud(paciente="Paciente 1", inicio=inicio))
    r2 = cliente.post("/citas", json=solicitud(paciente="Paciente 2", inicio=inicio))

    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["profesional"] == "Dr. Pablo Santos"
    assert r2.json()["profesional"] == "Dra. Elena Vidal"


def test_si_todos_estan_ocupados_devuelve_409_sin_sms(cliente, buzon_sms):
    inicio = dia_laborable(hora=11).isoformat()

    cliente.post("/citas", json=solicitud(paciente="Paciente 1", inicio=inicio))
    cliente.post("/citas", json=solicitud(paciente="Paciente 2", inicio=inicio))
    r3 = cliente.post("/citas", json=solicitud(paciente="Paciente 3", inicio=inicio))

    assert r3.status_code == 409
    assert r3.json() == {"detail": "No hay profesionales libres"}
    assert len(buzon_sms.mensajes()) == 2


def test_telefono_con_espacios_se_normaliza_en_sms(cliente, buzon_sms):
    inicio = dia_laborable(hora=12).isoformat()

    r = cliente.post(
        "/citas",
        json=solicitud(telefono="+34 600 111 222", inicio=inicio),
    )

    assert r.status_code == 201
    sms = buzon_sms.mensajes()
    assert len(sms) == 1
    assert sms[0]["para"] == "34600111222@sms.reservasalud.test"


def test_texto_exacto_del_sms_de_confirmacion(cliente, buzon_sms):
    inicio = dia_laborable(hora=13, minuto=30)

    r = cliente.post(
        "/citas",
        json=solicitud(especialidad="cardiologia", inicio=inicio.isoformat()),
    )

    assert r.status_code == 201
    sms = buzon_sms.mensajes()
    assert len(sms) == 1
    assert sms[0]["asunto"] == "Cita confirmada"
    assert sms[0]["texto"] == (
        f"ReservaSalud: cita de cardiologia el {inicio:%d/%m/%Y} a las {inicio:%H:%M}"
        " con Dra. Lucía Ferrer. Ref. 1"
    )


@pytest.mark.parametrize(
    ("cambios", "detalle"),
    [
        ({"especialidad": "traumatologia"}, "Especialidad desconocida"),
        ({"paciente": ""}, "Faltan datos del paciente"),
        ({"telefono": "123"}, "Teléfono no válido"),
        ({"telefono": "600-111-222"}, "Teléfono no válido"),
        ({"inicio": "fecha-ilegible"}, "Fecha no válida"),
        (
            {
                "inicio": (datetime.now() - timedelta(days=1))
                .replace(second=0, microsecond=0)
                .isoformat()
            },
            "No se puede reservar en el pasado",
        ),
    ],
)
def test_datos_no_validos_devuelven_422_sin_sms(cliente, buzon_sms, cambios, detalle):
    r = cliente.post("/citas", json=solicitud(**cambios))

    assert r.status_code == 422
    assert r.json() == {"detail": detalle}
    assert buzon_sms.mensajes() == []


def test_cita_solapada_a_las_10_15_se_asigna_al_mismo_profesional_que_a_las_10_00(cliente):
    # Bug conocido (caracterización del comportamiento actual):
    # ServicioCitas.reservar comprueba `inicio = :i` (coincidencia exacta de hora de inicio)
    # en lugar de solapamiento de intervalos [inicio, fin).
    # Como la cita de cardiología de las 10:00 dura 45 min (hasta las 10:45), a las 10:15
    # la Dra. Lucía Ferrer sigue ocupada, pero el sistema le asigna igualmente la nueva cita.
    inicio_10_00 = dia_laborable(hora=10, minuto=0).isoformat()
    inicio_10_15 = dia_laborable(hora=10, minuto=15).isoformat()

    r1 = cliente.post(
        "/citas", json=solicitud(especialidad="cardiologia", inicio=inicio_10_00)
    )
    r2 = cliente.post(
        "/citas", json=solicitud(especialidad="cardiologia", inicio=inicio_10_15)
    )

    assert r1.status_code == 201
    assert r1.json()["profesional"] == "Dra. Lucía Ferrer"
    assert r2.status_code == 201
    assert r2.json()["profesional"] == "Dra. Lucía Ferrer"
"""Pruebas de caracterización del horario: partición de equivalencia y valores límite."""

from datetime import timedelta

import pytest

from tests.caracterizacion.conftest import dia_laborable, solicitud


@pytest.mark.parametrize(
    ("hora", "minuto", "codigo_esperado", "detalle_esperado"),
    [
        (7, 30, 422, "Fuera del horario de consulta"),
        (7, 45, 422, "Fuera del horario de consulta"),
        (8, 0, 201, None),
        (8, 15, 201, None),
        (12, 0, 201, None),
        (10, 7, 422, "Las citas empiezan cada 15 minutos"),
        (19, 15, 201, None),
        (19, 30, 201, None),
        (19, 45, 422, "Fuera del horario de consulta"),
        (20, 0, 422, "Fuera del horario de consulta"),
    ],
    ids=[
        "07:30-antes-apertura",
        "07:45-limite-bajo-apertura",
        "08:00-limite-apertura",
        "08:15-encima-apertura",
        "12:00-dentro-horario",
        "10:07-no-multiplo-15",
        "19:15-debajo-ultimo-inicio",
        "19:30-limite-ultimo-inicio",
        "19:45-encima-ultimo-inicio",
        "20:00-despues-cierre",
    ],
)
def test_particiones_y_valores_limite_del_horario(
    cliente, hora, minuto, codigo_esperado, detalle_esperado
):
    inicio = dia_laborable(hora=hora, minuto=minuto).isoformat()

    r = cliente.post("/citas", json=solicitud(inicio=inicio))

    assert r.status_code == codigo_esperado
    if detalle_esperado is not None:
        assert r.json() == {"detail": detalle_esperado}


@pytest.mark.parametrize("dia_semana", [5, 6], ids=["sabado", "domingo"])
def test_fin_de_semana_devuelve_422(cliente, dia_semana):
    base = dia_laborable(dias_vista=14, hora=10, minuto=0)
    fin_de_semana = base + timedelta(days=dia_semana - base.weekday())

    r = cliente.post("/citas", json=solicitud(inicio=fin_de_semana.isoformat()))

    assert r.status_code == 422
    assert r.json() == {"detail": "La consulta no abre en fin de semana"}


def test_cardiologia_a_las_19_30_se_acepta_y_termina_a_las_20_15(cliente):
    # Caracterización del comportamiento actual:
    # La validación comprueba `inicio.time() > time(19, 30)`, sin comprobar `fin`.
    # Por ello una cita de cardiología (45 min) a las 19:30 es aceptada (201)
    # y termina a las 20:15.
    inicio = dia_laborable(hora=19, minuto=30)

    r = cliente.post(
        "/citas",
        json=solicitud(especialidad="cardiologia", inicio=inicio.isoformat()),
    )

    assert r.status_code == 201
    assert r.json()["inicio"] == inicio.isoformat()
    assert r.json()["fin"] == inicio.replace(hour=20, minute=15).isoformat()

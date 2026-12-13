"""Pruebas de caracterización de cancelación (DELETE /citas/{id}), historial y especialidades."""

from tests.caracterizacion.conftest import dia_laborable, solicitud


def test_cancelar_con_antelacion_devuelve_204_y_envia_sms(cliente, buzon_sms):
    inicio = dia_laborable(hora=10, minuto=0)
    creada = cliente.post(
        "/citas",
        json=solicitud(especialidad="dermatologia", inicio=inicio.isoformat()),
    ).json()
    buzon_sms.limpiar()

    r = cliente.delete(f"/citas/{creada['id']}")

    assert r.status_code == 204
    sms = buzon_sms.mensajes()
    assert len(sms) == 1
    assert sms[0]["para"] == "34600111222@sms.reservasalud.test"
    assert sms[0]["asunto"] == "Cita cancelada"
    assert sms[0]["texto"] == (
        f"ReservaSalud: se ha cancelado su cita de dermatologia del {inicio:%d/%m/%Y}"
        f" a las {inicio:%H:%M}. Ref. {creada['id']}"
    )


def test_cancelar_dos_veces_devuelve_409(cliente):
    creada = cliente.post("/citas", json=solicitud()).json()
    cliente.delete(f"/citas/{creada['id']}")

    r2 = cliente.delete(f"/citas/{creada['id']}")

    assert r2.status_code == 409
    assert r2.json() == {"detail": "La cita ya estaba cancelada"}


def test_cancelar_cita_inexistente_devuelve_404(cliente):
    r = cliente.delete("/citas/9999")

    assert r.status_code == 404
    assert r.json() == {"detail": "La cita no existe"}


def test_cita_cancelada_libera_el_hueco(cliente):
    inicio = dia_laborable(hora=11, minuto=0).isoformat()
    c1 = cliente.post("/citas", json=solicitud(paciente="Paciente 1", inicio=inicio)).json()
    c2 = cliente.post("/citas", json=solicitud(paciente="Paciente 2", inicio=inicio)).json()
    assert c1["profesional"] == "Dr. Pablo Santos"
    assert c2["profesional"] == "Dra. Elena Vidal"

    # Cancelamos la cita del primer dermatólogo (Dr. Pablo Santos)
    rc = cliente.delete(f"/citas/{c1['id']}")
    assert rc.status_code == 204

    # Al volver a reservar a la misma hora, vuelve a asignarse al Dr. Pablo Santos
    c3 = cliente.post("/citas", json=solicitud(paciente="Paciente 3", inicio=inicio))
    assert c3.status_code == 201
    assert c3.json()["profesional"] == "Dr. Pablo Santos"


def test_historial_sale_ordenado_por_fecha_y_con_su_estado(cliente):
    tarde = dia_laborable(dias_vista=10, hora=16, minuto=0).isoformat()
    temprano = dia_laborable(dias_vista=7, hora=9, minuto=0).isoformat()

    c_tarde = cliente.post(
        "/citas", json=solicitud(telefono="+34 600 555 666", inicio=tarde)
    ).json()
    c_temprano = cliente.post(
        "/citas", json=solicitud(telefono="+34600555666", inicio=temprano)
    ).json()
    cliente.delete(f"/citas/{c_tarde['id']}")

    r = cliente.get("/pacientes/+34 600 555 666/citas")

    assert r.status_code == 200
    citas = r.json()
    assert [c["id"] for c in citas] == [c_temprano["id"], c_tarde["id"]]
    assert [c["estado"] for c in citas] == ["activa", "cancelada"]


def test_historial_paciente_sin_citas_devuelve_lista_vacia(cliente):
    r = cliente.get("/pacientes/699000111/citas")

    assert r.status_code == 200
    assert r.json() == []


def test_especialidades_devuelve_las_tres_con_su_duracion(cliente):
    r = cliente.get("/especialidades")

    assert r.status_code == 200
    assert r.json() == [
        {"especialidad": "cardiologia", "duracion_min": 45},
        {"especialidad": "dermatologia", "duracion_min": 30},
        {"especialidad": "medicina_general", "duracion_min": 30},
    ]

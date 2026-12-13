"""Adaptador de notificaciones por SMS a través de una pasarela SMTP."""

import smtplib
from email.message import EmailMessage


class NotificadorSMTP:
    def __init__(self, host: str, port: int):
        self._host = host
        self._port = port

    def enviar(self, telefono: str, asunto: str, texto: str) -> None:
        msg = EmailMessage()
        msg["From"] = "avisos@reservasalud.test"
        msg["To"] = telefono.lstrip("+") + "@sms.reservasalud.test"
        msg["Subject"] = asunto
        msg.set_content(texto)

        with smtplib.SMTP(self._host, self._port, timeout=10) as s:
            s.send_message(msg)

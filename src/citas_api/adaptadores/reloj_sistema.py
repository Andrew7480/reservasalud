"""Adaptador de reloj del sistema basado en datetime.now()."""

from datetime import datetime


class RelojSistema:
    def ahora(self) -> datetime:
        return datetime.now()

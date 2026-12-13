Herramienta: Gemini (IDE Agent) · Fecha: 2026-12-13 · Contexto: Chat

# 🔍 Informe de Code Review: `servicio_citas.py`

### Resumen de la revisión
El archivo actual cumple con la funcionalidad básica de la demo inicial, pero presenta **acoplamiento severo**, problemas de **testabilidad**, **riesgos de concurrencia** y violaciones clave de los principios de diseño limpio (**SOLID**). 

A continuación se detallan los hallazgos agrupados por severidad y categoría:

---

## 🛑 Hallazgos de Gravedad ALTA

### 1. Violación de Responsabilidad Única (SRP - Single Responsibility Principle)
* **Líneas:** 27 - 190 (clase `ServicioCitas` completa)
* **Principio / Regla:** SOLID (Single Responsibility Principle) / Clean Architecture
* **Gravedad:** **ALTA**
* **Descripción:** `ServicioCitas` funciona como una *God Class* que asume múltiples responsabilidades no relacionadas:
  1. Definición y modificación del esquema DDL de base de datos (`crear_tablas`).
  2. Validación de datos de entrada HTTP y parsing de cadenas.
  3. Lógica de negocio (asignación de profesionales, disponibilidad, horarios).
  4. Persistencia directa en base de datos mediante SQL/SQLAlchemy.
  5. Construcción y transporte de red para notificaciones por email/SMS (`smtplib`).
* **Propuesta de cambio:** Separar el servicio en capas siguiendo la Arquitectura Hexagonal (Puertos y Adaptadores):
  * `dominio/`: Entidades (`Cita`, `Profesional`) y lógica pura (`Agenda`).
  * `aplicacion/`: Casos de uso (`ReservarCitaUseCase`, `CancelarCitaUseCase`).
  * `adaptadores/`: Repositorio SQL (`SqlAlchemyCitasRepository`) y Notificador (`SmtpNotificadorSMS`).

---

### 2. Violación de Inversión de Dependencias (DIP) y Acoplamiento al Reloj (`datetime.now()`)
* **Líneas:** 31–36, 77, 141, 143
* **Principio / Regla:** SOLID (Dependency Inversion Principle) / Testabilidad y Determinismo
* **Gravedad:** **ALTA**
* **Descripción:** 
  1. El servicio instancia directamente infraestructuras concretas (`create_engine`, `smtplib.SMTP`) en su constructor en lugar de recibir interfaces/abstracciones.
  2. Consulta la hora actual usando `datetime.now()` de forma directa dentro de la lógica de negocio. Esto provoca **pruebas inestables (*flaky tests*)** e impide testear reglas de negocio como la ventana de cancelación de 24 horas.
* **Propuesta de cambio:**
  Inyectar una abstracción del puerto `Reloj` y del repositorio/notificador:
```python
# Dominio (Puerto)
from abc import ABC, abstractmethod
from datetime import datetime


class Reloj(ABC):
    @abstractmethod
    def ahora(self) -> datetime:
        pass


# Adaptador de producción
class RelojSistema(Reloj):
    def ahora(self) -> datetime:
        return datetime.now()


# Doble para pruebas unitarias
class RelojFijo(Reloj):
    def __init__(self, fecha_fija: datetime):
        self._fecha_fija = fecha_fija

    def ahora(self) -> datetime:
        return self._fecha_fija
```

---

### 3. Bug de Solapamiento e Inexistencia de Control de Concurrencia (Race Condition)
* **Líneas:** 93 - 100
* **Principio / Regla:** Integridad de datos / Concurrencia / Reglas de Negocio
* **Gravedad:** **ALTA**
* **Descripción:** 
  1. La consulta `SELECT count(*) FROM citas WHERE profesional_id = :p AND inicio = :i` solo verifica si existe una cita que comience exactamente a la misma hora (`inicio = :i`). No detecta citas que se solapen en el rango (ej. cita de cardiología de 45 min de 10:00 a 10:45 bloquea el tramo de 10:15 a 10:45).
  2. No utiliza nivel de aislamiento transaccional ni bloqueo explícito (`SELECT ... FOR UPDATE`), permitiendo que dos peticiones simultáneas reserven el mismo slot para el mismo profesional.
* **Propuesta de cambio:**
  Validar solapamientos por rangos de tiempo e incluir bloqueo de filas o transacciones atómicas:
```sql
SELECT count(*) FROM citas 
WHERE profesional_id = :p 
  AND estado = 'activa'
  AND inicio < :fin 
  AND fin > :inicio
```

---

## ⚠️ Hallazgos de Gravedad MEDIA

### 4. Mezcla de Excepciones del Framework Web (`HTTPException`) en la Capa de Servicio
* **Líneas:** 66, 68, 71, 75, 77, 79, 81, 83, 102, 137, 139, 141, 143
* **Principio / Regla:** Separación de Capas (Decoupling)
* **Gravedad:** **MEDIA**
* **Descripción:** La capa de servicios lanza `HTTPException` de FastAPI. Esto acopla la lógica interna al framework HTTP. Si en el futuro se ejecuta la lógica desde una tarea Celery, CLI o evento gRPC, el servicio fallará con excepciones HTTP inadecuadas.
* **Propuesta de cambio:** Definir excepciones de dominio puras y traducirlas a HTTP en los routers de la API (`main.py`):
```python
# dominio/excepciones.py
class CitaError(Exception):
    pass


class EspecialidadDesconocidaError(CitaError):
    pass


class SinProfesionalesDisponiblesError(CitaError):
    pass


# En main.py (API Layer)
try:
    return servicio.reservar(datos)
except EspecialidadDesconocidaError as e:
    raise HTTPException(status_code=422, detail=str(e))
```

---

### 5. Problema N+1 en Consultas a la Base de Datos (`historial`)
* **Líneas:** 171 - 188
* **Principio / Regla:** Rendimiento y Eficiencia en SQL
* **Gravedad:** **MEDIA**
* **Descripción:** En el método `historial`, por cada cita recuperada se realiza una consulta SQL adicional para obtener el nombre del profesional (`SELECT nombre FROM profesionales WHERE id = :id`), generando `N+1` consultas a la base de datos.
* **Propuesta de cambio:** Sustituir por una consulta SQL con `JOIN`:
```python
def historial(self, telefono: str) -> list[dict]:
    tel = telefono.replace(" ", "")
    with self.engine.connect() as conn:
        query = text("""
            SELECT c.id, p.nombre AS profesional, c.especialidad, c.inicio, c.fin, c.estado
            FROM citas c
            JOIN profesionales p ON c.profesional_id = p.id
            WHERE c.telefono = :t
            ORDER BY c.inicio
        """)
        filas = conn.execute(query, {"t": tel}).all()
        return [
            {
                "id": f.id,
                "profesional": f.profesional,
                "especialidad": f.especialidad,
                "inicio": f.inicio.isoformat(),
                "fin": f.fin.isoformat(),
                "estado": f.estado,
            }
            for f in filas
        ]
```

---

### 6. Riesgo de Fuga de Recursos (Resource Leak) en el Cliente SMTP
* **Líneas:** 120 - 122, 158 - 160
* **Principio / Regla:** Gestores de contexto / Resource Management
* **Gravedad:** **MEDIA**
* **Descripción:** Se conecta manualmente mediante `s = smtplib.SMTP(...)` y se llama a `s.quit()` al final. Si ocurre una excepción durante `send_message`, la llamada a `s.quit()` no se ejecuta y la conexión de red queda colgada.
* **Propuesta de cambio:** Utilizar un bloque `with`:
```python
with smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=10) as s:
    s.send_message(msg)
```

---

### 7. Credenciales y Cadenas de Conexión Hardcodeadas
* **Líneas:** 32 - 34
* **Principio / Regla:** OWASP Top 10 / Hardcoded Credentials (CWE-259)
* **Gravedad:** **MEDIA**
* **Descripción:** `url = os.environ.get("DATABASE_URL", "postgresql+psycopg://reservasalud:reservasalud@localhost:15432/reservasalud")` contiene credenciales por defecto.
* **Propuesta de cambio:** En entornos no locales, exigir la variable de entorno y lanzar un error explícito si no está definida en lugar de asumir contraseñas inseguras por defecto.

---

## ℹ️ Hallazgos de Gravedad BAJA

### 8. Código Duplicado en la Lógica de Envío de Notificaciones
* **Líneas:** 112–122 y 150–160
* **Principio / Regla:** DRY (Don't Repeat Yourself)
* **Gravedad:** **BAJA**
* **Descripción:** La creación de `EmailMessage`, formateo de remitente/destinatario y envío por SMTP se repite dos veces casi idénticamente en `reservar` y `cancelar`.
* **Propuesta de cambio:** Extraer a un método auxiliar de notificación o una clase adaptadora `NotificadorSMS`.

---

### 9. Complejidad Ciclomática Elevada ($V(G) = 13$) y Números Mágicos en `reservar`
* **Líneas:** 64 - 110
* **Principio / Regla:** Clean Code / Mantenibilidad (ISO/IEC 25010)
* **Gravedad:** **BAJA**
* **Descripción:** El método `reservar` contiene múltiples `if` anidados y números mágicos sin nombrar (`9`, `15`, `8`, `19`, `30`, `45`, `24`).
* **Propuesta de cambio:** Definir constantes descriptivas (`HORA_APERTURA = time(8, 0)`, `MINUTOS_INTERVALO = 15`) y extraer la validación de la solicitud a métodos o Value Objects dedicados.

---

## 📊 Resumen para el equipo

| Categoría | Total Hallazgos | Hallazgos Críticos / Altos |
| :--- | :---: | :---: |
| **Diseño y Arquitectura (SOLID)** | 3 | 2 (SRP, DIP) |
| **Seguridad & Concurrencia** | 2 | 1 (Race condition / Overlap) |
| **Rendimiento & SQL** | 1 | 0 |
| **Testabilidad & Calidad** | 4 | 1 (`datetime.now()`) |

**Recomendación del Revisor:** Aprobar los cambios de seguridad urgentes ya aplicados en esta rama e iniciar de inmediato la refactorización hacia Arquitectura Hexagonal (Parte G) para aislar la capa de dominio.

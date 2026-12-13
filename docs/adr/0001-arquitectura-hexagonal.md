# ADR-0001: Adopción de arquitectura hexagonal (puertos y adaptadores) para citas-api

- **Estado:** aceptada
- **Fecha:** 2026-12-13
- **Decisores:** Equipo de arquitectura y desarrollo

## Contexto
El diagnóstico realizado sobre la línea base del servicio `citas-api` demuestra un fuerte acoplamiento estructural concentrado en un único módulo (`src/citas_api/servicio_citas.py`):
- **Concentración de complejidad y cambios:** `servicio_citas.py` acumula el 100 % de la lógica de negocio, acceso SQL (`sqlalchemy`), llamadas al reloj del sistema (`datetime.now()`), envío de correos (`smtplib`) y excepciones HTTP (`fastapi.HTTPException`). Presenta una complejidad ciclomática de $V(G) = 13$ en `reservar` y $V(G) = 5$ en `cancelar`, siendo el *hotspot* principal del repositorio (puntuación 230 frente a 15 de `main.py`, según la evidencia **E5**).
- **Imposibilidad de pruebas unitarias deterministas:** Al invocar `datetime.now()` y abrir conexiones de base de datos o SMTP directamente dentro de las reglas de negocio, probar los 5 caminos de `cancelar` o las reglas de horario/antelación requiere infraestructura real y depende de la fecha y hora de ejecución.
- **Riesgo de seguridad y regresiones:** El acceso directo mediante cadenas SQL sin parametrizar en `historial` provocó una vulnerabilidad crítica de inyección SQL (CWE-89, CVSS 7.5, clasificada como *Blocker* en SonarQube Cloud según la evidencia **E4**), mientras que un *bus factor* de 1 (80 % de cambios por una sola autora) eleva el riesgo de modificar el código sin red de seguridad.

## Opciones consideradas
1. **Arquitectura hexagonal (Puertos y Adaptadores) con verificación automática:** Separar el sistema en tres capas concéntricas con regla de dependencia estricta hacia el interior: `dominio` (reglas puras y entidades sin dependencias externas), `aplicacion` (casos de uso que orquestan mediante interfaces/puertos `RepositorioCitas`, `Notificador` y `Reloj`) e `infraestructura` (adaptadores concretos para SQLAlchemy, SMTP y controladores FastAPI). Blindar estas fronteras mediante `import-linter` en G0 y G1.
2. **Refactorización en capas tradicionales (Controller → Service → Repository) sin contratos automáticos:** Dividir `servicio_citas.py` en tres archivos manteniendo el acceso directo a `datetime.now()` y sin validación estática de importaciones.
3. **No hacer nada (mantener el monolito actual y parchear solo la SQLi):** Corregir únicamente la consulta SQL en `historial` dejando intacta la estructura de `servicio_citas.py`.

## Decisión
Elegimos la **Opción 1 (Arquitectura hexagonal con verificación automática mediante `import-linter`)** porque:
- Aísla completamente las reglas clínicas y de agenda (`dominio`) de los detalles técnicos (FastAPI, SQLAlchemy, SMTP y reloj del sistema), permitiendo probar toda la lógica de negocio en milisegundos y de forma 100 % determinista mediante dobles en memoria y un `RelojFijo`.
- Reduce la complejidad ciclomática de los métodos principales por debajo del umbral objetivo ($V(G) \le 8$).
- Convierte la arquitectura en un contrato ejecutable: `import-linter` impide automáticamente en local (G0) y en CI (G1) que el dominio importe librerías de infraestructura o frameworks web.

## Consecuencias
- **Positivas:**
  - Pruebas unitarias de dominio rápidas (< 10 ms), deterministas y sin dependencias de red, base de datos ni hora del sistema.
  - Sustitución limpia de adaptadores (por ejemplo, cambiar SQLite por PostgreSQL o SMTP por un servicio externo) sin tocar una sola línea de negocio.
  - Cumplimiento verificable de los requisitos **RC-2** (modularidad), **RC-3** (complejidad $V(G) \le 8$) y **RC-6** (testabilidad) del Plan de ACS v0.1.
- **Negativas (lo que aceptamos pagar):**
  - Mayor número de archivos, interfaces (`Protocol` / clases base) y código de mapeo entre entidades de dominio y modelos de persistencia para un servicio pequeño (431 LoC iniciales).
  - Curva de aprendizaje inicial para colaboradores acostumbrados a escribir consultas SQL o respuestas HTTP directamente dentro de los servicios.
- **Cómo sabremos si nos equivocamos (indicador y umbral):**
  - Si tras completar la migración, el tiempo medio de desarrollo para añadir una nueva regla de negocio supera en más de un 50 % el tiempo de escribir las pruebas que la verifican, o si los contratos de `import-linter` requieren excepciones recurrentes (> 2 excepciones en un trimestre) para poder implementar casos de uso reales, revisaremos la granularidad de los puertos.

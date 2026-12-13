# Bitácora del Lab 2 · ReservaSalud

Una entrada por sesión: qué hice, qué medí, qué me bloqueó y cómo lo resolví.
Las cifras que pide la guía se copian aquí; el anexo de evidencias las referencia.

## Sesión 1 (Partes 0 a C)

### 1. Verificación de Entorno y Herramientas

```bash
$ python3 --version
Python 3.12.3

$ docker --version
Docker version 29.8.0, build 88096ef

$ docker compose version
Docker Compose version v5.5.1

$ make --version | head -1
GNU Make 4.3

$ docker ps -a --filter name=oralab-26ai
CONTAINER ID   IMAGE                                                COMMAND                  CREATED       STATUS                    PORTS     NAMES
1fccc756967a   container-registry.oracle.com/database/free:latest   "/bin/bash -c $SCRIP…"   6 weeks ago   Exited (137) 2 days ago             oralab-26ai
```

**Pregunta:** ¿Qué versión de Docker Compose tenéis y por qué la guía pide la 2.x o posterior?
* **Versión detectada:** Docker Compose `v5.5.1` (plugin moderno V2+).
* **Justificación:** La versión 1.x (`docker-compose`, script legacy en Python) fue discontinuada y llegó a su Fin de Vida (EOL) en julio de 2023. La versión 2.x o posterior está escrita en Go, se ejecuta nativamente como subcomando del CLI (`docker compose`), soporta la especificación Compose moderna (`compose.yaml`), ofrece mejor rendimiento, soporte para arquitecturas recientes y parches de seguridad activos.

---

### 2. Reglas de Negocio y Validación en `/docs` (Paso B.3)

**Pruebas de rechazo realizadas en Swagger UI (`/docs` -> `POST /citas`):**
1. **Especialidad inexistente** (`"especialidad": "traumatologia"`): Devuelve `422` con `{"detail": "Especialidad desconocida"}`.
2. **Cita en fin de semana** (`"inicio": "2026-12-19T10:00:00"`, sábado): Devuelve `422` con `{"detail": "La consulta no abre en fin de semana"}`.
3. **Hora fuera de intervalo de 15 min** (`"inicio": "2026-12-14T10:10:00"`): Devuelve `422` con `{"detail": "Las citas empiezan cada 15 minutos"}`.

**Reglas de negocio extraídas de `src/citas_api/servicio_citas.py`:**

*En el método `reservar`:*
- La especialidad debe existir en el catálogo (`DURACIONES`) -> **HTTP 422**: `"Especialidad desconocida"`
- El nombre del paciente y el teléfono no pueden estar vacíos -> **HTTP 422**: `"Faltan datos del paciente"`
- El teléfono (sin espacios) debe tener al menos 9 dígitos (admitiendo `+` inicial) -> **HTTP 422**: `"Teléfono no válido"`
- La fecha de inicio debe tener formato ISO 8601 válido -> **HTTP 422**: `"Fecha no válida"`
- La fecha/hora de inicio no puede ser anterior al momento actual (`datetime.now()`) -> **HTTP 422**: `"No se puede reservar en el pasado"`
- No se permiten reservas en sábado o domingo (`weekday() >= 5`) -> **HTTP 422**: `"La consulta no abre en fin de semana"`
- Las citas deben empezar en múltiplos exactos de 15 minutos y 00 segundos -> **HTTP 422**: `"Las citas empiezan cada 15 minutos"`
- El horario de inicio permitido es entre `08:00` y `19:30` inclusive -> **HTTP 422**: `"Fuera del horario de consulta"`
- Si todos los profesionales de la especialidad ya tienen una cita activa a esa hora -> **HTTP 409**: `"No hay profesionales libres"`
- **Duración (regla de cálculo):** `cardiologia` dura **45 minutos**; el resto de especialidades, **30 minutos**.

*En el método `cancelar`:*
- Si el `cita_id` no existe en la tabla `citas` -> **HTTP 404**: `"La cita no existe"`
- Si la cita no está en estado `"activa"` -> **HTTP 409**: `"La cita ya estaba cancelada"`
- Si la fecha/hora de inicio de la cita ya es anterior a `datetime.now()` -> **HTTP 409**: `"La cita ya ha pasado"`
- Si faltan menos de 24 horas entre `datetime.now()` y el inicio de la cita -> **HTTP 409**: `"Solo se puede cancelar con 24 horas de antelación"`


### 2. Política de uso de IA y Autoría

**Pregunta:** ¿Qué diferencia hay, en la nota, entre copiar una función de una IA y declararlo bien, y dejar que un agente haga vuestros commits? ¿Por qué creéis que la política distingue así los dos casos?

* **Diferencia en mi nota y evaluación:**
  * **Copiar una función y declararla adecuadamente:** Entiendo la IA como una herramienta de apoyo y copiloto. Si copio una función, la audito, entiendo exactamente qué hace y la declaro de forma transparente en `docs/lab2-ia.md`, demuestro responsabilidad ética, transparencia y que sigo manteniendo el control sobre mi código.
  * **Dejar que un agente haga mis commits:** Significa delegar por completo mi autoría y mi proceso de aprendizaje. Un `commit` representa mi firma e intención consciente como desarrollador; si dejo que un agente los haga automáticamente, invalido mi propia evaluación porque no hay garantía de que haya comprendido o validado los cambios introducidos.

* **Por qué la política distingue ambos casos (mi punto de vista):**
  1. **Herramienta de apoyo vs. Sustitución de mi aprendizaje:** Entiendo los problemas de la IA (como las alucinaciones) y que debe ser una herramienta, no alguien que me haga las tareas. No se trata solo de sacar una buena calificación, sino de aprender realmente.
  2. **Mi pensamiento crítico y mi responsabilidad técnica:** La IA genera sugerencias que pueden contener fallos. Mi rol como estudiante e ingeniero es ser crítico, validar el código y responsabilizarme del resultado, en lugar de esperar que la IA resuelva todos mis problemas a ciegas.
  3. **El significado del `commit` en Git:** Cada commit marca una decisión de arquitectura o funcionalidad tomada por mí. Permitir que un agente haga commits rompe la trazabilidad de mi aprendizaje y la reflexión detrás de cada cambio.
  4. **Evolución de mi rol como ingeniero:** En la actualidad, como ingeniero debo evolucionar y adaptarme para trabajar junto a la IA, utilizándola con criterio propio, transparencia y sin perder el dominio sobre la solución.


### 3. Diagrama de Relaciones y Dependencias entre Servicios

**Imagen del diagrama de relaciones:**

![Diagrama de relaciones](evidencias/lab2/capturas/DiagramaRelaciones.png)

**Pregunta:** ¿Cuántas flechas rojas os han salido? ¿Qué significa eso para probar `reservar` sin arrancar Docker?

- En el diagrama aparecen **3 flechas rojas** que salen desde `ServicioCitas` hacia el exterior: **PostgreSQL** (`create_engine`), el **servidor SMTP / Mailpit** (`smtplib.SMTP`) y el **reloj del sistema** (`datetime.now()`). Estas tres flechas representan dependencias externas (infraestructura y sistema operativo) que están fuertemente acopladas porque la propia clase las crea o invoca directamente en su interior.
- Actualmente **no es posible** probar el método `reservar` de forma unitaria sin arrancar Docker (al menos PostgreSQL y Mailpit), ni tampoco controlar la hora del sistema para probar reglas temporales de forma determinista. Para poder aislarlas mediante dobles de prueba (fakes, spies y stubs), primero habrá que refactorizar el diseño hacia puertos y adaptadores aplicando inyección de dependencias.

### 4. Analisis SonarQube Cloud

**Imagen del analisis:**

![Analisis sonar](evidencias/lab2/capturas/analisisSonar01.png)


| Medida (dónde está) | Valor | Qué os dice |
| :--- | :--- | :--- |
| **Lines of Code** (Overview) | 431 | El proyecto es muy pequeño, propio de un prototipo inicial. Concentrar toda la lógica en tan pocas líneas indica un alto acoplamiento en un único archivo. |
| **Maintainability rating y número de issues** (Overview) | Rating A (1.0) · 25 issues abiertos | Aunque obtiene la máxima calificación y los 25 *code smells* son leves a nivel local, esta métrica no detecta problemas arquitectónicos graves como la falta de pruebas o el acoplamiento. |
| **Technical Debt** (Measures → Maintainability) | 36 min | SonarQube estima que corregir los 25 problemas de mantenibilidad costaría solo 36 minutos (modelo SQALE), una cifra baja que oculta el riesgo real de tocar el código sin red de seguridad. |
| **Technical Debt Ratio** (Measures → Maintainability) | 0.3% (Rating A) | El coste de remediar la deuda supone apenas el 0,3% del esfuerzo estimado para reescribir el código desde cero (muy por debajo del límite del 5% para obtener la calificación A). |
| **Security issues y Security Hotspots** (Overview) | 7 security issues (Rating E) · 0 security hotspots | La calificación **E** alerta de vulnerabilidades graves o críticas en el código (como inyección SQL o credenciales/configuraciones inseguras) que impiden llevar el servicio a producción sin corregirlas. |
| **Duplications** (Overview) | 0.0% | No hay bloques de código duplicados según el umbral de SonarQube, aunque sí existe lógica repetida a pequeña escala (como abrir conexiones SMTP manualmente en varios métodos). |

### 5. Complejidad Ciclomática $V(G)$ con Ruff (Paso C.2)

**1. Cálculo de $V(G)$ para `ServicioCitas.cancelar`:**
- **Fórmula:** $V(G) = P + 1$, donde $P$.
- **Conteo:** Al revisar el código de `cancelar` en `src/citas_api/servicio_citas.py`, se encuentran exactamente **4 sentencias `if`** (comprobar si la cita existe, si está activa, si ya ha pasado y si faltan menos de 24 horas) y ningún bucle ni `except`.
- **Resultado:** $V(G) = 4 + 1 = 5$. Esto implica que se necesitan como mínimo **5 casos de prueba** para recorrer todos sus caminos independientes (de los cuales hoy solo se pueden automatizar 3 de forma determinista porque los otros 2 dependen de `datetime.now()`).

**2. Resultado real con Ruff y umbral propuesto:**
- **Comprobación en `cancelar`:** Ruff confirma un valor de **$V(G) = 5$**, coincidiendo exactamente con el cálculo manual.
```
src/citas_api/servicio_citas.py:143:9: C901 `cancelar` is too complex (5 > 1)
```
- **Complejidad de `reservar`:** Ruff reporta un valor de **$V(G) = 13$**, superando el límite estándar de 10 debido a que concentra demasiadas validaciones, consultas SQL y envío de notificaciones en un solo método.
```
src/citas_api/servicio_citas.py:67:9: C901 `reservar` is too complex (13 > 1)
```
- **Umbral propuesto para código nuevo:** Establecer un límite máximo de **$V(G) \le 8$** (o como mucho **10**, el estándar de McCabe). Al dividir la lógica en casos de uso pequeños y reglas de dominio aisladas mediante arquitectura hexagonal, mantener funciones por debajo de 8 caminos facilita su lectura y garantiza que puedan probarse por completo con pocos tests unitarios.

### 6. Análisis de Hotspots y Bus Factor (Paso C.3)

| Archivo | Cambios (commits) | Suma de $V(G)$ de sus funciones | Cambios $\times V(G)$ |
| :--- | :---: | :---: | :---: |
| `src/citas_api/servicio_citas.py` | 10 | 23 | **230** |
| `src/citas_api/main.py` | 3 | 5 | **15** |

**Respuestas al diagnóstico del historial:**

- **¿Qué archivo es el *hotspot* y por cuánto?**
  El *hotspot* indiscutible es **`src/citas_api/servicio_citas.py`**, con una puntuación de **230 frente a 15** de `main.py`. Concentra tanto la mayor frecuencia de modificaciones como toda la complejidad ciclomática del sistema.
- **¿Qué porcentaje de sus cambios hizo una sola persona y qué riesgo supone (*bus factor*)?**
  **Marta Ruiz** realizó **8 de los 10 commits** sobre `servicio_citas.py`, lo que equivale al **80 %** de los cambios. Esto supone un ***bus factor* de 1**: casi todo el conocimiento funcional y técnico reside en una única persona; si abandona el equipo, nadie más comprende cómo mantener el archivo sin riesgo de romperlo.
- **¿Cuántos de los 15 mensajes de commit siguen Conventional Commits?**
  De los 15 commits del historial inicial del proyecto (`lab2-inicio`), solo **4** siguen el estándar Conventional Commits (`chore: punto de partida del Lab 2`, `feat(dominio): módulo agenda para la refactorización`, `docs: README` y `fix: cardiología dura 45 minutos`), mientras que los **11** restantes (73 %) son mensajes libres sin prefijo ni tipo (`hotfix horario...`, `wip justificantes`, `arreglo cancelar...`), lo que dificulta generar notas de versión automáticas o auditar qué tipo de cambios se introdujeron.

### 7. Cálculo del Ratio de Deuda Técnica (Paso C.4)

1. **Pregunta:** ¿Qué proporción del coste de escribir `citas-api` habría que invertir para eliminar su deuda técnica, y qué calificación le corresponde?
2. **Datos:**
   - $L = 431\text{ líneas}$ (Lines of Code medidas en SonarQube Cloud)
   - $D = 36\text{ min}$ (Technical Debt / `sqale_index` de SonarQube Cloud)
   - $c = 30\text{ min/línea}$ (coste de desarrollo estimado por línea en el modelo SQALE)
3. **Fórmula:**
   $$\text{Ratio} = \frac{D}{c \times L}$$
4. **Sustitución:**
   $$\text{Ratio} = \frac{36\text{ min}}{30\text{ min/línea} \times 431\text{ líneas}} = \frac{36}{12\,930} \approx 0,002784 = 0,28\% \approx 0,3\%$$
5. **Comprobación de sentido:** El resultado redondeado (**0,3 %**) coincide exactamente con el *Technical Debt Ratio* (`sqale_debt_ratio`) reportado por SonarQube Cloud en la evidencia E4, y al ser inferior al 5 %, le corresponde la calificación **A**.
6. **Interpretación y decisión:** Aunque la calificación de mantenibilidad es **A** (0,3 % de deuda), no refleja en absoluto el miedo real del equipo a modificar este código. El modelo SQALE de SonarQube solo suma problemas locales de estilo o *code smells* sencillos, pero ignora riesgos estructurales críticos: la ausencia total de pruebas automáticas, el fuerte acoplamiento en un único archivo *hotspot* (`servicio_citas.py`, $V(G)=23$), un *bus factor* de 1 (80 % de cambios de una sola persona) y vulnerabilidades graves de seguridad (Rating E). Un sistema pequeño y mal diseñado puede sacar una A en mantenibilidad y aun así ser peligroso de tocar.

### 8. Vulnerabilidad de Inyección SQL y Security Advisory (Paso C.5)

**Cálculo de severidad CVSS 3.1 (`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N` → 7.5 High):**
- **Attack Vector (AV): Network (N):** La vulnerabilidad es explotable de forma remota a través de la API HTTP sin necesidad de acceso local.
- **Attack Complexity (AC): Low (L):** No requiere condiciones especiales ni preparación compleja; basta con enviar una cadena manipulada en la URL.
- **Privileges Required (PR): None (N):** El endpoint `/pacientes/{telefono}/citas` es accesible sin autenticación previa.
- **User Interaction (UI): None (N):** El atacante ejecuta la petición directamente contra la API sin intervención de otro usuario.
- **Scope (S): Unchanged (U):** El impacto se limita al ámbito de los datos gestionados por la base de datos de `citas-api`.
- **Confidentiality (C): High (H):** Permite extraer todas las citas y datos médicos de todos los pacientes almacenados en la tabla `citas`.
- **Integrity (I): None (N):** La consulta vulnerable es un `SELECT` de solo lectura (aunque según el motor podría encadenarse, el impacto directo demostrado es lectura total).
- **Availability (A): None (N):** No provoca denegación de servicio ni borrado directo en el escenario probado.

**Respuestas a las preguntas del Paso C.5:**
- **Severidad asignada y plazo de corrección:** Se ha asignado severidad **Alta (7.5 CVSS 3.1)**. Según el plan de calidad de ReservaSalud, una vulnerabilidad alta debe corregirse en un plazo máximo de **7 días** (frente a 48 horas para una crítica).
- **¿La detectó SonarQube en C.1 y cómo la clasificó?**
  Sí, SonarQube Cloud la detectó en el análisis inicial mediante análisis de flujo de datos (*taint analysis*), rastreando la entrada desde el parámetro `telefono` de `main.py` hasta la consulta SQL en `src/citas_api/servicio_citas.py` (línea 184). La clasificó como un problema de **Seguridad (Vulnerability)** bajo la regla **`pythonsecurity:S3649`** (*Database queries should not be vulnerable to injection attacks*) con severidad **Blocker** (impacto máximo en seguridad) y un esfuerzo estimado de corrección de **30 minutos**.

## Sesión 2 (Partes D a F)

### 1. Requisitos de Calidad Medibles (ISO/IEC 25010)

A partir del diagnóstico de la Parte C y del estándar ISO/IEC 25010, se establecen los siguientes requisitos cuantificables para el servicio `citas-api`:

| ID | Característica ISO/IEC 25010 | Métrica y Umbral Objetivo | Instrumento y Puerta de Control |
| :--- | :--- | :--- | :--- |
| **RC-1** | **Seguridad** · Confidencialidad e Integridad | **0** vulnerabilidades altas o críticas abiertas más allá del plazo fijado en §8 (48 h críticas, 7 días altas) y **0** *security hotspots* sin revisar. | Semgrep y Trivy en **G1**; SonarQube Cloud (Quality Gate) en **G2**. |
| **RC-2** | **Mantenibilidad** · Modularidad | **0** contratos de arquitectura hexagonal rotos en `main` (el dominio no importa infraestructura ni frameworks). | `import-linter` en **G0** (pre-commit) y **G1** (CI). |
| **RC-3** | **Mantenibilidad** · Analizabilidad y Modificabilidad | Ratio de deuda técnica (SQALE) **< 5,0 %** (Rating A) y complejidad ciclomática **$V(G) \le 8$** en toda función o método nuevo. | Ruff (`C901`) en **G0** y **G1**; SonarQube Cloud en **G2**. |
| **RC-4** | **Mantenibilidad** · Reusabilidad | Densidad de líneas duplicadas **< 3,0 %** en código nuevo y general. | SonarQube Cloud en **G2**. |
| **RC-5** | **Fiabilidad** · Madurez y Tolerancia a fallos | **100 %** de las pruebas automáticas (unitarias, arquitectura y caracterización) pasando en cada cambio y **0** *bugs* abiertos en SonarQube. | `pytest` en **G0** y **G1**; SonarQube Cloud en **G2**. |
| **RC-6** | **Mantenibilidad** · Capacidad de ser probado (*Testability*) | Cobertura de líneas en la capa de `dominio` **$\ge 85\%$** (y $\ge 80\%$ en código nuevo), con el reloj desacoplado mediante puerto `Reloj`. | `pytest --cov` en **G1**; SonarQube Cloud en **G2**. |

### 2. Partición de equivalencia y valores límite del horario (Paso E.3)

| Clase de equivalencia de la hora de inicio | ¿Válida o no válida? | Representante elegido |
| :--- | :--- | :--- |
| Antes de la apertura | No válida (422) | `07:30` |
| Dentro del horario, en múltiplos de 15 minutos | Válida (201) | `12:00` |
| Después del último inicio permitido | No válida (422) | `20:00` |
| Minuto que no es múltiplo de 15 | No válida (422) | `10:07` |
| Sábado o domingo | No válida (422) | Sábado a las `10:00` y domingo a las `10:00` |

| Límite | Valor justo debajo | Valor en el límite | Valor justo encima |
| :--- | :--- | :--- | :--- |
| Apertura (`08:00`), con paso de 15 min | `07:45` (422, no válida) | `08:00` (201, válida — usa `<`, no `<=`) | `08:15` (201, válida) |
| Último inicio (`19:30`), con paso de 15 min | `19:15` (201, válida) | `19:30` (201, válida — usa `>`, no `>=`) | `19:45` (422, no válida) |

* **Pregunta incómoda (cardiología a las `19:30`):** La API **sí la acepta** (`201`) y fija `fin` a las **`20:15`** (45 minutos después), porque la validación solo comprueba `inicio.time() > time(19, 30)` sin verificar que la consulta termine dentro del horario de apertura.

### 3. Cancelación, historial y por qué no se prueba aún la regla de las 24 horas (Paso E.4 )

* **Limitación de testabilidad (regla de las 24 horas):** `ServicioCitas.cancelar` compara `fila.inicio - datetime.now() < timedelta(hours=24)` usando directamente el reloj del sistema (`datetime.now()`). Intentar probar este caso ahora con citas reales en la API produciría una **prueba no determinista**: para estar a menos de 24 horas, la cita tendría que ser mañana, pero mañana puede caer en fin de semana (rechazado por la validación de reserva) o ejecutarse después de las 19:30 (fuera de horario). En la Parte G inyectaremos un puerto `Reloj` (`RelojFijo` en pruebas unitarias) para probar esta regla con total determinismo a cualquier hora.

### 4. Comparación entre la revisión estructural y la de la IA (Paso F.3)

* **¿Qué encontramos nosotros que la IA no vio?**
  La violación de **OCP / dos fuentes de verdad** entre el diccionario `DURACIONES` definido en la línea 15 (`{"cardiologia": 45, "dermatologia": 30, "medicina_general": 30}`) y el `if esp == "cardiologia": 45 else: 30` codificado a fuego dentro de `ServicioCitas.reservar`. La IA mencionó los números `30` y `45` de pasada como «números mágicos», pero no advirtió que duplican una tabla de configuración ya existente en el mismo módulo.
* **¿Qué vio la IA que nosotros no?**
  Detectó tres detalles técnicos valiosos que no habíamos recogido en nuestra tabla inicial: (1) el patrón de consulta **N+1** en `historial` al consultar `profesionales` dentro del bucle `for f in filas:`, (2) la posible **fuga de socket SMTP** al no usar `with smtplib.SMTP(...)`, y (3) el riesgo **CWE-259** de dejar credenciales por defecto en el fallback de `os.environ.get("DATABASE_URL", ...)` .
* **¿Detectó la inyección SQL?**
  **No**, porque en el momento de ejecutar la revisión (Paso F.3) ya habíamos aplicado el parche de consulta parametrizada. La IA confirmó indirectamente que la consulta actual es segura y solo señaló el N+1.
* **¿Cuánto tiempo nos habría costado comprobar todas sus afirmaciones si no tuviéramos las pruebas de caracterización?**
  Sin las 34 pruebas de caracterización, verificar si sus propuestas (especialmente cambiar la consulta de disponibilidad a `inicio < :fin AND fin > :inicio`, extraer excepciones HTTP o sustituir el N+1 por un `JOIN`) rompían el contrato actual habría requerido entre 45 y 60 minutos de pruebas manuales con `curl` y Mailpit por cada cambio. Con la suite de caracterización en marcha, comprobar cualquier hipótesis toma menos de 2 segundos y evita introducir cambios de comportamiento no autorizados antes de tiempo.

## Sesión 3 (Partes G y H)

## Parte G · Refactorización a arquitectura hexagonal

### Paso G.2 — El dominio: errores, modelos y puertos

* **¿Qué tres «flechas rojas» de nuestro mapa de la Parte B se han convertido en puertos?**
    1. **Persistencia en PostgreSQL (`SQLAlchemy` / `create_engine`)** $\rightarrow$ puerto **`RepositorioCitas`**: abstrae la consulta de profesionales por especialidad, la comprobación de disponibilidad, el guardado/actualización de citas y la lectura del historial por teléfono, eliminando las consultas SQL directas desde la lógica de negocio.
    2. **Pasarela de avisos SMS (`smtplib.SMTP` / `EmailMessage`)** $\rightarrow$ puerto **`NotificadorSms`**: desacopla la construcción y el envío de notificaciones (confirmación y cancelación de cita) del protocolo SMTP y de la red.
    3. **Reloj del sistema (`datetime.now()`)** $\rightarrow$ puerto **`Reloj`**: encapsula la obtención de la fecha y hora actual (`ahora() -> datetime`), evitando que el dominio dependa directamente del estado global del sistema operativo.

* **¿Por qué el reloj es un puerto y no una simple llamada a `datetime.now()`?**
  Porque `datetime.now()` es una dependencia implícita y no determinista con el exterior (el reloj del sistema operativo). Si el dominio lo invoca directamente:
    1. **Imposibilita las pruebas unitarias deterministas:** reglas como impedir reservas en el pasado o exigir al menos **24 horas de antelación** para cancelar (que en la Parte E quedó sin poder probarse de forma fiable) pasan a depender de la hora real en que se ejecute `pytest`, provocando pruebas frágiles (*flaky*) o lentas.
    2. **Viola el Principio de Inversión de Dependencias (DIP):** al convertirlo en el puerto `Reloj`, en producción se inyecta `RelojSistema` (que delega en `datetime.now()`) y en las pruebas unitarias se inyecta un `RelojFijo` con una hora controlada, permitiendo verificar en milisegundos los valores límite exactos (p. ej., 23 h 59 min frente a 24 h 00 min) sin tocar la lógica del dominio.

### Paso G.8 — Medición y cálculo: tiempo y determinismo de la suite

1. **Pregunta.** Cuando `citas-api` tenga 400 pruebas, ¿cuánto tardará la suite si todas fueran como las de caracterización y cuánto si el 90 % fueran unitarias?

2. **Datos.**
    * `tc` = 62,0 ms/prueba (media de 5 ejecuciones de las 34 pruebas de caracterización: 2,107 s).
    * `tu` = 1,2 ms/prueba (media de 5 ejecuciones de las 7 pruebas unitarias: 0,008 s).
    * `N` = 400 pruebas.
    * `f` = 0,9 (fracción unitaria de la pirámide; `1 - f` = 0,1 de integración/caracterización).

3. **Fórmula.**
    * `T_todas = N × tc`
    * `T_piramide = (f × N × tu) + ((1 - f) × N × tc)`

4. **Sustitución.**
    * `T_todas` = 400 × 62,0 ms = 24 800 ms = **24,8 s**
    * `T_piramide` = (0,9 × 400 × 1,2 ms) + (0,1 × 400 × 62,0 ms) = 432 ms + 2 480 ms = 2 912 ms = **2,912 s**
    * `Cociente` = 24,8 s / 2,912 s ≈ **8,52x** (la suite piramidal es 8,52 veces más rápida, ahorrando un 88,3 % del tiempo total).

5. **Comprobación de sentido.**
    * Si `f = 0`, `T_piramide` = 0 + (1 × 400 × 62,0 ms) = `T_todas` = 24,8 s.
    * Si `f = 1`, `T_piramide` = 400 × 1,2 ms = 0,48 s.
    * El cociente obtenido (8,52) cumple `1 <= 8,52 <= (tc / tu)` = `62,0 / 1,2` ≈ 51,67.

6. **Interpretación y decisión.**
    * **Requisito de capacidad para ser probado (Parte D):** Se cumple por completo. Las pruebas unitarias se ejecutan en **0,008 s** (1,2 ms/prueba) sin depender de Docker, PostgreSQL ni Mailpit (verificado en la evidencia `E10b` con todos los contenedores de ReservaSalud detenidos), garantizando feedback inmediato en cada commit y en los pipelines de CI.
    * **Determinismo de la prueba de las 24 horas:** Ahora es **100 % determinista**. Al inyectar el doble `RelojFijo` a través del puerto `Reloj`, la regla de antelación mínima de 24 horas para cancelar se verifica en los valores límite exactos (24 h 00 min permitida frente a 23 h 59 min rechazada) sin depender de la hora real del sistema operativo ni provocar falsos fallos (*flaky tests*).


### E11 — Contratos de arquitectura con `import-linter`

* **¿Por qué se rompe también el contrato de los casos de uso si no hemos tocado `aplicacion/`?**
  Porque las importaciones en Python son **transitivas** y `import-linter` evalúa el grafo completo de dependencias, no solo los `import` directos de cada fichero. Como `citas_api.aplicacion.citas` importa a `citas_api.dominio.modelos` (en la línea 5), al añadir `import smtplib` y `import sqlalchemy` dentro de `dominio/modelos.py`, la capa de aplicación pasa a arrastrar indirectamente (`aplicacion.citas -> dominio.modelos -> smtplib / sqlalchemy`) esas dependencias prohibidas en tiempo de carga del módulo.

* **¿Qué nos dice eso sobre las dependencias transitivas?**
  Que la pureza de las capas interiores del hexágono (`dominio`) es la base estructural de todo el sistema: si el núcleo se acopla a una librería de infraestructura o framework, **contamina automáticamente a todas las capas que dependen de él** (`aplicacion` y los tests unitarios), anulando el aislamiento aunque no se haya modificado ni una sola línea fuera del dominio. Contar con contratos automáticos (`import-linter`) en CI detecta esa fuga en segundos antes de que se propague.


## Sesión 4 (Partes I y J)

### I.4 — Trivy en CI vs. Dependabot

* **¿Qué ventaja tiene Trivy en el pipeline frente a Dependabot, y qué ventaja tiene Dependabot frente a Trivy?**
  * **Ventaja de Trivy (gate síncrono en cada PR):** Analiza el código y el lockfile **en el momento de proponer un cambio** y actúa como barrera activa (bloquea la fusión si se intenta añadir una dependencia vulnerable o si el árbol actual tiene una CVE alta/crítica con parche). Además, escanea exactamente el artefacto que se va a construir (lockfile, contenedor o sistema de archivos) con control explícito sobre severidades y fallos de CI.
  * **Ventaja de Dependabot (vigilancia continua asíncrona sobre `main`):** No necesita que nadie abra un PR para revisar el repositorio. Si hoy fusionamos un código 100 % limpio y **mañana se publica una CVE nueva** sobre una dependencia que ya estaba en `main`, Dependabot lo detecta automáticamente en segundo plano, genera una alerta de seguridad y abre un Pull Request con la actualización propuesta sin esperar a que el equipo toque el código.
<- Responsable: TU NOMBRE Y prueba de fuego G3 -->

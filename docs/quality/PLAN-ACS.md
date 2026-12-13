# Plan de ACS · ReservaSalud · v0.1

<!--
Estructura de las diapositivas 3.8.3 (contenido mínimo de cada sección) y 3.8.4
(extracto del plan v3.2 de ReservaSalud) del Tema 3.
Este documento explica el QUÉ y el PORQUÉ. El CÓMO ejecutable vive en el repositorio:
.github/workflows/, .pre-commit-config.yaml, pyproject.toml, sonar-project.properties...
Cada cambio de este plan se hace por Pull Request, como el código.
-->

| Versión | Fecha | Autor | Cambios |
|---|---|---|---|
| 0.0 | — | — | Plantilla vacía |
| 0.1 | 2026-12-13 | E008 (Andrew7480) | Primera versión operativa (Lab 2): alcance y requisitos ISO/IEC 25010, marco normativo, roles y CODEOWNERS, DoD, estrategia inicial de pruebas, Quality Gates G0–G3, política de seguridad y dependencias, línea base de métricas y gestión de riesgos. |

---

## 1. Propósito, alcance y contexto · Lab 2

**Propósito y alcance:**
Este Plan de Aseguramiento de la Calidad del Software (ACS) establece los controles, métricas y puertas de verificación obligatorias para el servicio **`citas-api`** de **ReservaSalud**, encargado de gestionar la reserva, cancelación y consulta de historial de citas médicas. El plan cubre el código fuente (`src/`), las pruebas automáticas (`tests/`), la configuración de infraestructura y despliegue (`compose.yaml`, `Dockerfile`), la gestión de dependencias (`requirements.in`, `requirements.txt`), los flujos de integración continua (`.github/workflows/`) y la documentación técnica (`docs/`).

**Usuarios afectados:**
- **Pacientes:** reservan, consultan su historial y cancelan citas médicas aportando datos identificativos y de contacto.
- **Profesionales sanitarios y personal administrativo:** gestionan agendas, especialidades y disponibilidad de consulta.
- **Equipo de desarrollo y operaciones:** mantiene, evoluciona y despliega el servicio de forma segura y verificable.

**Requisitos de calidad medibles (ISO/IEC 25010):**

| ID | Característica ISO/IEC 25010 | Métrica y Umbral Objetivo | Instrumento y Puerta de Control |
| :--- | :--- | :--- | :--- |
| **RC-1** | **Seguridad** · Confidencialidad e Integridad | **0** vulnerabilidades altas o críticas abiertas más allá del plazo fijado en §8 y **0** *security hotspots* sin revisar. | Semgrep y Trivy en **G1**; SonarQube Cloud en **G2**. |
| **RC-2** | **Mantenibilidad** · Modularidad | **0** contratos de arquitectura hexagonal rotos en `main` (el dominio no importa infraestructura ni frameworks). | `import-linter` en **G0** y **G1**. |
| **RC-3** | **Mantenibilidad** · Analizabilidad y Modificabilidad | Ratio de deuda técnica (SQALE) **< 5,0 %** (Rating A) y complejidad ciclomática **$V(G) \le 8$** en toda función o método nuevo. | Ruff (`C901`) en **G0** y **G1**; SonarQube Cloud en **G2**. |
| **RC-4** | **Mantenibilidad** · Reusabilidad | Densidad de líneas duplicadas **< 3,0 %** en código nuevo y general. | SonarQube Cloud en **G2**. |
| **RC-5** | **Fiabilidad** · Madurez y Tolerancia a fallos | **100 %** de las pruebas automáticas pasando en cada cambio y **0** *bugs* abiertos en SonarQube. | `pytest` en **G0** y **G1**; SonarQube Cloud en **G2**. |
| **RC-6** | **Mantenibilidad** · Capacidad de ser probado (*Testability*) | Cobertura de líneas en `dominio` **$\ge 85\%$** (y $\ge 80\%$ en código nuevo), con el reloj desacoplado mediante puerto `Reloj`. | `pytest --cov` en **G1**; SonarQube Cloud en **G2**. |

---

## 2. Marco normativo · Lab 2

- **RGPD (Reglamento (UE) 2016/679) y LOPDGDD:** El sistema trata datos identificativos (nombre, teléfono) asociados a especialidades médicas y citas sanitarias, considerados **datos de categoría especial (salud, art. 9 RGPD)**. Exige confidencialidad estricta, control de acceso en los endpoints de historial, minimización de datos en logs y remediación urgente de cualquier brecha como la inyección SQL detectada en `/pacientes/{telefono}/citas`.
- **Directiva NIS2 (UE 2022/2555) y Ley de Ciberresiliencia (CRA, Reglamento (UE) 2024/2847):** El sector sanitario está clasificado como entidad esencial en NIS2, lo que obliga a aplicar gestión de vulnerabilidades, análisis de cadena de suministro (SCA) y divulgación coordinada. Asimismo, si el software se distribuye o comercializa como producto con elementos digitales, el CRA exige entregarlo sin vulnerabilidades explotables conocidas, mantener un inventario de componentes (SBOM) y publicar actualizaciones de seguridad.
- **Esquema Nacional de Seguridad (ENS, RD 311/2022):** Aplicable en caso de interoperar o prestar servicios a entidades del sector público sanitario español, exigiendo trazabilidad, gestión de configuración y control de cambios auditables.
- **Reglamento Europeo de Inteligencia Artificial (AI Act, Reglamento (UE) 2024/1689):** Si en versiones futuras se incorpora un módulo de IA para sugerencia u optimización de huecos de agenda, deberá clasificarse según su nivel de riesgo, documentar sus datos de entrenamiento, garantizar supervisión humana y evitar sesgos en la asignación de citas.

---

## 3. Organización y roles · Lab 2

Dado el historial inicial del proyecto (donde una sola desarrolladora concentraba el 80 % de los cambios en el módulo principal, *bus factor* = 1), se establece una estructura clara de responsabilidades para evitar puntos únicos de fallo:

| Actividad / Decisión | Desarrollador (Autor PR) | Revisor / Maintainer (`CODEOWNERS`) | Responsable de Seguridad |
| :--- | :---: | :---: | :---: |
| Implementar cambios y pruebas en rama | **R** | **C** | **I** |
| Ejecutar puertas locales (`G0`) antes de push | **R** | **I** | — |
| Aprobar Pull Request hacia `main` (`G1`/`G2`) | **C** | **A / R** | **I** |
| Modificar arquitectura, CI o `PLAN-ACS.md` | **R** | **A / R** | **C** |
| Gestionar *Security Advisories* y CVE críticos | **R** | **C** | **A / R** |

*(**R** = Responsable de ejecución, **A** = Aprobador final, **C** = Consultado, **I** = Informado).*

- **Reglas de gobierno:**
  - La rama `main` está protegida: ningún cambio entra por `push` directo; todo cambio requiere Pull Request y aprobación de al menos un revisor designado en `.github/CODEOWNERS`.
  - El conocimiento de los módulos críticos (`dominio` y `aplicacion`) debe repartirse mediante revisiones cruzadas para elevar el *bus factor* por encima de 1.

---

## 4. Objetivos de calidad (SLI, SLO y presupuesto de error) · Lab 5

*Pendiente de definir en el Lab 5 (observabilidad, métricas de latencia, disponibilidad y presupuesto de error).*

---

## 5. Estándares y Definition of Done · Lab 2

**Estándares técnicos y de gestión:**
- **Estilo y formato:** Cumplimiento estricto de las reglas de **Ruff** (`pyproject.toml`), nombres descriptivos en español consistente con el dominio y separación limpia de capas según arquitectura hexagonal (`dominio`, `aplicacion`, `infraestructura`).
- **Control de versiones:** Ramas cortas (`feat/...`, `fix/...`, `refactor/...`, `docs/...`) creadas desde `main`. Los mensajes de commit deben seguir **Conventional Commits** (`feat:`, `fix:`, `refactor:`, `test:`, `docs:`, `ci:`, `chore:`).
- **Declaración de uso de IA:** Todo uso de herramientas de IA generativa en código, pruebas o documentación debe registrarse en `docs/lab2-ia.md` y verificarse mediante revisión humana.

**Definition of Done (DoD) de un Pull Request:**
Un PR solo puede fusionarse a `main` si cumple todos estos criterios:
1. Código implementado respetando los contratos de arquitectura hexagonal (`import-linter` en verde).
2. Pruebas unitarias, de caracterización y de arquitectura pasando al 100 % sin depender del reloj real (`datetime.now()` desacoplado).
3. Sin errores de estilo ni funciones nuevas con complejidad ciclomática $V(G) > 8$.
4. Todas las comprobaciones automáticas de CI (**G1**) y el Quality Gate de SonarQube Cloud (**G2**) en estado `PASS`.
5. Plantilla de Pull Request completada y revisión aprobada por un `CODEOWNER` distinto del autor (o autoverificada con evidencia cuando se trabaja en solitario en laboratorio).

---

## 6. Estrategia de pruebas · Lab 2 (inicio) y Lab 3

- **Base (caracterización):** Suite en `tests/caracterizacion/` que congela el comportamiento observable actual de la API (incluyendo casos límite y respuestas HTTP) antes de refactorizar para evitar regresiones.
- **Nivel 1 — Pruebas unitarias de dominio (`tests/unidad/`):** Pruebas rápidas y deterministas (< 10 ms por prueba) sobre entidades, objetos valor y reglas de negocio puras (`Agenda`, cálculo de duración por especialidad, validación de teléfono, antelación de 24 h), inyectando un reloj falso (`RelojFijo`) y dobles en memoria.
- **Nivel 2 — Pruebas de arquitectura (`tests/arquitectura/`):** Verificación automática de fronteras entre capas mediante `import-linter` para garantizar que `dominio` no depende de `fastapi`, `sqlalchemy` ni `smtplib`.
- **Nivel 3 — Pruebas de integración y seguridad:** Pruebas contra SQLite/PostgreSQL con adaptadores reales y pruebas de regresión de seguridad (verificando que las entradas maliciosas en `/pacientes/{telefono}/citas` son neutralizadas mediante consultas parametrizadas).
- *(En el Lab 3 se incorporarán pruebas de mutación y métricas avanzadas de cobertura).*

---

## 7. Quality Gates · Lab 2 (G0–G3), Lab 3 (G5), Lab 4 (G4), Lab 5 (G6)

| Gate | Momento | Criterio y Umbral | Acción | Responsable | Evidencia / Herramienta |
| :--- | :--- | :--- | :---: | :--- | :--- |
| **G0** | Pre-commit / Pre-push (local) | Formato y lint Ruff limpios, $V(G) \le 8$, `import-linter` sin infracciones y `pytest` en verde. | **Hard** (bloquea commit/push local) | Desarrollador | `.pre-commit-config.yaml` (E3) |
| **G1** | Pull Request / Push en CI | `ruff check`, `lint-imports`, `pytest` (unidad + arquitectura + caracterización), Semgrep (SAST) y Trivy (SCA) sin hallazgos bloqueantes. | **Hard** (bloquea merge en GitHub) | CI / Revisor | `.github/workflows/ci.yml` |
| **G2** | Análisis estático en PR / `main` | Quality Gate de SonarQube Cloud: 0 nuevas vulnerabilidades, 0 nuevos *bugs*, deuda técnica < 5 % (Rating A), duplicación < 3 %. | **Hard** (bloquea merge si falla el QG) | SonarQube / Revisor | SonarQube Cloud (E4) |
| **G3** | Revisión de código y seguridad | Plantilla de PR completa, revisión de código aprobada y 0 *Security Advisories* críticos vencidos. | **Hard** (branch protection) | `CODEOWNERS` | GitHub PR & Advisories |
| **G4** | Pre-despliegue / Build imagen | *Pendiente de definir en Lab 4.* | — | — | — |
| **G5** | Calidad profunda de pruebas | *Pendiente de definir en Lab 3 (mutación).* | — | — | — |
| **G6** | Post-despliegue / Producción | *Pendiente de definir en Lab 5 (SLO/error budget).* | — | — | — |

---

## 8. Seguridad y cadena de suministro · Lab 2 y Lab 4

- **Análisis estático de seguridad (SAST):** Ejecución automática de **Semgrep** en CI (G1) y análisis de flujo de datos en **SonarQube Cloud** (G2) para detectar inyecciones (CWE-89), credenciales embebidas y configuraciones inseguras.
- **Análisis de composición de software (SCA) y dependencias:**
  - Las dependencias directas se declaran en `requirements.in` y se fijan con versiones exactas y hashes en `requirements.txt` mediante `pip-compile`.
  - **Dependabot** revisa semanalmente actualizaciones de `pip` y `github-actions` abriendo PRs automáticos verificados por CI.
  - **Trivy** audita las dependencias en busca de CVE conocidos en cada PR.
- **Gestión de vulnerabilidades y divisación privada:** Ninguna vulnerabilidad se reporta en Issues públicos; se documentan mediante **GitHub Private Security Advisories** con puntuación CVSS 3.1 hasta su corrección y publicación coordinada.
- **Plazos máximos de corrección (SLA de seguridad):**

| Severidad (CVSS 3.1) | Plazo máximo de remediación | Acción exigida |
| :--- | :---: | :--- |
| **Crítica (9.0 – 10.0)** | **48 horas** | *Hotfix* prioritario, bloqueo de despliegues no urgentes y aviso privado. |
| **Alta (7.0 – 8.9)** | **7 días** | Corrección en sprint activo con prueba de regresión obligatoria (ej. SQLi CWE-89, CVSS 7.5). |
| **Media (4.0 – 6.9)** | **30 días** | Planificación en backlog y resolución antes de la siguiente *release* menor. |
| **Baja (0.1 – 3.9)** | **90 días** | Resolución ordinaria durante mantenimiento rutinario. |

*(En el Lab 4 se añadirá el escaneo de imágenes Docker y firma/SBOM en el pipeline de entrega).*

---

## 9. Despliegue y gestión de cambios · Lab 4

*Pendiente de definir en el Lab 4 (estrategia de despliegue, entornos, rollback y automatización CD).*

---

## 10. Observabilidad e incidentes · Lab 5

*Pendiente de definir en el Lab 5 (logs estructurados, métricas, trazas y respuesta a incidentes).*

---

## 11. Fiabilidad y resiliencia · Lab 5

*Pendiente de definir en el Lab 5 (tolerancia a fallos, reintentos, circuit breakers y pruebas de resiliencia).*

---

## 12. Métricas e informes · Lab 2 (línea base) y Lab 5

**Línea base inicial del proyecto (`main`, commit base antes de refactorización, Evidencias E4 y E5):**

| Métrica | Valor Línea Base (v0.1) | Estado / Diagnóstico |
| :--- | :---: | :--- |
| **Lines of Code (`ncloc`)** | 431 | Código concentrado en un único módulo (`servicio_citas.py`). |
| **Maintainability Rating / Issues** | Rating A (1.0) · 25 issues | Aparentemente limpio a nivel local, pero sin separación de capas. |
| **Technical Debt (`sqale_index`)** | 36 min | Subestima el coste real de cambio por ausencia de pruebas. |
| **Technical Debt Ratio** | 0,3 % | Muy por debajo del 5 %, pero engañoso ante el acoplamiento estructural. |
| **Security Vulnerabilities / Rating** | 7 issues · **Rating E** | Incluye inyección SQL `Blocker` (`pythonsecurity:S3649`, CVSS 7.5). |
| **Security Hotspots** | 0 | Sin puntos de revisión manual pendientes en SonarQube. |
| **Duplicated Lines Density** | 0,0 % | Sin bloques duplicados detectados por encima del umbral. |
| **Complejidad Ciclomática máxima $V(G)$** | 13 (`reservar`) / 5 (`cancelar`) | `reservar` supera el umbral recomendado ($\le 8$–$10$). |
| **Puntuación Hotspot máxima** | 230 (`servicio_citas.py`) | 10 commits $\times \sum V(G)=23$ (15 veces mayor que `main.py`). |
| **Bus Factor** | 1 (80 % de un autor) | 8 de 10 commits en el archivo crítico pertenecen a una sola persona. |

*(En el Lab 5 se añadirán los paneles periódicos de seguimiento en producción).*

---

## 13. Riesgos · Lab 2

| ID | Riesgo de calidad identificado | Probabilidad | Impacto | Estrategia de mitigación |
| :--- | :--- | :---: | :---: | :--- |
| **R-1** | **Exposición de datos médicos por inyección SQL** en `/pacientes/{telefono}/citas` (CWE-89, CVSS 7.5). | Alta | Crítico | Sustituir f-strings SQL por consultas parametrizadas (`:t`), añadir test de regresión de seguridad y validar en CI con Semgrep/SonarQube. |
| **R-2** | **Regresiones funcionales al refactorizar** el monolito `servicio_citas.py` sin red de pruebas previa. | Alta | Alto | Ejecutar batería de pruebas de caracterización antes de mover código y migrar incrementalmente hacia arquitectura hexagonal. |
| **R-3** | **Pruebas intermitentes (*flaky tests*)** por acoplamiento directo a `datetime.now()` en reglas de 24 h y fechas pasadas. | Media | Alto | Extraer puerto `Reloj` en `dominio` e inyectar un `RelojFijo` determinista en todas las pruebas unitarias. |
| **R-4** | **Pérdida de conocimiento técnico (*Bus Factor* = 1)** tras concentrarse el 80 % de cambios en una persona. | Media | Alto | Documentar reglas en `dominio`, exigir revisiones cruzadas de PR mediante `CODEOWNERS` y mantener `PLAN-ACS.md` actualizado. |
| **R-5** | **Degradación arquitectónica progresiva** (volver a mezclar SQL o SMTP dentro de la lógica de negocio). | Media | Medio | Blindar las fronteras de paquetes con `import-linter` en las puertas **G0** (local) y **G1** (CI). |

---

## 14. Mejora continua y revisión · Lab 2

- **Frecuencia de revisión:** Este Plan de ACS se revisa al cierre de cada hito o laboratorio del proyecto (v0.1 en Lab 2, continuando en Labs 3, 4 y 5), tras cualquier incidente de seguridad de severidad Alta o Crítica, o cuando se incorpore una nueva tecnología o requisito normativo.
- **Proceso de actualización y aprobación:** Cualquier modificación sobre `docs/quality/PLAN-ACS.md` debe proponerse mediante Pull Request en una rama dedicada (`docs/plan-acs-vX.Y`), verificarse en CI y aprobarse por los `CODEOWNERS` del repositorio, incrementando el número de versión y registrando el resumen de cambios en la tabla inicial del documento.
- **Trazabilidad:** El historial completo de revisiones, discusiones de PR y evidencias de cumplimiento de puertas queda almacenado de forma inmutable en el historial de Git y en `docs/evidencias/`.

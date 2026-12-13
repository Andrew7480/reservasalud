# ADR-0002: Automatización de contratos arquitectónicos con `import-linter`

- **Estado:** aceptada
- **Fecha:** 2026-12-13
- **Decisores:** Equipo de arquitectura y desarrollo

## Contexto
En la [ADR-0001](0001-puertos-y-adaptadores.md) se adoptó una arquitectura hexagonal (Puertos y Adaptadores) para `citas-api` con el objetivo de aislar el dominio (`dominio`) y los casos de uso (`aplicacion`) de los detalles tecnológicos (`FastAPI`, `SQLAlchemy`, `smtplib` y el reloj del sistema).

Sin embargo, una regla arquitectónica documentada únicamente en prosa tiende a erosionarse con el tiempo (*architectural drift*):
- **Riesgo de acoplamiento transitivo silencioso:** Como se verificó en la prueba de fuego (evidencia **E11a**), basta con importar `smtplib` o `sqlalchemy` dentro de `dominio/modelos.py` para romper automáticamente tanto la pureza del dominio como el aislamiento de `aplicacion` de forma transitiva (`aplicacion.citas -> dominio.modelos -> smtplib/sqlalchemy`), sin haber tocado ni una sola línea de los casos de uso.
- **Pérdida de capacidad para ser probado sin infraestructura:** Si se filtra una dependencia tecnológica hacia el interior del hexágono, las pruebas unitarias en memoria dejan de ejecutarse de forma aislada y determinista en milisegundos (evidencia **E10b**), degradando la pirámide de pruebas hacia tests lentos dependientes de Docker.

## Opciones consideradas
1. **Contratos declarativos con `import-linter` en `pyproject.toml` (G0 y G1):** Definir el grafo de módulos en `[tool.importlinter]` con tres contratos automáticos (`layers` para la jerarquía `api > adaptadores > aplicacion > dominio`, y dos contratos `forbidden` que prohíben a `dominio` y `aplicacion` importar tecnología o adaptadores) ejecutados en local (`pre-commit` / G0) y en integración continua (`CI` / G1).
2. **Prueba unitaria personalizada con el módulo `ast` de Python:** Escribir un script o test de `pytest` propio que recorra los árboles sintácticos de `src/citas_api/dominio/` buscando sentencias `import` y `from ... import`.
3. **Revisión manual en Pull Requests:** Confiar en que los revisores detecten importaciones indebidas leyendo los *diffs* de cada PR, apoyándose únicamente en el texto de la ADR-0001.

## Decisión
Elegimos la **Opción 1 (Contratos declarativos con `import-linter` en `pyproject.toml`)** porque:
- Construye el grafo completo de dependencias del paquete `citas_api` y detecta en segundos tanto importaciones directas como **dependencias transitivas** (evidencia **E11b**: `Contracts: 3 kept, 0 broken`).
- Evita mantener código propio de análisis sintáctico (`ast`) para resolver alias, importaciones relativas o submódulos anidados, delegando esa responsabilidad en una herramienta estándar declarativa del ecosistema Python.
- Convierte la ADR-0001 en una prueba automática ejecutable en local (G0) y en CI (G1), bloqueando cualquier regresión arquitectónica antes de llegar a `main`.

## Consecuencias
- **Positivas:**
  - Detección automática e inmediata (< 2 s) de cualquier violación de fronteras entre capas, incluso cuando se produce de forma indirecta o transitiva.
  - Garantía continua de que el dominio y la aplicación permanecen desacoplados de la infraestructura, preservando la ejecución rápida y determinista de las pruebas unitarias (1,2 ms/prueba).
  - Contratos legibles y versionados junto al código en `pyproject.toml`, cumpliendo los requisitos de arquitectura y calidad del Plan de ACS.
- **Negativas (lo que aceptamos pagar):**
  - Añadir una dependencia de desarrollo adicional (`import-linter`) y mantener actualizada la lista de módulos prohibidos en `pyproject.toml` si se incorporan nuevas librerías de infraestructura al proyecto.
  - Riesgo aceptado de que algún colaborador añada excepciones con `ignore_imports` para silenciar un contrato roto sin justificarlo, o de que se introduzcan importaciones dinámicas (`importlib`) no visibles al análisis estático; se mitiga exigiendo revisión del *code owner* (G3) ante cualquier cambio en `[tool.importlinter]`.
- **Cómo sabremos si nos equivocamos (indicador y umbral):**
  - Si durante un trimestre es necesario añadir más de 2 excepciones en `ignore_imports` para poder implementar casos de uso legítimos, o si el análisis de `lint-imports` supera los 10 segundos en los ganchos locales (`pre-commit`), revisaremos la granularidad de los paquetes o la configuración de los contratos.

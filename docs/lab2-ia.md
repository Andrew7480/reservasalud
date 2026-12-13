He leído la política de uso de IA de la asignatura.

# Declaración de uso de IA · Lab 2 · E008

## Entrada 1

- **Herramienta:** Gemini (IDE Agent)
- **Prompt (literal, copiado tal cual):** Actúa como revisor senior de código Python. Revisa este archivo como si fuera un Pull Request servicio_citas.py. Para cada problema indica: línea, principio o regla que incumple, gravedad (alta, media, baja) y una propuesta concreta de cambio. Incluye diseño (SOLID), seguridad, pruebas y estilo.
- **Código recibido (el fragmento, o la ruta del archivo donde está):** no aplica
- **Dónde lo usé (parte, archivo o pregunta):** Parte C (Diagnóstico de mantenibilidad y Code Review de `src/citas_api/servicio_citas.py`).
- **Propósito (para qué lo necesitaba):** Para realizar una revisión estática y arquitectónica detallada del archivo `servicio_citas.py`, identificando fallos de principios SOLID, acoplamiento al reloj, vulnerabilidades/concurrencia, optimización SQL y estilo.
- **Qué hace (con mis palabras; línea a línea si es corto):** Genera un informe estructurado de revisión de código clasificando los defectos de `servicio_citas.py` por gravedad (Alta, Media, Baja). Identifica el incumplimiento de SRP al actuar como clase Dios, la falta de Inversión de Dependencias (DIP) y acoplamiento a `datetime.now()`, el bug de solapamiento en `reservar`, la mezcla de `HTTPException` en el servicio y el problema N+1 en `historial`, ofreciendo propuestas de refactorización hacia arquitectura hexagonal.
- **Evidencia de ejecución:** docs/evidencias/lab2/E8_revision-ia.md

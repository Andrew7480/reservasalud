# ADR-0003: Eliminación de la dependencia no utilizada `python-multipart`

- **Estado:** aceptada
- **Fecha:** 2026-12-13
- **Decisores:** Equipo de arquitectura y desarrollo

## Contexto
Al activar el gate **G1 · SCA (Trivy)** en el pipeline de integración continua (`calidad.yml`), Trivy bloqueó el Pull Request al detectar 4 vulnerabilidades de severidad `HIGH` con parche disponible en `python-multipart==0.0.17` (evidencia **E13a**):
- `CVE-2024-53981` (DoS por deformación de cuerpo multipart, corregida en `0.0.18`).
- `CVE-2026-24486` (escritura arbitraria de archivos, corregida en `0.0.22`).
- `CVE-2026-42561` (denegación de servicio, corregida en `0.0.27`).
- `CVE-2026-53539` (denegación de servicio, corregida en `0.0.30`).

Al auditar el código fuente (`grep -rn "multipart\|Form(\|UploadFile" src/`) y el árbol de dependencias (`pip show python-multipart`), se comprobó que `citas-api` únicamente expone endpoints JSON y **ningún módulo ni paquete transitivo utiliza `python-multipart`**.

## Opciones consideradas
1. **Eliminar `python-multipart` de `requirements.in` y regenerar `requirements.txt`:** Quitar la dependencia directa no utilizada, recompilar el archivo de bloqueo con `pip-compile --strip-extras` y verificar el entorno limpio con `pytest`.
2. **Actualizar `python-multipart` a la versión `>= 0.0.30`:** Subir la versión en `requirements.in` (como propone automáticamente el PR de Dependabot) para mitigar las 4 CVEs conocidas.
3. **Aceptar el riesgo temporalmente en `.trivyignore`:** Documentar una excepción de seguridad argumentando que el código no expone formularios multipart, manteniendo `0.0.17` instalada.

## Decisión
Elegimos la **Opción 1 (Eliminar `python-multipart` y regenerar el lockfile)** porque:
- Una dependencia innecesaria aporta superficie de ataque y carga de mantenimiento sin aportar ningún valor funcional al servicio.
- Elimina de raíz las 4 vulnerabilidades actuales y evita futuras CVEs en ese paquete, cumpliendo el principio de mínima superficie de exposición y las políticas de seguridad del Plan de ACS (§8).

## Consecuencias
- **Positivas:**
  - El gate **G1 · SCA (Trivy)** pasa a verde con `0` vulnerabilidades altas o críticas (evidencia **E13b**).
  - Se reducen las dependencias instaladas en la imagen y las alertas abiertas de Dependabot se cierran automáticamente al fusionar el cambio en `main`.
- **Negativas (lo que aceptamos pagar):**
  - Si en el futuro el servicio necesita admitir subida de archivos (`UploadFile`) o formularios HTML (`Form()`), habrá que volver a incorporar `python-multipart` explícitamente en `requirements.in` con su versión segura vigente.
- **Cómo sabremos si nos equivocamos (indicador y umbral):**
  - Si cualquier prueba de integración o endpoint futuro lanza `RuntimeError: Form data requires "python-multipart" to be installed`, revisaremos el requisito funcional y añadiremos la dependencia actualizada pasando por G1.

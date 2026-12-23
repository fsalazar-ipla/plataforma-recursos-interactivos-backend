---
name: nuevo-modulo
description: Crea un módulo de negocio en app/ con la estructura del monolito modular (router, servicio, repositorio, PynamoDB y pruebas). Usar cuando se pida crear, agregar o generar un módulo, o persistir una entidad nueva.
---

# Nuevo módulo

`app/resources/` es la referencia: léelo completo antes de escribir y sigue sus
convenciones. Las reglas de arquitectura están en `CLAUDE.md`.

## 1. Definir

Antes de crear archivos necesitas saber:

- Nombre del módulo, en inglés y plural (`courses`), y qué entidad maneja.
- Campos de la entidad y cuáles son obligatorios.
- Patrones de acceso: cada consulta que debe responder y en qué orden.
- Si guarda datos personales y para qué se necesitan.

Pregunta en una sola tanda lo que no se deduzca de la petición. Si el módulo no
guarda datos, omite `models.py`, `repository.py`, `dynamodb.py` y lo que no use.

## 2. Diseñar la tabla

Muestra al usuario una tabla "patrón de acceso → clave o índice" y espera su visto
bueno: cambiar las claves con datos ya guardados obliga a migrar la tabla.

## 3. Crear

1. Los archivos de `app/<modulo>/`, en este orden: `models.py`, `repository.py`,
   `service.py`, `dynamodb.py`, `dependencies.py`, `schemas.py`, `router.py`,
   `__init__.py`.
2. El router en `main.py`.
3. El modelo PynamoDB en `MODELS` de `scripts/create_local_tables.py` y en la
   creación de tablas de `tests/conftest.py`.
4. `tests/test_<modulo>.py`: caso correcto, no encontrado, entrada inválida y,
   si hay listados, la paginación completa.

## 4. Verificar

Ejecuta todas las comprobaciones de `CLAUDE.md` y corrige lo que falle.

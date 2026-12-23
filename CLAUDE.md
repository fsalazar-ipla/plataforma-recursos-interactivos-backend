# Plataforma de recursos interactivos: backend

API en FastAPI (Python 3.11) con arquitectura de monolito modular: un solo
despliegue, dividido en módulos de negocio independientes.

## Comandos

- Instalar: `python -m venv venv`, activar el entorno y `pip install -r requirements-dev.txt`
- Base de datos local, sin Docker ni AWS: copiar `.env.example` como `.env`, dejar
  corriendo `moto_server -p 8001` y ejecutar `python -m scripts.create_local_tables`.
  Los datos se pierden al cerrar el servidor.
- Ejecutar: `fastapi dev main.py`

Comprobaciones (la CI ejecuta las mismas en cada PR):

```
ruff check .
ruff format --check .
python scripts/check_architecture.py
python scripts/check_personal_data.py
pytest
```

Las dependencias se declaran en `requirements.in` y `requirements-dev.in`. Los
`.txt` se generan, en este orden; no los edites a mano:

```
uv pip compile requirements.in -o requirements.txt --universal --python-version 3.11
uv pip compile requirements-dev.in -o requirements-dev.txt --universal --python-version 3.11
```

## Git: requiere consentimiento

- No ejecutes nada que modifique git o GitHub (crear ramas, `add`, `commit`,
  `push`, `merge`, abrir o editar un PR...) sin que el usuario lo apruebe para
  esa acción concreta. Aprobar un commit no aprueba el push.
- Consultar (`status`, `diff`, `log`) es libre.
- Se trabaja siempre en ramas: `feat/...`, `fix/...`, `docs/...`, `chore/...`.
- A `main` solo se llega por PR; nunca con commit o push directo.
- Mensajes con el formato que ya usa el repo: `feat(users): agrega ...`.

Un hook (`.claude/hooks/git_guard.py`) refuerza estas reglas. Si bloquea algo,
no busques otra forma de ejecutarlo: explícaselo al usuario.

## Arquitectura

`main.py` crea la aplicación y registra los routers. Cada módulo es una carpeta
de `app/`, con los archivos que necesite de esta lista. `app/resources/` es el
ejemplo de referencia; para crear otro, usa la skill `nuevo-modulo`.

| Archivo           | Responsabilidad                                                      |
| ----------------- | -------------------------------------------------------------------- |
| `__init__.py`     | API pública: lo único que otros módulos pueden importar              |
| `router.py`       | Endpoints HTTP; sin lógica de negocio                                |
| `schemas.py`      | Modelos Pydantic de entrada y salida HTTP                            |
| `service.py`      | Lógica de negocio; recibe el repositorio por parámetro               |
| `models.py`       | Entidades de dominio, sin dependencias de la base de datos           |
| `repository.py`   | Interfaz del repositorio (`typing.Protocol`), en términos de dominio |
| `dynamodb.py`     | Modelos PynamoDB e implementación del repositorio                    |
| `dependencies.py` | Conecta la implementación con el servicio (`Depends` de FastAPI)     |

`app/shared/` queda para lo que usen al menos dos módulos (configuración,
errores, conexión). No contiene lógica de negocio.

Reglas que valida `scripts/check_architecture.py`:

1. Un módulo solo usa de otro lo que exporta su `__init__.py`.
2. `app/shared` no depende de ningún módulo.
3. PynamoDB y boto3 solo se importan en archivos `dynamodb.py`.
4. Dentro de un módulo, solo `dependencies.py` importa `dynamodb.py`.

Y una que el script no puede ver: un módulo no lee ni escribe las tablas de otro;
le pide los datos a través de su API pública.

## Base de datos

Hoy es DynamoDB, con PynamoDB como ORM. Puede cambiar en el futuro, y un ORM por
sí solo no lo resuelve porque PynamoDB solo funciona con DynamoDB. Lo que permite
el cambio es la interfaz de `repository.py`: migrar debe consistir en escribir
otra implementación y cambiar `dependencies.py`, sin tocar servicios ni routers.

- El repositorio recibe y devuelve entidades de `models.py`, nunca modelos de
  PynamoDB, claves `PK`/`SK`, índices ni `last_evaluated_key`. Para paginar, usa
  un cursor opaco (`str | None`).
- Los errores de PynamoDB se traducen a errores de dominio dentro de `dynamodb.py`.
- Define los patrones de acceso antes que la tabla y nombra los métodos según
  ellos (`list_by_course`). No uses `scan` para atender peticiones.
- PynamoDB es síncrono: los endpoints que lo usan se declaran con `def`, no con
  `async def`, para no bloquear el servidor.

## Datos personales

El repositorio es público. No escribas datos reales de estudiantes, docentes ni
colaboradores (nombres, RUT, correos, teléfonos, notas) en código, pruebas,
documentación, commits o PR.

- En pruebas y ejemplos usa datos ficticios y correos `@example.com`.
- No registres datos personales en logs ni en mensajes de error; usa el id interno.
- Los secretos van en `.env`, que git ignora. En `.env.example` solo van nombres
  de variables y valores sin riesgo.

Un hook revisa cada archivo que Claude escribe con sus herramientas de edición y
la CI revisa el repo completo. Detectan RUT, correos y teléfonos, pero no nombres.

## Antes de terminar una tarea

Ejecuta todas las comprobaciones y resume los cambios. Deja los archivos
sin commit y pregunta si el usuario quiere crear la rama, el commit o el PR.

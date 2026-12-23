from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.resources.router import router as resources_router
from app.shared.errors import DatabaseUnavailable, InvalidCursor
from app.users.router import router as users_router

app = FastAPI()

app.include_router(users_router)
app.include_router(resources_router)


@app.exception_handler(DatabaseUnavailable)
def database_unavailable(request: Request, error: DatabaseUnavailable) -> JSONResponse:
    return JSONResponse({"detail": "Servicio no disponible, intenta más tarde"}, 503)


@app.exception_handler(InvalidCursor)
def invalid_cursor(request: Request, error: InvalidCursor) -> JSONResponse:
    return JSONResponse({"detail": "Cursor de paginación no válido"}, 400)

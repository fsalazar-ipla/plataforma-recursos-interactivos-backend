from fastapi import APIRouter

router = APIRouter(prefix="/users", tags=["users"])


@router.get("")
def say_hello() -> dict[str, str]:
    return {"message": "Hola desde el modulo user"}

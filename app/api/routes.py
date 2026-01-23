from fastapi import APIRouter

from app.models import (
    AccessRequest,
    AuthLogin,
    AuthRecover,
    AuthRegister,
    OrderCreate,
    SearchMatchRequest,
    SearchParseRequest,
)

router = APIRouter()


@router.post("/auth/register")
async def register(_: AuthRegister) -> dict:
    return {"status": "ok"}


@router.post("/auth/login")
async def login(_: AuthLogin) -> dict:
    return {"token": "placeholder"}


@router.post("/auth/recover")
async def recover(_: AuthRecover) -> dict:
    return {"message": "SMS отправлено"}


@router.post("/auth/request-access")
async def request_access(_: AccessRequest) -> dict:
    return {"status": "pending"}


@router.post("/search/parse")
async def search_parse(_: SearchParseRequest) -> dict:
    return {"items": []}


@router.post("/search/match")
async def search_match(_: SearchMatchRequest) -> dict:
    return {"matches": []}


@router.post("/orders")
async def create_order(_: OrderCreate) -> dict:
    return {"order_id": "placeholder"}

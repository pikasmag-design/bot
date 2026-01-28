from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AccessRequest, AccessRequestStatus, Organization, OrgMember, OrgMemberRole, OrgMemberStatus, User
from app.db.session import get_session
from app.models import (
    AccessRequest as AccessRequestSchema,
    AuthLogin,
    AuthRecover,
    AuthRegister,
    OrderCreate,
    SearchMatchRequest,
    SearchParseRequest,
)
from app.services.auth import hash_password, normalize_phone, verify_password
from app.services.search import match_products, parse_query

router = APIRouter()


@router.post("/auth/register")
async def register(payload: AuthRegister, session: AsyncSession = Depends(get_session)) -> dict:
    phone = normalize_phone(payload.phone)
    existing = await session.execute(select(User).where(User.phone == phone))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Phone already registered")
    user = User(
        full_name=payload.full_name,
        phone=phone,
        email=payload.email,
        password_hash=hash_password(payload.password),
        is_admin=False,
        is_manager=False,
    )
    session.add(user)
    await session.flush()
    organization = Organization(
        name=payload.organization_name,
        is_private_person=payload.is_private,
        owner_user_id=user.id,
        delivery_address=payload.delivery_address,
        working_hours=payload.work_time,
        is_24_7=payload.work_time.lower().startswith("круг"),
    )
    session.add(organization)
    await session.flush()
    session.add(OrgMember(org_id=organization.id, user_id=user.id, role=OrgMemberRole.owner, status=OrgMemberStatus.active))
    await session.commit()
    return {"user_id": str(user.id), "org_id": str(organization.id)}


@router.post("/auth/login")
async def login(payload: AuthLogin, session: AsyncSession = Depends(get_session)) -> dict:
    phone = normalize_phone(payload.phone)
    user = await session.execute(select(User).where(User.phone == phone))
    user_obj = user.scalar_one_or_none()
    if not user_obj or not verify_password(payload.password, user_obj.password_hash):
        raise HTTPException(status_code=400, detail="Invalid credentials")
    return {"token": "placeholder"}


@router.post("/auth/recover")
async def recover(_: AuthRecover) -> dict:
    return {"message": "SMS отправлено"}


@router.post("/auth/request-access")
async def request_access(
    payload: AccessRequestSchema, session: AsyncSession = Depends(get_session)
) -> dict:
    request = AccessRequest(
        phone_target=normalize_phone(payload.owner_phone),
        status=AccessRequestStatus.pending,
    )
    session.add(request)
    await session.commit()
    return {"request_id": str(request.id), "status": request.status.value}


@router.post("/search/parse")
async def search_parse(payload: SearchParseRequest) -> dict:
    return {"items": parse_query(payload.text)}


@router.post("/search/match")
async def search_match(
    payload: SearchMatchRequest, session: AsyncSession = Depends(get_session)
) -> dict:
    return {"matches": await match_products(session, [item.model_dump() for item in payload.items])}


@router.post("/orders")
async def create_order(_: OrderCreate) -> dict:
    return {"order_id": "placeholder"}

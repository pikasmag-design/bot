from __future__ import annotations

import datetime as dt

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.config import ADMIN_PHONE, MANAGER_PHONE
from app.db.models import OrgMember, OrgMemberRole, OrgMemberStatus, Organization, User
from app.services.auth import normalize_phone


async def get_user_by_telegram(session: AsyncSession, telegram_id: int) -> User | None:
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    return result.scalar_one_or_none()


async def get_user_by_phone(session: AsyncSession, phone: str) -> User | None:
    result = await session.execute(select(User).where(User.phone == phone))
    return result.scalar_one_or_none()


async def attach_user_to_organization(
    session: AsyncSession,
    organization: Organization,
    user: User,
    role: OrgMemberRole,
    status: OrgMemberStatus,
) -> OrgMember:
    member = OrgMember(org_id=organization.id, user_id=user.id, role=role, status=status)
    session.add(member)
    await session.flush()
    return member


def resolve_role_flags(phone: str) -> dict[str, bool]:
    normalized = normalize_phone(phone)
    return {
        "is_admin": normalized == normalize_phone(ADMIN_PHONE),
        "is_manager": normalized == normalize_phone(MANAGER_PHONE),
    }


def utcnow() -> dt.datetime:
    return dt.datetime.utcnow()

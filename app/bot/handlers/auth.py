from __future__ import annotations

import re

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards import auth_keyboard, main_menu_keyboard
from app.bot.states import AccessRequestStates, LoginStates, RegistrationStates
from app.bot.utils import (
    attach_user_to_organization,
    get_user_by_phone,
    get_user_by_telegram,
    resolve_role_flags,
    utcnow,
)
from app.db.models import AccessRequest, AccessRequestStatus, Organization, OrgMemberRole, OrgMemberStatus, User
from app.services.auth import hash_password, normalize_phone, verify_password

router = Router()

PHONE_RE = re.compile(r"^\+?\d{10,15}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@router.message(CommandStart())
async def start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await state.clear()
    user = await get_user_by_telegram(session, message.from_user.id)
    if user:
        await message.answer(
            "Отправьте название, список на заявку или фото.",
            reply_markup=main_menu_keyboard(),
        )
        return
    await message.answer(
        "Добро пожаловать в Партнер-м. Здесь вы сможете оформить заказ и провести необходимые операции с заказом, оплатой и отгрузкой.",
        reply_markup=auth_keyboard(),
    )


@router.message(F.text == "Регистрация")
async def register_entry(message: Message, state: FSMContext) -> None:
    await state.set_state(RegistrationStates.full_name)
    await message.answer("Введите ФИО:")


@router.message(RegistrationStates.full_name)
async def register_full_name(message: Message, state: FSMContext) -> None:
    await state.update_data(full_name=message.text.strip())
    await state.set_state(RegistrationStates.organization_name)
    await message.answer("Введите название организации или напишите 'Частное лицо':")


@router.message(RegistrationStates.organization_name)
async def register_org(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    await state.update_data(
        organization_name=None if text.lower().startswith("част") else text,
        is_private=text.lower().startswith("част"),
    )
    await state.set_state(RegistrationStates.phone)
    await message.answer("Введите номер телефона (формат +79990001122):")


@router.message(RegistrationStates.phone)
async def register_phone(message: Message, state: FSMContext) -> None:
    phone = normalize_phone(message.text)
    if not PHONE_RE.match(phone):
        await message.answer("Неверный формат телефона. Попробуйте ещё раз:")
        return
    await state.update_data(phone=phone)
    await state.set_state(RegistrationStates.delivery_address)
    await message.answer("Введите адрес доставки:")


@router.message(RegistrationStates.delivery_address)
async def register_address(message: Message, state: FSMContext) -> None:
    await state.update_data(delivery_address=message.text.strip())
    await state.set_state(RegistrationStates.working_hours)
    await message.answer("Введите время работы (например 09:00-18:00) или напишите 'Круглосуточно':")


@router.message(RegistrationStates.working_hours)
async def register_working_hours(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    await state.update_data(working_hours=text, is_24_7=text.lower().startswith("круг"))
    await state.set_state(RegistrationStates.email)
    await message.answer("Введите email:")


@router.message(RegistrationStates.email)
async def register_email(message: Message, state: FSMContext) -> None:
    email = message.text.strip()
    if email and not EMAIL_RE.match(email):
        await message.answer("Неверный формат email. Попробуйте ещё раз:")
        return
    await state.update_data(email=email)
    await state.set_state(RegistrationStates.password)
    await message.answer("Введите пароль:")


@router.message(RegistrationStates.password)
async def register_password(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    phone = data["phone"]
    existing = await get_user_by_phone(session, phone)
    if existing:
        await message.answer("Пользователь с этим номером уже существует. Используйте вход.")
        await state.clear()
        return
    flags = resolve_role_flags(phone)
    user = User(
        telegram_id=message.from_user.id,
        full_name=data["full_name"],
        phone=phone,
        email=data.get("email"),
        password_hash=hash_password(message.text.strip()),
        is_admin=flags["is_admin"],
        is_manager=flags["is_manager"],
        created_at=utcnow(),
        last_login_at=utcnow(),
    )
    session.add(user)
    await session.flush()
    organization = Organization(
        name=data.get("organization_name"),
        is_private_person=data.get("is_private", False),
        owner_user_id=user.id,
        delivery_address=data.get("delivery_address"),
        working_hours=data.get("working_hours"),
        is_24_7=data.get("is_24_7", False),
    )
    session.add(organization)
    await session.flush()
    await attach_user_to_organization(session, organization, user, OrgMemberRole.owner, OrgMemberStatus.active)
    await session.commit()
    await state.clear()
    await message.answer("Регистрация завершена. Добро пожаловать!", reply_markup=main_menu_keyboard())


@router.message(F.text == "Вход")
async def login_entry(message: Message, state: FSMContext) -> None:
    await state.set_state(LoginStates.phone)
    await message.answer("Введите номер телефона:")


@router.message(LoginStates.phone)
async def login_phone(message: Message, state: FSMContext) -> None:
    phone = normalize_phone(message.text)
    if not PHONE_RE.match(phone):
        await message.answer("Неверный формат телефона. Попробуйте ещё раз:")
        return
    await state.update_data(phone=phone)
    await state.set_state(LoginStates.password)
    await message.answer("Введите пароль:")


@router.message(LoginStates.password)
async def login_password(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    user = await get_user_by_phone(session, data["phone"])
    if not user or not verify_password(message.text.strip(), user.password_hash):
        await message.answer("Неверный телефон или пароль.")
        await state.clear()
        return
    user.telegram_id = message.from_user.id
    user.last_login_at = utcnow()
    await session.commit()
    await state.clear()
    await message.answer("Вход выполнен.", reply_markup=main_menu_keyboard())


@router.message(F.text == "Восстановить данные")
async def recover(message: Message) -> None:
    await message.answer("СМС отправлено")


@router.message(F.text == "Запросить доступ")
async def access_request_entry(message: Message, state: FSMContext) -> None:
    await state.set_state(AccessRequestStates.owner_phone)
    await message.answer("Введите телефон владельца организации:")


@router.message(AccessRequestStates.owner_phone)
async def access_request_submit(message: Message, state: FSMContext, session: AsyncSession) -> None:
    phone = normalize_phone(message.text)
    owner = await get_user_by_phone(session, phone)
    requester = await get_user_by_telegram(session, message.from_user.id)
    request = AccessRequest(
        from_user_id=requester.id if requester else None,
        to_owner_user_id=owner.id if owner else None,
        org_id=None,
        phone_target=phone,
        status=AccessRequestStatus.pending,
        created_at=utcnow(),
    )
    session.add(request)
    await session.commit()
    await state.clear()
    if owner and owner.telegram_id:
        from app.bot.keyboards import access_request_keyboard

        await message.bot.send_message(
            owner.telegram_id,
            f"Новый запрос доступа от {message.from_user.full_name or message.from_user.username}",
            reply_markup=access_request_keyboard(str(request.id)),
        )
    await message.answer("Запрос отправлен владельцу организации.")
@router.callback_query(F.data.startswith("access_"))
async def handle_access_decision(callback: CallbackQuery, session: AsyncSession) -> None:
    action, request_id = callback.data.split(":", 1)
    request = await session.get(AccessRequest, request_id)
    if not request:
        await callback.answer("Запрос не найден")
        return
    approved = action == "access_approve"
    request.status = AccessRequestStatus.approved if approved else AccessRequestStatus.rejected
    request.resolved_at = utcnow()
    if approved and request.from_user_id and request.to_owner_user_id:
        org_result = await session.execute(
            select(Organization).where(Organization.owner_user_id == request.to_owner_user_id)
        )
        organization = org_result.scalar_one_or_none()
        if organization:
            member_user = await session.get(User, request.from_user_id)
            if member_user:
                await attach_user_to_organization(
                    session, organization, member_user, OrgMemberRole.member, OrgMemberStatus.active
                )
    await session.commit()
    await callback.answer("Готово")
    await callback.message.edit_text("Запрос обработан.")

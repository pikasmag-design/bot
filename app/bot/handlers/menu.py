from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.config import MANAGER_PHONE
from app.bot.keyboards import confirmation_keyboard, main_menu_keyboard
from app.bot.states import SearchStates
from app.bot.utils import get_user_by_phone, get_user_by_telegram
from app.db.models import Organization, OrgMember, Order, Thread, UnreadCounter
from app.services.auth import normalize_phone
from app.services.search import match_products, parse_query

router = Router()


@router.message(F.text == "Аккаунт")
async def account(message: Message, session: AsyncSession) -> None:
    user = await get_user_by_telegram(session, message.from_user.id)
    if not user:
        await message.answer("Сначала войдите или зарегистрируйтесь.")
        return
    await message.answer(f"Ваш аккаунт: {user.full_name}\nТелефон: {user.phone}")


@router.message(F.text == "Баланс")
async def balance(message: Message) -> None:
    await message.answer("Раздел баланса в разработке. Скоро покажем задолженность и начисления.")


@router.message(F.text == "Заказы")
async def orders(message: Message, session: AsyncSession) -> None:
    user = await get_user_by_telegram(session, message.from_user.id)
    if not user:
        await message.answer("Сначала войдите или зарегистрируйтесь.")
        return
    org_result = await session.execute(
        select(Organization)
        .join(OrgMember, OrgMember.org_id == Organization.id)
        .where(OrgMember.user_id == user.id)
    )
    organization = org_result.scalar_one_or_none()
    if not organization:
        await message.answer("Организация не найдена.")
        return
    order_count = await session.scalar(
        select(func.count()).select_from(Order).where(Order.org_id == organization.id)
    )
    await message.answer(f"Всего заказов: {order_count}")


@router.message(F.text == "Мои вопросы")
async def questions(message: Message, session: AsyncSession) -> None:
    user = await get_user_by_telegram(session, message.from_user.id)
    if not user:
        await message.answer("Сначала войдите или зарегистрируйтесь.")
        return
    org_result = await session.execute(
        select(Organization)
        .join(OrgMember, OrgMember.org_id == Organization.id)
        .where(OrgMember.user_id == user.id)
    )
    organization = org_result.scalar_one_or_none()
    if not organization:
        await message.answer("Организация не найдена.")
        return
    threads = await session.execute(
        select(Thread, UnreadCounter.unread_count)
        .join(UnreadCounter, UnreadCounter.thread_id == Thread.id, isouter=True)
        .where(Thread.org_id == organization.id)
        .where((UnreadCounter.user_id == user.id) | (UnreadCounter.user_id.is_(None)))
    )
    thread_list = threads.all()
    if not thread_list:
        await message.answer("У вас пока нет вопросов.")
        return
    response_lines = []
    for thread, unread in thread_list:
        suffix = f" ({unread})" if unread else ""
        response_lines.append(f"{thread.title}{suffix}")
    response = "\n".join(response_lines)
    await message.answer(f"Ваши вопросы:\n{response}")


@router.message(F.text == "Каталог")
async def catalog(message: Message) -> None:
    await message.answer("Каталог скоро будет доступен в виде плиток.")


@router.message()
async def handle_search_request(message: Message, state: FSMContext, session: AsyncSession) -> None:
    user = await get_user_by_telegram(session, message.from_user.id)
    if not user:
        await message.answer("Сначала войдите или зарегистрируйтесь.")
        return
    manager_phone = normalize_phone(MANAGER_PHONE)
    manager = await get_user_by_phone(session, manager_phone)
    if manager and manager.telegram_id:
        await message.bot.send_message(
            manager.telegram_id,
            f"Новая заявка от {user.full_name} ({user.phone}).",
        )
    await message.answer("Принял, подбираю позиции…")
    items = parse_query(message.text)
    matches = await match_products(session, items)
    summary_lines = []
    for index, item in enumerate(matches, start=1):
        candidate = item["candidates"][0] if item["candidates"] else None
        label = f"#{index} {item['raw']} x{item['qty']}"
        if candidate:
            label += f" → {candidate['product_id']} ({candidate['score']})"
        else:
            label += " → требуется подтверждение менеджера"
        summary_lines.append(label)
    await state.update_data(matches=matches)
    await state.set_state(SearchStates.pending_confirmation)
    await message.answer("\n".join(summary_lines), reply_markup=confirmation_keyboard())

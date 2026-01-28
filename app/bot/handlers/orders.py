from __future__ import annotations

import datetime as dt
import uuid

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards import main_menu_keyboard
from app.bot.states import SearchStates
from app.bot.utils import get_user_by_telegram
from app.db.models import Organization, OrgMember, Order, OrderItem, OrderStatus

router = Router()


@router.callback_query(F.data == "confirm_order")
async def confirm_order(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    matches = data.get("matches", [])
    user = await get_user_by_telegram(session, callback.from_user.id)
    if not user:
        await callback.answer("Сначала войдите")
        return
    org_result = await session.execute(
        select(Organization)
        .join(OrgMember, OrgMember.org_id == Organization.id)
        .where(OrgMember.user_id == user.id)
    )
    organization = org_result.scalar_one_or_none()
    if not organization:
        await callback.answer("Организация не найдена")
        return
    order = Order(
        org_id=organization.id,
        created_by_user_id=user.id,
        status=OrderStatus.pending_manager,
        created_at=dt.datetime.utcnow(),
    )
    session.add(order)
    await session.flush()
    for item in matches:
        candidates = item.get("candidates", [])
        if not candidates:
            continue
        product_id = uuid.UUID(candidates[0]["product_id"])
        order_item = OrderItem(order_id=order.id, product_id=product_id, qty=item["qty"])
        session.add(order_item)
    await session.commit()
    await state.clear()
    await callback.message.edit_text("Заказ создан и передан менеджеру.")
    await callback.message.answer("Возвращаю в главное меню.", reply_markup=main_menu_keyboard())


@router.callback_query(F.data == "wait_manager")
async def wait_manager(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("Хорошо, менеджер свяжется с вами.")


@router.callback_query(F.data == "clarify_order")
async def clarify_order(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("Создайте вопрос по нужной позиции в разделе 'Мои вопросы'.")


@router.callback_query(F.data == "replace_item")
async def replace_item(callback: CallbackQuery) -> None:
    await callback.message.edit_text("Режим замены позиции будет доступен в следующей версии.")


@router.callback_query(F.data == "delete_request")
async def delete_request(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("Черновик заявки удалён.")

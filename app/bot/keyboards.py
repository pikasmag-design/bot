from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup


def auth_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Регистрация"), KeyboardButton(text="Вход")],
            [KeyboardButton(text="Восстановить данные")],
            [KeyboardButton(text="Запросить доступ")],
            [KeyboardButton(text="Открыть каталог")],
        ],
        resize_keyboard=True,
    )


def main_menu_keyboard(unread_questions: int = 0) -> ReplyKeyboardMarkup:
    label = "Мои вопросы" if unread_questions == 0 else f"Мои вопросы ({unread_questions})"
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Заказы"), KeyboardButton(text=label)],
            [KeyboardButton(text="Баланс"), KeyboardButton(text="Пригласить работника")],
            [KeyboardButton(text="Каталог"), KeyboardButton(text="Аккаунт")],
        ],
        resize_keyboard=True,
    )


def confirmation_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Подтвердить", callback_data="confirm_order")],
            [InlineKeyboardButton(text="Дождаться менеджера", callback_data="wait_manager")],
            [InlineKeyboardButton(text="Уточнить", callback_data="clarify_order")],
            [InlineKeyboardButton(text="Заменить позицию", callback_data="replace_item")],
            [InlineKeyboardButton(text="Удалить заявку", callback_data="delete_request")],
        ]
    )


def access_request_keyboard(request_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Одобрить", callback_data=f"access_approve:{request_id}"),
                InlineKeyboardButton(text="Отклонить", callback_data=f"access_reject:{request_id}"),
            ]
        ]
    )


def question_thread_keyboard(thread_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Закрыть вопрос", callback_data=f"thread_close:{thread_id}")],
        ]
    )

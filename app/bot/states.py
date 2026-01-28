from aiogram.fsm.state import State, StatesGroup


class RegistrationStates(StatesGroup):
    full_name = State()
    organization_name = State()
    phone = State()
    delivery_address = State()
    working_hours = State()
    email = State()
    password = State()


class LoginStates(StatesGroup):
    phone = State()
    password = State()


class AccessRequestStates(StatesGroup):
    owner_phone = State()


class QuestionStates(StatesGroup):
    thread_message = State()


class SearchStates(StatesGroup):
    pending_confirmation = State()

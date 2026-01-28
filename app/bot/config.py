import os

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_PHONE = os.getenv("ADMIN_PHONE", "89047678710")
MANAGER_PHONE = os.getenv("MANAGER_PHONE", "+7999999999")

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is not set")

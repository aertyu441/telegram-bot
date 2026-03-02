import asyncio
import aiosqlite
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ChatMemberStatus

# ====== НАСТРОЙКИ ======
TOKEN = "8226431656:AAEddEvAv8JwIEiv7-SHYPdYuxxsvvIpOME"
CHANNEL_USERNAME = "@filsms"
ADMIN_ID = 1016154074  # вставь свой Telegram ID
# ========================

bot = Bot(token=TOKEN)
dp = Dispatcher()


# ====== БАЗА ДАННЫХ ======
async def init_db():
    async with aiosqlite.connect("database.db") as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS codes (
            code TEXT PRIMARY KEY,
            title TEXT
        )
        """)
        await db.commit()


async def add_code(code, title):
    async with aiosqlite.connect("database.db") as db:
        await db.execute(
            "INSERT OR REPLACE INTO codes (code, title) VALUES (?, ?)",
            (code, title)
        )
        await db.commit()


async def get_title(code):
    async with aiosqlite.connect("database.db") as db:
        async with db.execute(
            "SELECT title FROM codes WHERE code = ?",
            (code,)
        ) as cursor:
            result = await cursor.fetchone()
            return result[0] if result else None


# ====== ПРОВЕРКА ПОДПИСКИ ======
async def check_subscription(user_id):
    try:
        member = await bot.get_chat_member(CHANNEL_USERNAME, user_id)
        return member.status in [
            ChatMemberStatus.MEMBER,
            ChatMemberStatus.ADMINISTRATOR,
            ChatMemberStatus.CREATOR
        ]
    except:
        return False


# ====== /start ======
@dp.message(lambda message: message.text == "/start")
async def start(message: types.Message):
    if not await check_subscription(message.from_user.id):
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(
                text="📢 Подписаться",
                url=f"https://t.me/{CHANNEL_USERNAME[1:]}"
            )],
            [InlineKeyboardButton(
                text="✅ Проверить подписку",
                callback_data="check_sub"
            )]
        ])

        await message.answer(
            "❗ Для доступа подпишись на канал.",
            reply_markup=keyboard
        )
    else:
        await message.answer("🎬 Введи код фильма или сериала.")


# ====== ПРОВЕРКА КНОПКОЙ ======
@dp.callback_query(lambda c: c.data == "check_sub")
async def check_sub(callback: types.CallbackQuery):
    if await check_subscription(callback.from_user.id):
        await callback.message.edit_text(
            "✅ Подписка подтверждена!\n\nТеперь введи код."
        )
    else:
        await callback.answer("❌ Ты ещё не подписан!", show_alert=True)


# ====== ОСНОВНОЙ ХЕНДЛЕР ======
@dp.message()
async def handle_all(message: types.Message):
    text = message.text.strip()

    # ----- АДМИН ПАНЕЛЬ -----
    if text == "/admin":
        if message.from_user.id == ADMIN_ID:
            await message.answer(
                "🔐 Админ панель\n\n"
                "Добавить код:\n"
                "add 1111 Название фильма"
            )
        return

    # ----- ДОБАВЛЕНИЕ КОДА -----
    if message.from_user.id == ADMIN_ID and text.startswith("add "):
        try:
            _, code, title = text.split(" ", 2)
            await add_code(code, title)
            await message.answer("✅ Код добавлен!")
        except:
            await message.answer("❌ Формат: add 1111 Название")
        return

    # ----- ПРОВЕРКА ПОДПИСКИ -----
    if not await check_subscription(message.from_user.id):
        await message.answer("❗ Сначала подпишись через /start")
        return

    # ----- ПОИСК КОДА -----
    title = await get_title(text)

    if title:
        await message.answer(f"🎥 Это: {title}")
    else:
        await message.answer("❌ Код не найден.")


# ====== ЗАПУСК ======
async def main():
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
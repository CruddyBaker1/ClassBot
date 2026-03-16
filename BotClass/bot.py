import asyncio
import json
from pathlib import Path
from typing import List
from zoneinfo import ZoneInfo
from datetime import datetime

from aiogram import Bot, Dispatcher, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.filters import Command, CommandStart
from aiogram.types import Message
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import config  # пользователь должен создать config.py на основе config_example.py


BASE_DIR = Path(__file__).parent
STUDENTS_FILE = BASE_DIR / "students.json"
STATE_FILE = BASE_DIR / "state.json"


router = Router()


def load_students() -> List[str]:
    if not STUDENTS_FILE.exists():
        raise RuntimeError(f"Файл со списком учеников не найден: {STUDENTS_FILE}")
    with STUDENTS_FILE.open("r", encoding="utf-8") as f:
        students: List[str] = json.load(f)
    if len(students) < 2:
        raise RuntimeError("В списке учеников должно быть минимум 2 человека.")
    return students


def load_state() -> int:
    if not STATE_FILE.exists():
        return 0
    with STATE_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)
    return int(data.get("current_index", 0))


def save_state(current_index: int) -> None:
    with STATE_FILE.open("w", encoding="utf-8") as f:
        json.dump({"current_index": int(current_index)}, f, ensure_ascii=False, indent=2)


def get_duty_pair(students: List[str], current_index: int) -> List[str]:
    n = len(students)
    i1 = current_index % n
    i2 = (current_index + 1) % n
    return [students[i1], students[i2]]


async def send_duty_message(bot: Bot, use_and_advance: bool) -> str:
    """
    Формирует и (опционально) сохраняет новое состояние очереди.
    Если use_and_advance=True — сдвигает очередь и сохраняет состояние.
    Возвращает текст сообщения (для повторного использования в командах).
    """
    tz = ZoneInfo(config.TIMEZONE)

    if config.SKIP_WEEKENDS:
        now = datetime.now(tz=tz)
        # weekday(): 0 = Monday, 6 = Sunday
        if now.weekday() >= 5:
            # В выходные не отправляем сообщения
            return "Сегодня выходной, дежурных нет 🙂"

    students = load_students()
    current_index = load_state()

    duty_pair = get_duty_pair(students, current_index)
    duty_text = (
        "Сегодня дежурные:\n"
        f"1. {duty_pair[0]}\n"
        f"2. {duty_pair[1]}"
    )

    if use_and_advance:
        # Сдвигаем очередь на 2 человека вперёд
        new_index = (current_index + 2) % len(students)
        save_state(new_index)

    await bot.send_message(chat_id=config.CHAT_ID, text=duty_text)
    return duty_text


async def daily_job(bot: Bot) -> None:
    await send_duty_message(bot, use_and_advance=True)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    await message.answer(
        "Привет! Я бот дежурных.\n"
        "Каждый день я буду писать в чат, кто сегодня дежурный.\n"
        "Команды:\n"
        "/today — показать, кто дежурный сегодня.\n"
        "/skip — пропустить текущий день дежурства (только для администратора).\n"
        "/force_send — принудительно отправить сегодняшнее сообщение в чат (только для администратора)."
    )


@router.message(Command("today"))
async def cmd_today(message: Message, bot: Bot) -> None:
    # Показываем, кто дежурный, не сдвигая очередь и не отправляя в общий чат
    students = load_students()
    current_index = load_state()
    duty_pair = get_duty_pair(students, current_index)

    duty_text = (
        "Сегодня дежурные:\n"
        f"1. {duty_pair[0]}\n"
        f"2. {duty_pair[1]}"
    )
    await message.answer(duty_text)


@router.message(Command("skip"))
async def cmd_skip(message: Message) -> None:
    user_id = message.from_user.id if message.from_user else None
    if not user_id or user_id not in getattr(config, "ADMIN_IDS", []):
        await message.answer("У вас нет прав выполнять эту команду.")
        return

    students = load_students()
    current_index = load_state()
    # Пропускаем текущий день, сдвигая очередь на 2 человека вперёд
    new_index = (current_index + 2) % len(students)
    save_state(new_index)

    new_pair = get_duty_pair(students, new_index)
    text = (
        "Текущий день дежурства пропущен.\n"
        "Следующие дежурные в очереди:\n"
        f"1. {new_pair[0]}\n"
        f"2. {new_pair[1]}"
    )

    await message.answer(text)


@router.message(Command("force_send"))
async def cmd_force_send(message: Message, bot: Bot) -> None:
    user_id = message.from_user.id if message.from_user else None
    if not user_id or user_id not in getattr(config, "ADMIN_IDS", []):
        await message.answer("У вас нет прав выполнять эту команду.")
        return

    text = await send_duty_message(bot, use_and_advance=False)
    await message.answer("Сообщение отправлено в чат класса:\n\n" + text)


async def main() -> None:
    if not config.BOT_TOKEN or config.BOT_TOKEN == "PASTE_YOUR_BOT_TOKEN_HERE":
        raise RuntimeError("Пожалуйста, задайте корректный BOT_TOKEN в config.py или переменных окружения.")

    tz = ZoneInfo(config.TIMEZONE)

    bot = Bot(
        token=config.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode="HTML"),
    )
    dp = Dispatcher()
    dp.include_router(router)

    scheduler = AsyncIOScheduler(timezone=tz)
    scheduler.add_job(
        daily_job,
        "cron",
        hour=config.DAILY_HOUR,
        minute=config.DAILY_MINUTE,
        args=(bot,),
        name="daily_duty_message",
    )
    scheduler.start()

    print("Бот запущен. Нажмите Ctrl+C для остановки.")
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())


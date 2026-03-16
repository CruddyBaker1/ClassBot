from pathlib import Path

from dotenv import load_dotenv
import os


# Загрузка переменных окружения из .env (если есть)
env_path = Path(__file__).parent / ".env"
if env_path.exists():
    load_dotenv(env_path)


# Токен вашего бота (обязательно замените на свой или задайте через переменную окружения BOT_TOKEN)
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "8413932418:AAHnP5gXDgtC9-jAXfsXwfh01nbzYlC-Poo")

# ID чата класса, куда бот будет отправлять сообщения.
# Для группового чата это обычно отрицательное число вида -100xxxxxxxxxx.
# Рекомендуется задать через переменную окружения CHAT_ID.
CHAT_ID: int = int(os.getenv("CHAT_ID", "-5120209079"))

# Часовой пояс в формате IANA, например: "Europe/Moscow"
TIMEZONE: str = os.getenv("TIMEZONE", "Europe/Moscow")

# Время ежедневной отправки сообщения (по указанному часовому поясу)
DAILY_HOUR: int = int(os.getenv("DAILY_HOUR", "8"))   # час (0–23)
DAILY_MINUTE: int = int(os.getenv("DAILY_MINUTE", "0"))  # минута (0–59)

# Пропускать ли выходные (бот не будет писать в субботу и воскресенье)
SKIP_WEEKENDS: bool = os.getenv("SKIP_WEEKENDS", "true").lower() == "true"

# Список Telegram ID администраторов, которым доступны админ-команды (/force_send, /skip).
# Можно задать через переменную окружения ADMIN_IDS в виде "id1,id2,id3".
# Важно: если переменная окружения ADMIN_IDS задана, но пустая, используем значение по умолчанию.
_admin_ids_str = os.getenv("ADMIN_IDS")
if _admin_ids_str is None or not _admin_ids_str.strip():
    _admin_ids_str = "5361886174"

ADMIN_IDS = [int(x) for x in _admin_ids_str.split(",") if x.strip()]


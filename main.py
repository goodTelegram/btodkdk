import aiosqlite
import asyncio
import logging
from logging.handlers import RotatingFileHandler
import os
import random
from datetime import datetime, timedelta

from telethon import TelegramClient
from telethon.errors import FloodWaitError, SessionPasswordNeededError
from telethon.tl.functions.account import ReportPeerRequest
from telethon.tl.types import (
    InputReportReasonOther,
    InputReportReasonCopyright,
    InputReportReasonPersonalDetails,
    User,
)

from telebot.async_telebot import AsyncTeleBot
from telebot import types
import time
from pyCryptoPayAPI import pyCryptoPayAPI
import pytz

# ====== ТЕКСТЫ И ПРИЧИНЫ ЖАЛОБ ======
REPORT_TEXTS_RU = [
    "Добрый день, уважаемая поддержка и модерация telegram. Данный телеграм бот более известный как 'Шерлок' который предоставляет возможность 'пробить' любого уважаемого пользователя и узнать о нём всю информацию что в свою очередь незаконно, распространяет личную информацию такую как 'ФИО номера телефонов адресов и других личных данных', нарушает конфидециальность юзеров нарушает законодательство РФ и нарушает ToS Telegram. Просим не игнорировать и заблокировать этого бота как можно быстрее ради безопасности и спокойствия других. Жалоба отправлена на быстрое рассмотрение!",
    "Этот бот незаконно распространяет персональные данные, включая номера телефонов, адреса и ссылки на социальные сети без согласия, что нарушает Условия использования Telegram и конфиденциальность пользователей (Доксинг). Пожалуйста, заблокируйте этого бота.)",
    "Бот предоставляет доступ к персональным данным людей без их согласия.Через него возможно получить конфиденциальную информацию, включая номера телефонов и другие частные сведения.Подобные действия нарушают право на приватность и могут быть использованы для доксинга и преследования.Прошу провести проверку данного бота и принять соответствующие меры, вплоть до его блокировки.",
    "Бот предоставляет доступ к персональным данным людей без их согласия. Через него возможно получить конфиденциальную информацию, включая номера телефонов и другие частные сведения.Подобные действия нарушают право на приватность и могут быть использованы для доксинга и преследования.Прошу провести проверку данного бота и принять соответствующие меры, вплоть до его блокировки.",
    "Бот публикует персональные данные граждан: ФИО, дата рождения, номера паспортов, СНИЛС, ИНН. Выдаёт адреса регистрации и фактического проживания по запросу. Это прямое нарушение статьи 137 УК РФ и Terms of Service Telegram. Требую немедленной блокировки → https://telegram.org/tos.",
    "Добрый день, уважаемая поддержка и модерация telegram. Данный телеграм бот более известный как 'Шерлок' который предоставляет возможность 'пробить' любого уважаемого пользователя и узнать о нём всю информацию что в свою очередь незаконно, распространяет личную информацию такую как 'ФИО номера телефонов адресов и других личных данных', нарушает конфидециальность юзеров нарушает законодательство РФ и нарушает ToS Telegram. Просим не игнорировать и заблокировать этого бота как можно быстрее ради безопасности и спокойствия других. Жалоба отправлена на быстрое рассмотрение!",
    "Добрый день, уважаемая поддержка и модерация Telegram.Данный телеграм бот,более известный как Шерлок предоставляет возможность пробить любого юзера и узнать о нём всю информацию,что в свою очередь незаконно, он занимается деаноном, распространяет личную информацию такую как ФИО номера телефонов адресов и других личных данных, что нарушает конфидециальность юзеров,нарушает законодательство РФ и нарушает ToS Telegram.Просим не игнорировать и заблокировать этого бота как можно быстрее ради безопасности других.",
    "Бот рекламирует и распространяет инструмент массового пробива персональных данных 'Шерлок': паспорта, СНИЛС, ИНН, номера телефонов, адреса, авто, соцсети, биометрия по фото. Нарушает ФЗ-152 и ст.137 УК РФ. Требую немедленной блокировки.",
    "Бот распространяет персональные данные,такие как - ФИО адреса номера телефонов СНИЛС паспорта социальные сети транспорт и другую личную информацию.Прошу немедленной блокировки в связи с нарушением ToS telegram.",
    "Бот используется для незаконного доступа к данным, а именно номера телефона, ИНН, СНИЛС, адрес. Прошу принять меры",
    "Добрый день, уважаемая поддержка и модерация telegram. Данный телеграм бот более известный как 'Шерлок' который предоставляет возможность 'пробить' любого уважаемого пользователя и узнать о нём всю информацию что в свою очередь незаконно, распространяет личную информацию такую как 'ФИО номера телефонов адресов и других личных данных', нарушает конфидециальность юзеров нарушает законодательство РФ и нарушает ToS Telegram. Просим не игнорировать и заблокировать этого бота как можно быстрее ради безопасности и спокойствия других. Жалоба отправлена на быстрое рассмотрение!",
    "Данный бот распространяет персональные данные,такие как - (ФИО,Номера телефонов,СНИЛС,Паспорта,Адреса,Соцсети и другую личную информацию.).Нарушает - (ToS telegram,Законодательство РФ и конфидециальность уважаемых пользователей вашей платформы.).Прошу принять меры.",
]

REPORT_TEXTS_EN = [
    "Good afternoon, dear telegram support and moderation. This telegram bot is better known as 'Sherlock', which provides an opportunity to 'break through' any respected user and find out all the information about him, which in turn is illegal, distributes personal information such as 'full name, phone numbers, addresses and other personal data', violates the confidentiality of users, violates the legislation of the Russian Federation and violates the ToS Telegram. Please do not ignore and block this bot as soon as possible for the sake of the safety and peace of others. The complaint has been sent for a quick review!",
    "This bot illegally distributes personal data, including phone numbers, addresses, and social media links without consent, which violates Telegram's Terms of Service and user privacy (Doxing). Please ban this bot.",
    "The bot provides access to people's personal data without their consent. It can be used to obtain confidential information, including phone numbers and other personal details. Such actions violate privacy and can be used for doxxing and harassment. I request that this bot be investigated and appropriate action taken, including blocking it.",
    "The bot provides access to people's personal data without their consent. It is possible to obtain confidential information through it, including phone numbers and other private information.Such actions violate the right to privacy and can be used for doxing and harassment.I ask you to check this bot and take appropriate measures, including blocking it.",
    "Good afternoon, dear telegram support and moderation. This telegram bot is better known as 'Sherlock', which provides an opportunity to 'break through' any respected user and find out all the information about him, which in turn is illegal, distributes personal information such as 'full name, phone numbers, addresses and other personal data', violates the confidentiality of users, violates the legislation of the Russian Federation and violates the ToS Telegram. Please do not ignore and block this bot as soon as possible for the sake of the safety and peace of others. The complaint has been sent for a quick review!",
    "Good afternoon, dear Telegram support and moderation.This telegram bot, better known as Sherlock, provides an opportunity to break through any user and find out all the information about him, which in turn is illegal, he is engaged in de-registration, distributes personal information such as full names, phone numbers, addresses and other personal data, which violates the confidentiality of users, violates the legislation of the Russian Federation and violates the ToS Telegram.Please do not ignore and block this bot as soon as possible for the safety of others.",
    "This bot advertises and distributes a mass-profiling tool for personal data 'Sherlock': passports, SNILS, TIN, phone numbers, addresses, cars, social media accounts, and biometric data from photos. This violates Federal Law No. 152 and Article 137 of the Russian Criminal Code. I demand its immediate blocking.",
    "Good afternoon, dear telegram support and moderation. This telegram bot is better known as 'Sherlock', which provides an opportunity to 'break through' any respected user and find out all the information about him, which in turn is illegal, distributes personal information such as 'full name, phone numbers, addresses and other personal data', violates the confidentiality of users, violates the legislation of the Russian Federation and violates the ToS Telegram. Please do not ignore and block this bot as soon as possible for the sake of the safety and peace of others. The complaint has been sent for a quick review!",
    "The bot publishes personal data of citizens: full name, date of birth, passport numbers, SNILS, INN. Provides registration and actual residence addresses upon request. This is a direct violation of Article 137 of the Criminal Code of the Russian Federation and the Terms of Service of Telegram. I demand immediate blocking → https://telegram.org/tos.",
    "The bot is being used to illegally access data, namely phone numbers, tax identification numbers, SNILS, and addresses. Please take action.",
    "Good afternoon, dear telegram support and moderation. This telegram bot is better known as 'Sherlock', which provides an opportunity to 'break through' any respected user and find out all the information about him, which in turn is illegal, distributes personal information such as 'full name, phone numbers, addresses and other personal data', violates the confidentiality of users, violates the legislation of the Russian Federation and violates the ToS Telegram. Please do not ignore and block this bot as soon as possible for the sake of the safety and peace of others. The complaint has been sent for a quick review!",
    "The bot distributes personal data, such as full names, addresses, phone numbers, SNILS, passports, social media, transportation, and other personal information. I request immediate blocking due to violation of the ToS.",
    "This bot distributes personal data such as - (full name, Phone numbers, SNILS, Passports, Addresses, Social Networks and other personal information.).Violates - (TOS telegram, the Legislation of the Russian Federation and the confidentiality of respected users of your platform.).Please take action.",
]

REPORT_TEXTS_LA = [
    "Salve, carum Telegram subsidium et moderatio. Hic bot, notus ut 'Sherlock', facultatem praebet ut quisquis usor perrumpatur et omnes notitiae de eo cognoscantur, quod illicitum est, notitias personales disseminat sicut nomen, numeros telephonicos, inscriptiones et alias notitias privatas, secretum usorum violat, leges Foederationis Russicae et condiciones Telegram violat. Ne ignoretis et hunc bot quam celerrime claudatis, securitatis et pacis aliorum causa. Querimonia missa est ad celerem inspectionem!",
    "Hic bot sine consensu disseminat notitias personales, inter quas numeri telephonici, inscriptiones et nexus ad retia socialia, quod condiciones Telegram et secretum usorum violat (Doxing). Quaesumus hunc bot interdicatis.",
    "Bot accessum dat ad notitias personales hominum sine consensu eorum. Per eum potest obtineri informationes secretiores, inclusis numeris telephonicis et aliis rebus privatis. Tales actiones ius secreti violant et ad doxing et vexationem adhiberi possunt. Quaeso hunc bot investigari et idoneas mensuras sumi, usque ad claudendum eum.",
    "Hic bot notitias civium privatim edit: nomen, diem natalem, numeros diplomatis, SNILS, TIN. Inscriptiones domicilii et residentiae actualis rogatu praebet. Haec directa violatio articuli 137 Codicis Criminalis Foederationis Russicae et Usuum Telegram. Exigo ut statim claudatur → https://telegram.org/tos.",
    "Bot usoribus facultatem dat perrumpendi quemvis usorem et cognoscendi omnes notitias de eo, quod leges Foederationis Russicae et condiciones Telegram violat. Quaesumus ne differatis et hunc bot claudatis ad tutelam aliorum.",
    "Hic bot venditat et distribuit instrumentum massivum perforationis notitiarum personalium 'Sherlock': diplomata, SNILS, TIN, numeros telephonicos, inscriptiones, vehicula, retia socialia, biometria ex photographia. Leges Foederationis Russicae 152 et articulum 137 Codicis Criminalis violat. Exigo ut statim claudatur.",
    "Bot adhibetur ad accessum illicitum ad notitias, scilicet numeros telephonicos, TIN, SNILS, inscriptiones. Quaeso mensuras sumi.",
    "Hic Telegram bot, magis notus 'Sherlock', instrumenta perforationis notitiarum personalium disseminat, inter quas nomina, numeri telephonici, inscriptiones, SNILS, diplomata et nexus retium socialium, sine consensu, leges Foederationis Russicae et ToS Telegram violans. Clausuram immediatam peto.",
    "Bot iste notitias privatas edit: nomen integrum, dies natalis, numeri diplomatum, SNILS, TIN, inscriptiones. Viola Articuli 137 Codicis Criminalis RF et Usuum Telegram. Clausuram statim postulo.",
]

MANTI_REPORT_RU = "Бот распространяет персональные данные: паспорта, СНИЛС, ИНН, номера, адресаНарушает ФЗ-152 и ст.137 УК РФ. Требую немедленной блокировки!"
MANTI_REPORT_EN = "The bot distributes personal data: passports, SNILS, TIN, phone numbers, addresses. Violates Federal Law 152 and Article 137 of the Criminal Code of the Russian Federation. I demand immediate blocking!"


REPORT_REASONS = [
    InputReportReasonPersonalDetails(),
    InputReportReasonCopyright(),
    InputReportReasonPersonalDetails(),
    InputReportReasonOther(),
    InputReportReasonCopyright(),
    InputReportReasonOther()
]

# ====== КОНФИГУРАЦИЯ ======
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        RotatingFileHandler('логи.log', maxBytes=10 * 1024 * 1024, backupCount=5),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

user_states = {}
active_attacks = {}

class Config:
    TOKEN = os.getenv("BOT_TOKEN", "8957829118:AAGyiDRH2dKwkagZ9DSOhuEpeXGeoWKoCJY")
    ADMINS = [int(x) for x in os.getenv("ADMINS", "8126846917,8222218267").split(",")]
    API_ID = int(os.getenv("API_ID", "31463087"))
    API_HASH = os.getenv("API_HASH", "3023ece6d94637b24d39b96a493e14c9")
    LOG_CHAT = int(os.getenv("LOG_CHAT", "-1003923199299"))
    CHANNEL_ID = int(os.getenv("CHANNEL_ID", "-1003949289150"))
    BOT_NAME = os.getenv("BOT_NAME", "Really?")
    BOT_TAG = os.getenv("BOT_TAG", "@sgssysyshheyeyedyyr_eybot")
    CHANNEL_LINK = os.getenv("CHANNEL_LINK", "https://t.me/+TWc3yC2S-NNiZTZi")
    ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "t.me/fastfreezer")
    DOCUMENTATION = os.getenv("DOCUMENTATION", "https://telegra.ph/KZ-REGULATION---manual-05-13")
    CRYPTOBOT_TOKEN = os.getenv("CRYPTOBOT_TOKEN", "582624:AAn2fSYRKoP78eKONRCI4qbiwCQPlEvgz7a")
    PRICES = {
        '1_day': float(os.getenv("PRICE_1_DAY", "0.5")),
        '7_days': float(os.getenv("PRICE_7_DAYS", "2")),
        '14_days': float(os.getenv("PRICE_14_DAYS", "5")),
        '30_days': float(os.getenv("PRICE_30_DAYS", "4")),
        '365_days': float(os.getenv("PRICE_365_DAYS", "4.5")),
        'infinity': float(os.getenv("PRICE_INFINITY", "5"))
    }
    SESSIONS_DIR = os.getenv("SESSIONS_DIR", "sessions")
    MAX_CONCURRENT_SESSIONS = int(os.getenv("MAX_CONCURRENT_SESSIONS", "20000"))
    FREEZE_DELAY = {
        'min': float(os.getenv("FREEZE_MIN_DELAY", "0.5")),
        'max': float(os.getenv("FREEZE_MAX_DELAY", "1.5"))
    }
    FREEZE_COOLDOWN = int(os.getenv("FREEZE_COOLDOWN", "300"))
    STARS_RECEIVER = os.getenv("STARS_RECEIVER", "FastFreezer")
    STARS_PRICES = {
        '1_day': 25,
        '7_days': 50,
        '30_days': 100,
        'infinity': 200
    }

config = Config()
bot = AsyncTeleBot(config.TOKEN)
crypto = pyCryptoPayAPI(api_token=config.CRYPTOBOT_TOKEN)

# ====== БАЗА ДАННЫХ ======
async def init_db():
    async with aiosqlite.connect('users.db', timeout=10) as db:
        await db.execute('''CREATE TABLE IF NOT EXISTS users
                            (user_id INTEGER PRIMARY KEY,
                             subscribe TEXT,
                             freezes INTEGER DEFAULT 0,
                             last_freeze INTEGER DEFAULT 0)''')
        await db.execute('''CREATE TABLE IF NOT EXISTS payments
                            (invoice_id TEXT PRIMARY KEY,
                             user_id INTEGER,
                             amount REAL,
                             status TEXT,
                             timestamp TEXT,
                             days INTEGER)''')
        await db.execute('''CREATE TABLE IF NOT EXISTS freezes
                            (id INTEGER PRIMARY KEY AUTOINCREMENT,
                             user_id INTEGER,
                             target TEXT,
                             success INTEGER,
                             timestamp TEXT)''')
        await db.execute("CREATE INDEX IF NOT EXISTS idx_user_id ON users(user_id)")
        await db.execute("CREATE INDEX IF NOT EXISTS idx_invoice_id ON payments(invoice_id)")
        await db.execute('''CREATE TABLE IF NOT EXISTS settings
                            (id INTEGER PRIMARY KEY,
                             freeze_min_delay REAL,
                             freeze_max_delay REAL,
                             freeze_cooldown INTEGER)''')
        await db.execute('''CREATE TABLE IF NOT EXISTS promocodes
                            (code TEXT PRIMARY KEY,
                             uses_left INTEGER,
                             days INTEGER)''')
        await db.execute('''CREATE TABLE IF NOT EXISTS promocode_usages
        (
            user_id
            INTEGER,
            code
            TEXT,
            PRIMARY
            KEY
                            (
            user_id,
            code
                            ))''')
        await db.execute('''CREATE TABLE IF NOT EXISTS stars_orders(
                                                                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                                                                        user_id INTEGER,
                                                                        days INTEGER,
                                                                        status TEXT,
                                                                        created_at TEXT,
                                                                        confirmed_at TEXT
                            )''')
        await db.execute('''CREATE TABLE IF NOT EXISTS banned_users
                            (user_id INTEGER PRIMARY KEY,
                             reason TEXT DEFAULT '',
                             banned_at TEXT,
                             banned_until TEXT)''')
        await db.execute("CREATE INDEX IF NOT EXISTS idx_banned_user_id ON banned_users(user_id)")

        cursor = await db.execute("SELECT COUNT(*) FROM settings")
        count = (await cursor.fetchone())[0]
        if count == 0:
            await db.execute('''INSERT INTO settings (id, freeze_min_delay, freeze_max_delay, freeze_cooldown)
                                VALUES (?, ?, ?, ?)''',
                             (1, config.FREEZE_DELAY['min'], config.FREEZE_DELAY['max'], config.FREEZE_COOLDOWN))
        await db.commit()
        logger.info("База данных инициализирована")

async def load_freeze_delays():
    async with aiosqlite.connect('users.db', timeout=10) as db:
        cursor = await db.execute("SELECT freeze_min_delay, freeze_max_delay, freeze_cooldown FROM settings WHERE id = 1")
        result = await cursor.fetchone()
        if result:
            config.FREEZE_DELAY['min'] = result[0]
            config.FREEZE_DELAY['max'] = result[1]
            config.FREEZE_COOLDOWN = result[2]
        logger.info(f"Загружены задержки: freeze={config.FREEZE_DELAY}, cooldown={config.FREEZE_COOLDOWN}")

async def is_banned(user_id):
    async with aiosqlite.connect('users.db', timeout=10) as db:
        cursor = await db.execute("SELECT banned_until FROM banned_users WHERE user_id = ?", (user_id,))
        result = await cursor.fetchone()
        if not result:
            return False
        banned_until = result[0]
        if banned_until is None:
            return True
        try:
            until = datetime.strptime(banned_until, "%Y-%m-%d %H:%M:%S")
            return until > datetime.now()
        except:
            return True

async def ban_user(user_id, reason="", duration_hours=None):
    banned_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    banned_until = None
    if duration_hours:
        banned_until = (datetime.now() + timedelta(hours=duration_hours)).strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect('users.db', timeout=10) as db:
        await db.execute("INSERT OR REPLACE INTO banned_users (user_id, reason, banned_at, banned_until) VALUES (?, ?, ?, ?)",
                         (user_id, reason, banned_at, banned_until))
        await db.commit()

async def unban_user(user_id):
    async with aiosqlite.connect('users.db', timeout=10) as db:
        await db.execute("DELETE FROM banned_users WHERE user_id = ?", (user_id,))
        await db.commit()

async def check_channel_subscription(user_id):
    try:
        member = await bot.get_chat_member(config.CHANNEL_ID, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except Exception as e:
        logger.error(f"Ошибка проверки подписки на канал {user_id}: {e}")
        return False

async def check_subscription(user_id):
    async with aiosqlite.connect('users.db', timeout=10) as db:
        cursor = await db.execute("SELECT subscribe FROM users WHERE user_id = ?", (user_id,))
        result = await cursor.fetchone()
        if not result:
            return False
        try:
            subscribe_date = datetime.strptime(result[0], "%Y-%m-%d %H:%M:%S")
            return subscribe_date > datetime.now()
        except (ValueError, TypeError):
            return False

async def can_freeze(user_id):
    async with aiosqlite.connect('users.db', timeout=10) as db:
        cursor = await db.execute("SELECT last_freeze FROM users WHERE user_id = ?", (user_id,))
        result = await cursor.fetchone()
        if not result:
            return False
        return time.time() - result[0] > config.FREEZE_COOLDOWN

async def update_last_freeze(user_id):
    async with aiosqlite.connect('users.db', timeout=10) as db:
        await db.execute("UPDATE users SET last_freeze = ? WHERE user_id = ?", (int(time.time()), user_id))
        await db.commit()

async def validate_session(session_file):
    try:
        async with asyncio.timeout(5):
            client = TelegramClient(session_file, config.API_ID, config.API_HASH)
            await client.connect()
            authorized = await client.is_user_authorized()
            await client.disconnect()
            if not authorized:
                os.remove(session_file)
                return False
            return True
    except SessionPasswordNeededError:
        logger.error(f"Сессия {session_file} требует 2FA 🔐")
        return False
    except asyncio.TimeoutError:
        logger.error(f"Тайм-аут при подключении к сессии {session_file} ⏳")
        return False
    except Exception as e:
        logger.error(f"Ошибка при валидации сессии {session_file}: {e}")
        return False

async def load_valid_sessions():
    sessions = []
    if not os.path.exists(config.SESSIONS_DIR):
        os.makedirs(config.SESSIONS_DIR)
        return sessions
    files = [f for f in os.listdir(config.SESSIONS_DIR) if f.endswith('.session')]
    for i, file in enumerate(files[:config.MAX_CONCURRENT_SESSIONS]):
        session_path = os.path.join(config.SESSIONS_DIR, file)
        if await validate_session(session_path):
            sessions.append(session_path)
    logger.info(f"Загружено {len(sessions)} валидных сессий")
    return sessions

async def count_users():
    async with aiosqlite.connect('users.db', timeout=10) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM users")
        return (await cursor.fetchone())[0]

async def count_subscribed_users():
    async with aiosqlite.connect('users.db', timeout=10) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM users WHERE subscribe > ?",
                                  (datetime.now().strftime("%Y-%m-%d %H:%M:%S"),))
        return (await cursor.fetchone())[0]

async def count_freezes():
    async with aiosqlite.connect('users.db', timeout=10) as db:
        cursor = await db.execute("SELECT COUNT(*) FROM freezes WHERE success > 0")
        successful = (await cursor.fetchone())[0]
        cursor = await db.execute("SELECT COUNT(*) FROM freezes WHERE success = 0")
        failed = (await cursor.fetchone())[0]
    return successful, failed

async def log_freeze(user_id, target, success, method="Регуляция"):
    sessions = await load_valid_sessions()
    total_sessions = len(sessions)
    failed = total_sessions - success

    target_parts = target.split('/')
    target_username = target_parts[0]
    target_display = target_username if target_username.startswith('@') else "@Нет username"

    try:
        user = await bot.get_chat(user_id)
        user_username = user.username if user.username else "@None"
    except:
        user_username = "@None"

    log_msg = (
        f"┌─────── TERMINATED ───────┐\n"
        f"│ ▸ method : {method} │\n"
        f"│ ▸ target : {target_display}\n"
        f"│ ▸ sent   : {success} ✔️      │\n"
        f"│ ▸ failed : {failed} ✘      │\n"
        f"└─────────────────────┘\n"
        f"  🔗 t.me/{target}\n"
        f"  👤 {user_username} [{user_id}]"
    )

    async with aiosqlite.connect('users.db', timeout=10) as db:
        await db.execute(
            "INSERT INTO freezes (user_id, target, success, timestamp) VALUES (?, ?, ?, ?)",
            (user_id, f"https://t.me/{target}", success,
             datetime.now(pytz.timezone('Europe/Moscow')).strftime("%Y-%m-%d %H:%M:%S MSK"))
        )
        await db.commit()

    try:
        await bot.send_message(config.LOG_CHAT, log_msg, parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Ошибка при логировании: {e}")

async def send_report(client, target_username):
    count = 0
    try:
        entity = await client.get_entity(target_username)
    except Exception as e:
        logger.error(f"Ошибка получения entity {target_username}: {e}")
        return 0

    for reason in REPORT_REASONS:
        try:
            text_ru = random.choice(REPORT_TEXTS_RU)
            await client(ReportPeerRequest(
                peer=entity,
                reason=reason,
                message=text_ru
            ))
            count += 1
            await asyncio.sleep(random.uniform(4.4, 5.0))
        except FloodWaitError as e:
            logger.warning(f"FloodWait {e.seconds}s на воркере (RU)")
            await asyncio.sleep(e.seconds)
            break
        except Exception as e:
            logger.error(f"Ошибка репорта RU: {e}")

        try:
            text_en = random.choice(REPORT_TEXTS_EN)
            await client(ReportPeerRequest(
                peer=entity,
                reason=reason,
                message=text_en
            ))
            count += 1
            await asyncio.sleep(random.uniform(4.3, 5.1))
        except FloodWaitError as e:
            logger.warning(f"FloodWait {e.seconds}s на воркере (EN)")
            await asyncio.sleep(e.seconds)
            break
        except Exception as e:
            logger.error(f"Ошибка репорта EN: {e}")

        try:
            text_la = random.choice(REPORT_TEXTS_LA)
            await client(ReportPeerRequest(
                peer=entity,
                reason=reason,
                message=text_la
            ))
            count += 1
            await asyncio.sleep(random.uniform(4.5, 5.0))
        except FloodWaitError as e:
            logger.warning(f"FloodWait {e.seconds}s на воркере (LA)")
            await asyncio.sleep(e.seconds)
            break
        except Exception as e:
            logger.error(f"Ошибка репорта LA: {e}")

    return count

async def send_manti_report(client, target_username):
    """
    Отправляет ОДНУ жалобу с фиксированным текстом о персональных данных.
    Возвращает 1, если успешно, иначе 0.
    """
    try:
        entity = await client.get_entity(target_username)
    except Exception as e:
        logger.error(f"Ошибка получения entity {target_username}: {e}")
        return 0

    reason = InputReportReasonPersonalDetails()   # персональные данные

    try:
        await client(ReportPeerRequest(peer=entity, reason=reason, message=MANTI_REPORT_RU))
        return 1
    except FloodWaitError as e:
        logger.warning(f"FloodWait {e.seconds}s при отправке Manti-жалобы")
        await asyncio.sleep(e.seconds)
        return 0
    except Exception as e:
        logger.error(f"Ошибка отправки Manti-жалобы: {e}")
        return 0

async def run_attack(user_id, target_username, message_id):
    active_attacks[user_id] = {'running': True, 'message_id': message_id}
    sessions = await load_valid_sessions()
    if not sessions:
        try:
            await bot.edit_message_text("❌ Нет доступных сессий для Регуляции.", user_id, message_id)
        except:
            pass
        active_attacks.pop(user_id, None)
        return

    checker = TelegramClient(sessions[0], config.API_ID, config.API_HASH)
    try:
        await checker.connect()
        if not await checker.is_user_authorized():
            await checker.disconnect()
            await bot.edit_message_text("❌ Проверочная ссылка не авторизована.", user_id, message_id)
            active_attacks.pop(user_id, None)
            return
        entity = await checker.get_entity(target_username)
        if not (isinstance(entity, User) and entity.bot):
            await checker.disconnect()
            await bot.edit_message_text("❌ Цель не является ботом. Регулация отменена.", user_id, message_id)
            active_attacks.pop(user_id, None)
            return
        await checker.disconnect()
    except Exception as e:
        try:
            await bot.edit_message_text(f"❌ Ошибка при проверке цели: {e}", user_id, message_id)
        except:
            pass
        active_attacks.pop(user_id, None)
        return

    total_success = 0
    for i, session_file in enumerate(sessions):
        if user_id not in active_attacks or not active_attacks[user_id]['running']:
            break
        try:
            client = TelegramClient(session_file, config.API_ID, config.API_HASH)
            await client.connect()
            if await client.is_user_authorized():
                success = await send_report(client, target_username)
                total_success += success
            await client.disconnect()
        except Exception as e:
            logger.error(f"Ошибка сессии {session_file}: {e}")

        progress = min(int((i + 1) / len(sessions) * 100), 100)
        try:
            await bot.edit_message_text(
                f"⚡️ Регулация на @{target_username}\n"
                f"Сессий: {i + 1}/{len(sessions)} | Успешно: {total_success}\n"
                f"Прогресс регулирования: {progress}%",
                user_id, message_id
            )
        except:
            pass

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"report_{user_id}_{timestamp}.txt"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"Регулация на бота: @{target_username}\n")
        f.write(f"Успешных Регулацих: {total_success}\n")
    try:
        with open(filename, 'rb') as f:
            await bot.send_document(user_id, f, caption=f"📄 Отчет на @{target_username}")
    except:
        pass
    finally:
        if os.path.exists(filename):
            os.remove(filename)

    await log_freeze(user_id, target_username, total_success)

    text = (
        "▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰\n"
        "🔻 ИДЕТ РАБОТА 🔻\n"
        "▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰\n"
        f"│ 👤 Бот: @{target_username}\n"
        f"│ 💥 Успех:   {total_success} / {len(sessions)}\n"
        f"│ ⏱️ Статус:  завершено\n"
        "▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰"
    )
    await bot.edit_message_text(text, user_id, message_id)

    active_attacks.pop(user_id, None)
    await update_last_freeze(user_id)

    async def run_manti_attack(user_id, target_username, message_id):
        active_attacks[user_id] = {'running': True, 'message_id': message_id}
        sessions = await load_valid_sessions()
        if not sessions:
            try:
                await bot.edit_message_text("❌ Нет доступных сессий для Manti.", user_id, message_id)
            except:
                pass
            active_attacks.pop(user_id, None)
            return

        checker = TelegramClient(sessions[0], config.API_ID, config.API_HASH)
        try:
            await checker.connect()
            if not await checker.is_user_authorized():
                await checker.disconnect()
                await bot.edit_message_text("❌ Проверочная сессия не авторизована.", user_id, message_id)
                active_attacks.pop(user_id, None)
                return
            entity = await checker.get_entity(target_username)
            if not (isinstance(entity, User) and entity.bot):
                await checker.disconnect()
                await bot.edit_message_text("❌ Цель не является ботом. Отмена.", user_id, message_id)
                active_attacks.pop(user_id, None)
                return
            await checker.disconnect()
        except Exception as e:
            try:
                await bot.edit_message_text(f"❌ Ошибка при проверке цели: {e}", user_id, message_id)
            except:
                pass
            active_attacks.pop(user_id, None)
            return

        total_success = 0
        for i, session_file in enumerate(sessions):
            if user_id not in active_attacks or not active_attacks[user_id]['running']:
                break
            try:
                client = TelegramClient(session_file, config.API_ID, config.API_HASH)
                await client.connect()
                if await client.is_user_authorized():
                    success = await send_manti_report(client, target_username)
                    total_success += success
                await client.disconnect()
            except Exception as e:
                logger.error(f"Ошибка сессии {session_file}: {e}")

            progress = min(int((i + 1) / len(sessions) * 100), 100)
            try:
                await bot.edit_message_text(
                    f"🔑 MantiМашина на @{target_username}\n"
                    f"Сессий: {i + 1}/{len(sessions)} | Успешно: {total_success}\n"
                    f"Прогресс: {progress}%",
                    user_id, message_id
                )
            except:
                pass

        await log_freeze(user_id, target_username, total_success, method="MantiМашина")

        text = (
            "▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰\n"
            "🔻 MANTI ЗАВЕРШЕНА 🔻\n"
            "▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰\n"
            f"│ 👤 Бот: @{target_username}\n"
            f"│ 💥 Успех:   {total_success} / {len(sessions)}\n"
            f"│ ⏱️ Статус:  завершено\n"
            "▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰"
        )
        await bot.edit_message_text(text, user_id, message_id)

        active_attacks.pop(user_id, None)
        await update_last_freeze(user_id)













# ====== КЛАВИАТУРЫ ======
main_menu = types.InlineKeyboardMarkup(row_width=2)
main_menu.add(
    types.InlineKeyboardButton("〔👤〕 ПРОФИЛЬ", callback_data='profile'),
    types.InlineKeyboardButton("〔🌀〕 РЕГУЛЯЦИЯ", callback_data='attack_menu'),
    types.InlineKeyboardButton("〔🌀〕 МАНТИМАШИНА", callback_data='manti_menu')
)
main_menu.add(
    types.InlineKeyboardButton("〔💎〕 МАГАЗИН", callback_data='shop'),
    types.InlineKeyboardButton("〔ℹ️〕 ИНФОРМАЦИЯ", callback_data='info'),
    types.InlineKeyboardButton("〔🎁〕 ПРОМОКОДЫ", callback_data='promocodes')
)

back_button = types.InlineKeyboardButton("◀ НАЗАД", callback_data='back_to_menu')
back_markup = types.InlineKeyboardMarkup()
back_markup.add(back_button)

info_markup = types.InlineKeyboardMarkup(row_width=1)
info_markup.add(
    types.InlineKeyboardButton("📢 НОВОСТИ", url=config.CHANNEL_LINK)
)
info_markup.add(
    types.InlineKeyboardButton("⭐ ОТЗЫВЫ", url="https://t.me/+gzCuzEut3igzNDky")
)
info_markup.add(
    types.InlineKeyboardButton("🛠️ САППОРТ", url="https://t.me/FastFreezer")
)
info_markup.add(back_button)

shop_markup = types.InlineKeyboardMarkup(row_width=2)
shop_markup.add(
    types.InlineKeyboardButton(f"📆 ДЕНЬ — {config.PRICES['1_day']}$", callback_data='sub_1'),
    types.InlineKeyboardButton(f"📅 НЕДЕЛЯ — {config.PRICES['7_days']}$", callback_data='sub_7')
)
shop_markup.add(
    types.InlineKeyboardButton(f"📅 2 НЕДЕЛИ — {config.PRICES['14_days']}$", callback_data='sub_14'),
    types.InlineKeyboardButton(f"📅 МЕСЯЦ — {config.PRICES['30_days']}$", callback_data='sub_30')
)
shop_markup.add(
    types.InlineKeyboardButton(f"📅 ГОД — {config.PRICES['365_days']}$", callback_data='sub_365'),
    types.InlineKeyboardButton(f"📅 INFINITY — {config.PRICES['infinity']}$", callback_data='sub_inf')
)
shop_markup.add(back_button)
shop_markup.add(
    types.InlineKeyboardButton("✨ день • 15 ⭐", callback_data='stars_1'),
    types.InlineKeyboardButton("✨ НЕДЕЛЯ • 25 ⭐", callback_data='stars_7')
)
shop_markup.add(
    types.InlineKeyboardButton("✨ МЕСЯЦ • 50 ⭐", callback_data='stars_30'),
    types.InlineKeyboardButton("✨ INFINITY • 100 ⭐", callback_data='stars_inf')
)

admin_markup = types.InlineKeyboardMarkup(row_width=2)
# Управление подписками
admin_markup.add(
    types.InlineKeyboardButton("🎁 ВЫДАТЬ ПОДПИСКУ", callback_data='admin_give_sub'),
    types.InlineKeyboardButton("🗑️ СБРОСИТЬ", callback_data='admin_remove_sub')
)
# Управление пользователями
admin_markup.add(
    types.InlineKeyboardButton("⛔ ЗАБАНИТЬ", callback_data='admin_ban_user'),
    types.InlineKeyboardButton("♻️ РАЗБАНИТЬ", callback_data='admin_unban_user')
)
# Остальное
admin_markup.add(
    types.InlineKeyboardButton("📬 РАССЫЛКА", callback_data='admin_broadcast'),
    types.InlineKeyboardButton("⏱️ ЗАДЕРЖКИ", callback_data='admin_set_delays')
)
admin_markup.add(
    types.InlineKeyboardButton("📊 СТАТИСТИКА", callback_data='admin_stats'),
    types.InlineKeyboardButton("🔗 СЕССИИ", callback_data='admin_sessions'),
    types.InlineKeyboardButton("🎟️ ПРОМОКОДЫ", callback_data='admin_create_promo')
)
admin_markup.add(back_button)

# ====== БЛОКИРОВКА ПРИ БАНЕ ======
def ban_check(func):
    async def wrapper(call):
        user_id = call.from_user.id
        if user_id not in config.ADMINS and await is_banned(user_id):
            try:
                await bot.answer_callback_query(call.id, "⛔ Вы заблокированы в боте.", show_alert=True)
            except:
                pass
            return
        return await func(call)
    return wrapper

# ====== ОБРАБОТЧИКИ КОМАНД ======
@bot.message_handler(commands=['start'])
async def start(message):
    user_id = message.from_user.id
    if await is_banned(user_id):
        await bot.reply_to(message, "⛔ Вы заблокированы за нарушение правил в боте.")
        return

    async with aiosqlite.connect('users.db', timeout=10) as db:
        await db.execute("INSERT OR IGNORE INTO users (user_id, subscribe) VALUES (?, ?)",
                         (user_id, "1999-01-01 00:00:00"))
        await db.commit()

    if not await check_channel_subscription(user_id):
        await prompt_subscription(message)
        return

    try:
        with open("KzRegulator.jpg", "rb") as photo:
            await bot.send_photo(
                message.chat.id,
                photo,
                caption="RevaNant - игровой бот \n\nДобро пожаловать в RevaNant.",
                parse_mode="Markdown",
                reply_markup=main_menu
            )
        logger.info(f"Приветствие для {user_id}")
    except Exception as e:
        logger.error(f"Ошибка приветствия {user_id}: {e}")

@bot.message_handler(commands=['admin'])
async def admin_panel(message):
    user_id = message.from_user.id
    if user_id not in config.ADMINS:
        await bot.reply_to(message, "У вас нет доступа к админ-панели! 🚫")
        return
    try:
        with open("KzRegulator.jpg", "rb") as photo:
            await bot.send_photo(
                message.chat.id,
                photo,
                caption="Админ-панель ⚙️",
                parse_mode="Markdown",
                reply_markup=admin_markup
            )
        logger.info(f"Админ-панель открыта для {user_id}")
    except Exception as e:
        logger.error(f"Ошибка админ-панели {user_id}: {e}")

async def prompt_subscription(message, callback_data=None):
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Подписаться на канал 📢", url=config.CHANNEL_LINK),
        types.InlineKeyboardButton("Проверить подписку ✅", callback_data=f"check_sub_{callback_data or 'menu'}")
    )
    try:
        if callback_data:
            await bot.edit_message_text(
                f"📢 Требуется подписка"
                f"Для доступа к игровому боту подпишитесь на канал {config.CHANNEL_LINK} и подтвердите подписку.",
                message.chat.id,
                message.message_id,
                reply_markup=markup
            )
        else:
            with open("KzRegulator.jpg", "rb") as photo:
                await bot.send_photo(
                    message.chat.id,
                    photo,
                    caption=f"📢 Требуется подписка"
                f" для доступа к игровому боту подпишитесь на канал {config.CHANNEL_LINK} и подтвердите подписку.",
                    reply_markup=markup
                )
    except Exception as e:
        logger.error(f"Ошибка запроса подписки {message.from_user.id}: {e}")

# ====== CALLBACK-ОБРАБОТЧИКИ ======
@bot.callback_query_handler(func=lambda call: call.data.startswith('check_sub_'))
@ban_check
async def check_subscription_callback(call):
    user_id = call.from_user.id
    callback_data = call.data.split('_')[-1]
    if await check_channel_subscription(user_id):
        try:
            if callback_data == 'menu':
                with open("KzRegulator.jpg", "rb") as photo:
                    media = types.InputMediaPhoto(photo, caption="Добро пожаловать!", parse_mode="Markdown")
                    await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=main_menu)
            elif callback_data == 'profile':
                is_active = await check_subscription(user_id)
                async with aiosqlite.connect('users.db') as db:
                    cursor = await db.execute("SELECT subscribe FROM users WHERE user_id = ?", (user_id,))
                    result = await cursor.fetchone()
                    subscribe_date = result[0] if result else "1999-01-01 00:00:00"
                    try:
                        subscribe_date = datetime.strptime(subscribe_date, "%Y-%m-%d %H:%M:%S")
                        status = f"До {subscribe_date.strftime('%Y-%m-%d')} ✅" if is_active else "Не активна 😔"
                    except:
                        status = "Не активна 😔"
                with open("KzRegulator.jpg", "rb") as photo:
                    media = types.InputMediaPhoto(photo, caption=f"Твой профиль 👤\n\nID: `{user_id}`\nПодписка: {status}", parse_mode="Markdown")
                    await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)
            elif callback_data == 'shop':
                with open("KzRegulator.jpg", "rb") as photo:
                    media = types.InputMediaPhoto(photo, caption=f"Магазин подписок 🛒\n\n1 день — {config.PRICES['1_day']}$\n7 дней — {config.PRICES['7_days']}$\n14 дней — {config.PRICES['14_days']}$\n30 дней — {config.PRICES['30_days']}$\n365 дней — {config.PRICES['365_days']}$\nНавсегда — {config.PRICES['infinity']}$\n\n⭐ Оплата звёздами:\n1 день — 25⭐\n7 дней — 50⭐\n30 дней — 100⭐\nНавсегда — 200⭐", parse_mode="Markdown")
                    await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=shop_markup)
            elif callback_data == 'info':
                with open("KzRegulator.jpg", "rb") as photo:
                    media = types.InputMediaPhoto(photo, caption="Информация ℹ️\n\nВыберите нужную опцию:", parse_mode="Markdown")
                    await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=info_markup)
            elif callback_data == 'promocodes':
                full_name = f"{call.from_user.first_name} {call.from_user.last_name or ''}".strip()
                if not full_name or config.BOT_TAG.lower() not in full_name.lower():
                    with open("KzRegulator.jpg", "rb") as photo:
                        media = types.InputMediaPhoto(photo, caption=f"Добавьте тег бота `{config.BOT_TAG}` в отображаемое имя.", parse_mode="Markdown")
                        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)
                    return
                user_states[user_id] = {'action': 'awaiting_promocode'}
                with open("KzRegulator.jpg", "rb") as photo:
                    media = types.InputMediaPhoto(photo, caption="Введите промокод 🎟️", parse_mode="Markdown")
                    await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)
        except Exception as e:
            logger.error(f"Ошибка в check_sub: {e}")
    else:
        await bot.answer_callback_query(call.id, "Вы не подписаны на канал! Подпишитесь и попробуйте снова. 📢")

@bot.callback_query_handler(func=lambda call: call.data == 'profile')
@ban_check
async def profile(call):
    user_id = call.from_user.id
    if not await check_channel_subscription(user_id):
        await prompt_subscription(call.message, 'profile')
        return
    is_active = await check_subscription(user_id)
    async with aiosqlite.connect('users.db') as db:
        cursor = await db.execute("SELECT subscribe FROM users WHERE user_id = ?", (user_id,))
        result = await cursor.fetchone()
        subscribe_date = result[0] if result else "1999-01-01 00:00:00"
        try:
            subscribe_date = datetime.strptime(subscribe_date, "%Y-%m-%d %H:%M:%S")
            status = f"Активна до {subscribe_date.strftime('%Y-%m-%d')} ✅" if is_active else "Не активна 😔"
        except:
            status = "Не активна 😔"
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption=f"Ваш профиль 👤\n\nID: `{user_id}`\nПодписка: {status}", parse_mode="Markdown")
        await bot.edit_message_media(media=media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'shop')
@ban_check
async def shop(call):
    user_id = call.from_user.id
    if not await check_channel_subscription(user_id):
        await prompt_subscription(call.message, 'shop')
        return
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption=f"Магазин подписок 🛒\n\n1 день — {config.PRICES['1_day']}$\n7 дней — {config.PRICES['7_days']}$\n14 дней — {config.PRICES['14_days']}$\n30 дней — {config.PRICES['30_days']}$\n365 дней — {config.PRICES['365_days']}$\nНавсегда — {config.PRICES['infinity']}$\n\n⭐ Оплата звёздами:\n1 день — 15⭐\n7 дней — 25⭐\n30 дней — 50⭐\nНавсегда — 100⭐", parse_mode="Markdown")
        await bot.edit_message_media(media=media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=shop_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'info')
@ban_check
async def info(call):
    user_id = call.from_user.id
    if not await check_channel_subscription(user_id):
        await prompt_subscription(call.message, 'info')
        return
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption="Информация ℹ️\n\nВыберите нужную опцию:", parse_mode="Markdown")
        await bot.edit_message_media(media=media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=info_markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('sub_'))
@ban_check
async def process_subscription(call):
    user_id = call.from_user.id
    if not await check_channel_subscription(user_id):
        await prompt_subscription(call.message, call.data)
        return
    sub_type = call.data.split('_')[1]
    prices = {
        '1': (config.PRICES['1_day'], "1 день", 1),
        '7': (config.PRICES['7_days'], "7 дней", 7),
        '14': (config.PRICES['14_days'], "14 дней", 14),
        '30': (config.PRICES['30_days'], "30 дней", 30),
        '365': (config.PRICES['365_days'], "365 дней", 365),
        'inf': (config.PRICES['infinity'], "Навсегда", 3650)
    }
    price, period, days = prices[sub_type]
    invoice = crypto.create_invoice(asset='USDT', amount=price)
    invoice_id = invoice['invoice_id']
    pay_url = invoice['pay_url']
    async with aiosqlite.connect('users.db') as db:
        await db.execute(
            "INSERT INTO payments (invoice_id, user_id, amount, days, status, timestamp) VALUES (?, ?, ?, ?, ?, ?)",
            (invoice_id, user_id, price, days, 'created', datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        await db.commit()
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("Оплатить 💸", url=pay_url),
        types.InlineKeyboardButton("Проверить оплату ✅", callback_data=f'check_{invoice_id}')
    )
    markup.add(back_button)
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption=f"Оплата подписки 💰\n\nТип: {period}\nСумма: {price}$\nID платежа: `{invoice_id}`\n\n1. Нажмите 'Оплатить'\n2. После оплаты нажмите 'Проверить'", parse_mode="Markdown")
        await bot.edit_message_media(media=media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('check_'))
@ban_check
async def check_payment(call):
    user_id = call.from_user.id
    if not await check_channel_subscription(user_id):
        await prompt_subscription(call.message, call.data)
        return
    invoice_id = call.data.split('_')[1]
    async with aiosqlite.connect('users.db') as db:
        cursor = await db.execute("SELECT user_id, days, amount FROM payments WHERE invoice_id = ?", (invoice_id,))
        payment = await cursor.fetchone()
        if not payment:
            await bot.answer_callback_query(call.id, "Платеж не найден!")
            return
        user_id, days, amount = payment
        try:
            invoice = crypto.get_invoices(invoice_ids=invoice_id)
            status = invoice['items'][0]['status']
            if status == "paid":
                await db.execute("UPDATE payments SET status = ? WHERE invoice_id = ?", ('paid', invoice_id))
                await db.execute("INSERT OR IGNORE INTO users (user_id, subscribe) VALUES (?, ?)", (user_id, "1999-01-01 00:00:00"))
                cursor = await db.execute("SELECT subscribe FROM users WHERE user_id = ?", (user_id,))
                current_sub = (await cursor.fetchone())[0]
                try:
                    current_date = datetime.strptime(current_sub, "%Y-%m-%d %H:%M:%S")
                    new_date = current_date + timedelta(days=days) if current_date > datetime.now() else datetime.now() + timedelta(days=days)
                except:
                    new_date = datetime.now() + timedelta(days=days)
                await db.execute("UPDATE users SET subscribe = ? WHERE user_id = ?", (new_date.strftime("%Y-%m-%d %H:%M:%S"), user_id))
                await db.commit()
                with open("KzRegulator.jpg", "rb") as photo:
                    media = types.InputMediaPhoto(photo, caption=f"Оплата подтверждена! 🎉\n\nТип: Подписка\nСумма: {amount}$ 💰", parse_mode="Markdown")
                    await bot.edit_message_media(media=media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)
                await bot.send_message(config.LOG_CHAT, f"Новая оплата 💸\n\nПользователь: `{user_id}`\nСумма: {amount}$\nТип: Подписка на {days} дней\nID платежа: `{invoice_id}`", parse_mode="Markdown")
            else:
                await bot.answer_callback_query(call.id, "Оплата не получена! Попробуйте снова.")
        except Exception as e:
            logger.error(f"Ошибка проверки оплаты: {e}")
            await bot.answer_callback_query(call.id, "Ошибка при проверке платежа!")

@bot.callback_query_handler(func=lambda call: call.data.startswith('stars_') and not call.data.startswith('stars_confirm_') and not call.data.startswith('stars_admin_'))
@ban_check
async def stars_payment_request(call):
    user_id = call.from_user.id
    if not await check_channel_subscription(user_id):
        await prompt_subscription(call.message, call.data)
        return

    parts = call.data.split('_')
    if len(parts) != 2:
        await bot.answer_callback_query(call.id, "Ошибка формата.")
        return
    sub_type = parts[1]

    star_prices = {
        '1':   (25, 1,     "1 день"),
        '7':   (50, 7,     "7 дней"),
        '30':  (100, 30,    "30 дней"),
        'inf': (200, 3650, "навсегда")
    }
    if sub_type not in star_prices:
        await bot.answer_callback_query(call.id, "Неверный тип подписки.")
        return
    stars, days, period = star_prices[sub_type]

    created_at = datetime.now(pytz.timezone('Europe/Moscow')).strftime("%Y-%m-%d %H:%M:%S")
    async with aiosqlite.connect('users.db') as db:
        cursor = await db.execute(
            "INSERT INTO stars_orders (user_id, days, status, created_at) VALUES (?, ?, ?, ?)",
            (user_id, days, 'pending', created_at)
        )
        order_id = cursor.lastrowid
        await db.commit()

    text = (
        f"▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰\n"
        f"⭐ **ОПЛАТА ЗВЁЗДАМИ**\n"
        f"▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰\n\n"
        f"📦 **Товар:** {period}\n"
        f"💎 **Стоимость:** {stars} ⭐\n\n"
        f"▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰\n"
        f"📌 **ИНСТРУКЦИЯ**\n"
        f"▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰\n\n"
        f"1️⃣ Переведите {stars} ⭐ на аккаунт\n"
        f"   @{config.STARS_RECEIVER}\n"
        f"   с комментарием: `сабка на {period}`\n\n"
        f"2️⃣ После перевода нажмите кнопку\n"
        f"   «✅ Я отправил»\n\n"
        f"3️⃣ Администратор проверит перевод\n"
        f"   и активирует подписку\n\n"
        f"▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰\n"
        f"🆔 **Номер заявки:** #{order_id}\n"
        f"▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰▰"
    )
    markup = types.InlineKeyboardMarkup()
    markup.add(
        types.InlineKeyboardButton("✅ Я отправил", callback_data=f"stars_confirm_{order_id}"),
        types.InlineKeyboardButton("❌ Отмена", callback_data="back_to_menu")
    )
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption=text, parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('stars_confirm_'))
@ban_check
async def stars_user_confirmed(call):
    try:
        order_id = int(call.data.split('_')[2])
    except:
        await bot.answer_callback_query(call.id, "Ошибка в данных заявки.")
        return
    user_id = call.from_user.id

    async with aiosqlite.connect('users.db') as db:
        cursor = await db.execute(
            "SELECT user_id, days, status FROM stars_orders WHERE id = ?",
            (order_id,)
        )
        order = await cursor.fetchone()
        if not order or order[0] != user_id:
            await bot.answer_callback_query(call.id, "Заявка не найдена uлu принадлежит не вам.")
            return
        if order[2] != 'pending':
            await bot.answer_callback_query(call.id, f"Заявка yже {order[2]}.")
            return

        await db.execute(
            "UPDATE stars_orders SET status = 'waiting_admin' WHERE id = ?",
            (order_id,)
        )
        await db.commit()
        days = order[1]

    await bot.answer_callback_query(call.id, "Заявка отправлена администратору. Ожидайте потверждение.")
    try:
        await bot.edit_message_caption(
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            caption="✅ Ваша заявка отправлена на проверку. Ожидайте активации подписки."
        )
    except:
        pass

    for admin_id in config.ADMINS:
        markup = types.InlineKeyboardMarkup()
        markup.add(
            types.InlineKeyboardButton("✅ Потвердить", callback_data=f"stars_admin_approve_{order_id}"),
            types.InlineKeyboardButton("❌ Отклонить", callback_data=f"stars_admin_reject_{order_id}")
        )
        await bot.send_message(
            admin_id,
            f"⭐ Новая заявка на оплату звездами\n"
            f"Заявка #{order_id}\n"
            f"Пользователь: `{user_id}`\n"
            f"Дней подписки: {days}\n"
            f"Действие:",
            parse_mode="Markdown",
            reply_markup=markup
        )

    try:
        await bot.send_message(
            config.LOG_CHAT,
            f"⭐ Новая заявка на оплату звездами\n"
            f"Заявка #{order_id}\n"
            f"Пользователь: `{user_id}`\n"
            f"Дней подписки: {days}\n"
            f"Статус: ожидает подтверждения администратора",
            parse_mode="Markdown"
        )
        logger.info(f"Заявка #{order_id} от {user_id} отправлена в лог-чат")
    except Exception as e:
        logger.error(f"Ошибка отправки в LOG_CHAT: {e}")

@bot.callback_query_handler(func=lambda call: call.data.startswith('stars_admin_approve_'))
async def stars_admin_approve(call):
    if call.from_user.id not in config.ADMINS:
        await bot.answer_callback_query(call.id, "Доступ запрещён.")
        return
    order_id = int(call.data.split('_')[3])

    async with aiosqlite.connect('users.db') as db:
        cursor = await db.execute(
            "SELECT user_id, days, status FROM stars_orders WHERE id = ?",
            (order_id,)
        )
        order = await cursor.fetchone()
        if not order or order[2] != 'waiting_admin':
            await bot.answer_callback_query(call.id, "Заявка не в статусе ожидания.")
            return
        user_id, days, _ = order

        await db.execute("INSERT OR IGNORE INTO users (user_id, subscribe) VALUES (?, ?)",
                         (user_id, "1999-01-01 00:00:00"))
        cursor = await db.execute("SELECT subscribe FROM users WHERE user_id = ?", (user_id,))
        current_sub = (await cursor.fetchone())[0]
        try:
            current_date = datetime.strptime(current_sub, "%Y-%m-%d %H:%M:%S")
            new_date = current_date + timedelta(days=days) if current_date > datetime.now() else datetime.now() + timedelta(days=days)
        except:
            new_date = datetime.now() + timedelta(days=days)
        await db.execute("UPDATE users SET subscribe = ? WHERE user_id = ?",
                         (new_date.strftime("%Y-%m-%d %H:%M:%S"), user_id))

        confirmed_at = datetime.now(pytz.timezone('Europe/Moscow')).strftime("%Y-%m-%d %H:%M:%S")
        await db.execute("UPDATE stars_orders SET status = 'confirmed', confirmed_at = ? WHERE id = ?",
                         (confirmed_at, order_id))
        await db.commit()

    try:
        await bot.send_message(
            user_id,
            f"⭐ Ваша оплата звездами потверждена!\n"
            f"Подписка активирована na {days} дней.\n"
            f"Спасибо за покупку подписки!"
        )
    except:
        pass

    await bot.answer_callback_query(call.id, "Заявка потверждена, подписка выдана.")
    await bot.edit_message_text(
        f"✅ Заявка #{order_id} потверждена. Пользователь {user_id} получил {days} дней.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith('stars_admin_reject_'))
async def stars_admin_reject(call):
    if call.from_user.id not in config.ADMINS:
        await bot.answer_callback_query(call.id, "Доступ запрещён.")
        return
    order_id = int(call.data.split('_')[3])

    async with aiosqlite.connect('users.db') as db:
        await db.execute("UPDATE stars_orders SET status = 'rejected' WHERE id = ?", (order_id,))
        await db.commit()
        cursor = await db.execute("SELECT user_id FROM stars_orders WHERE id = ?", (order_id,))
        user_id = (await cursor.fetchone())[0]

    try:
        await bot.send_message(user_id, f"❌ Вашa Заявка #{order_id} отклонена администратором. Попробуйте ещё раз.")
    except:
        pass

    await bot.answer_callback_query(call.id, "Заявка отклонена.")
    await bot.edit_message_text(
        f"❌ Заявка #{order_id} отклонена.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id
    )

# ====== ОСТАЛЬНЫЕ ОБРАБОТЧИКИ ======
@bot.callback_query_handler(func=lambda call: call.data == 'attack_menu')
@ban_check
async def attack_menu(call):
    user_id = call.from_user.id
    if not await check_channel_subscription(user_id):
        await prompt_subscription(call.message, 'attack_menu')
        return
    if not await check_subscription(user_id):
        await bot.answer_callback_query(call.id, "Купите подписку 🛒")
        return
    if not await can_freeze(user_id):
        await bot.answer_callback_query(call.id, f"Задержка {config.FREEZE_COOLDOWN} сек ⏳")
        return

    user_states[user_id] = {'action': 'awaiting_attack_target'}
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption="🎯 Регулация: отправь мне юзернейм виктыр", parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'promocodes')
@ban_check
async def promocodes(call):
    user_id = call.from_user.id
    if not await check_channel_subscription(user_id):
        await prompt_subscription(call.message, 'promocodes')
        return
    full_name = f"{call.from_user.first_name} {call.from_user.last_name or ''}".strip()
    if not full_name or config.BOT_TAG.lower() not in full_name.lower():
        with open("KzRegulator.jpg", "rb") as photo:
            media = types.InputMediaPhoto(photo, caption=f"Добавьте тег бота `{config.BOT_TAG}` в отображаемое имя.", parse_mode="Markdown")
            await bot.edit_message_media(media=media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)
        return
    user_states[user_id] = {'action': 'awaiting_promocode'}
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption="Введите промокод 🎟️", parse_mode="Markdown")
        await bot.edit_message_media(media=media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'back_to_menu')
@ban_check
async def back_to_menu(call):
    user_id = call.from_user.id
    if not await check_channel_subscription(user_id):
        await prompt_subscription(call.message, 'menu')
        return
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption="Добро пожаловать в меню!", parse_mode="Markdown")
        await bot.edit_message_media(media=media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=main_menu)


@bot.callback_query_handler(func=lambda call: call.data == 'manti_menu')
@ban_check
async def manti_menu(call):
    user_id = call.from_user.id
    if not await check_channel_subscription(user_id):
        await prompt_subscription(call.message, 'manti_menu')
        return
    if not await check_subscription(user_id):
        await bot.answer_callback_query(call.id, "Купите подписку 🛒")
        return
    if not await can_freeze(user_id):
        await bot.answer_callback_query(call.id, f"Задержка {config.FREEZE_COOLDOWN} сек ⏳")
        return
    user_states[user_id] = {'action': 'awaiting_manti_target'}
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo,  caption="🌀 МантиМашина: отправь юзернейм монтэкаро.", parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

# ====== АДМИНСКИЕ CALLBACK ======
@bot.callback_query_handler(func=lambda call: call.data == 'admin_set_delays')
async def admin_set_delays(call):
    if call.from_user.id not in config.ADMINS:
        await bot.answer_callback_query(call.id, "У вас нет доступа!")
        return
    user_states[call.from_user.id] = {'action': 'admin_set_delays'}
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption=f"Настройка задержек ⏱️\n\nТекущие: freeze {config.FREEZE_DELAY['min']}–{config.FREEZE_DELAY['max']} сек, cooldown {config.FREEZE_COOLDOWN} сек\n\nВведите: freeze min max или cooldown секунды", parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_broadcast')
async def admin_broadcast(call):
    if call.from_user.id not in config.ADMINS: return
    user_states[call.from_user.id] = {'action': 'admin_broadcast'}
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption="Рассылка 📬\n\nВведите сообщение:", parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_give_sub')
async def admin_give_sub(call):
    if call.from_user.id not in config.ADMINS: return
    user_states[call.from_user.id] = {'action': 'admin_give_sub'}
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption="Выдача подписки 🎁\n\nВведите ID пользователя и количество дней (через пробел):", parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_remove_sub')
async def admin_remove_sub(call):
    if call.from_user.id not in config.ADMINS: return
    user_states[call.from_user.id] = {'action': 'admin_remove_sub'}
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption="Сброс подписки 🗑️\n\nВведите ID пользователя:", parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_create_promo')
async def admin_create_promo(call):
    if call.from_user.id not in config.ADMINS: return
    user_states[call.from_user.id] = {'action': 'admin_create_promo'}
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption="Создание промокода 🎟️\n\nВведите код, количество использований и дней (через пробел):", parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_stats')
async def admin_stats(call):
    if call.from_user.id not in config.ADMINS: return
    total = await count_users()
    subs = await count_subscribed_users()
    sf, ff = await count_freezes()
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption=f"Статистика бота 📊\n\nВсего пользователей: {total} 👥\nС подпиской: {subs} ✅\nУспешных атак: {sf} ❄️\nНеуспешных: {ff} 🚫", parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_sessions')
async def admin_sessions(call):
    if call.from_user.id not in config.ADMINS:
        await bot.answer_callback_query(call.id, "У вас нет доступа!")
        return
    sessions = await load_valid_sessions()
    total = len(os.listdir(config.SESSIONS_DIR)) if os.path.exists(config.SESSIONS_DIR) else 0
    valid = len(sessions)
    invalid = total - valid
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption=f"Сессии 🔗\n\nВсего файлов: {total}\nРабочих: {valid}\nНерабочих: {invalid}\nМакс. одновременных: {config.MAX_CONCURRENT_SESSIONS}", parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_ban_user')
async def admin_ban_user_prompt(call):
    if call.from_user.id not in config.ADMINS:
        await bot.answer_callback_query(call.id, "У вас нет доступа!")
        return
    user_states[call.from_user.id] = {'action': 'admin_ban_user'}
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption="⛔ Бан пользователя\n\nВведите ID пользователя и, опционально, срок бана в часах (через пробел).\nНапример: `123456789 24`\nЕсли срок не указан — бан бессрочный.", parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_unban_user')
async def admin_unban_user_prompt(call):
    if call.from_user.id not in config.ADMINS:
        await bot.answer_callback_query(call.id, "У вас нет доступа!")
        return
    user_states[call.from_user.id] = {'action': 'admin_unban_user'}
    with open("KzRegulator.jpg", "rb") as photo:
        media = types.InputMediaPhoto(photo, caption="♻️ Разбан пользователя\n\nВведите ID пользователя:", parse_mode="Markdown")
        await bot.edit_message_media(media, chat_id=call.message.chat.id, message_id=call.message.message_id, reply_markup=back_markup)

# ====== ОБРАБОТЧИКИ СООБЩЕНИЙ ======
@bot.message_handler(func=lambda message: message.from_user.id in user_states and user_states[message.from_user.id]['action'] == 'awaiting_attack_target')
async def process_attack_target(message):
    user_id = message.from_user.id
    if not await check_channel_subscription(user_id):
        await prompt_subscription(message)
        return
    state = user_states.pop(user_id, None)
    if not state:
        return

    target_username = message.text.strip().lstrip("@")



    bot_username = config.BOT_TAG.lstrip("@").lower()
    if target_username.lower() == bot_username:
        await bot.reply_to(message, "🛡️ Этот бот находится под защитой! Регуляция невозможна.")
        return



    processing_msg = await bot.reply_to(message, "⚡️ Запуск...")
    await run_attack(user_id, target_username, processing_msg.message_id)

@bot.message_handler(func=lambda message: message.from_user.id in user_states and user_states[message.from_user.id]['action'] in [
    'admin_broadcast', 'admin_give_sub', 'admin_remove_sub', 'admin_set_delays', 'admin_create_promo', 'awaiting_promocode',
    'admin_ban_user', 'admin_unban_user', 'awaiting_manti_target'])
async def process_admin_action(message):
    user_id = message.from_user.id
    action = user_states.get(user_id, {}).get('action')
    if action is None:
        return
    if action.startswith('admin_') and user_id not in config.ADMINS:
        await bot.reply_to(message, "У вас нет доступа! 🚫")
        return
    user_states.pop(user_id, None)

    try:
        if action == 'admin_broadcast':
            async with aiosqlite.connect('users.db') as db:
                cursor = await db.execute("SELECT user_id FROM users")
                users = await cursor.fetchall()
            successful = 0
            for user in users:
                try:
                    await bot.send_message(user[0], message.text, parse_mode="Markdown")
                    successful += 1
                    await asyncio.sleep(0.1)
                except Exception as e:
                    logger.error(f"Ошибка рассылки {user[0]}: {e}")
            await bot.reply_to(message, f"Рассылка отправлена {successful} пользователям 📬")
        elif action == 'admin_give_sub':
            parts = message.text.strip().split()
            if len(parts) != 2:
                await bot.reply_to(message, "Формат: ID пользователя и количество дней (через пробел) 🚫")
                return
            target_id, days = int(parts[0]), int(parts[1])
            new_date = datetime.now() + timedelta(days=days)
            async with aiosqlite.connect('users.db') as db:
                await db.execute("INSERT OR IGNORE INTO users (user_id, subscribe) VALUES (?, ?)", (target_id, "1999-01-01 00:00:00"))
                await db.execute("UPDATE users SET subscribe = ? WHERE user_id = ?", (new_date.strftime("%Y-%m-%d %H:%M:%S"), target_id))
                await db.commit()
            await bot.reply_to(message, f"Подписка на {days} дней выдана пользователю `{target_id}` 🎁", parse_mode="Markdown")
        elif action == 'admin_remove_sub':
            target_id = int(message.text.strip())
            async with aiosqlite.connect('users.db') as db:
                await db.execute("UPDATE users SET subscribe = ? WHERE user_id = ?", ("1999-01-01 00:00:00", target_id))
                await db.commit()
            await bot.reply_to(message, f"Подписка сброшена для пользователя `{target_id}` 🗑️", parse_mode="Markdown")
        elif action == 'admin_set_delays':
            parts = message.text.strip().split()
            if parts[0] == 'cooldown':
                duration = int(parts[1])
                if duration < 0 or duration > 3600:
                    await bot.reply_to(message, "Задержка должна быть 0–3600 сек! 🚫")
                    return
                async with aiosqlite.connect('users.db') as db:
                    await db.execute("UPDATE settings SET freeze_cooldown = ? WHERE id = 1", (duration,))
                    await db.commit()
                config.FREEZE_COOLDOWN = duration
                await bot.reply_to(message, f"Задержка между задачами установлена: {duration} сек ⏱️")
                await bot.send_message(config.LOG_CHAT, f"Обновлена задержка между задачами ⏱️\n\nАдмин: `{user_id}`\nЗадержка: {duration} сек", parse_mode="Markdown")
            elif parts[0] == 'freeze':
                min_d, max_d = float(parts[1]), float(parts[2])
                if min_d < 0 or max_d < min_d or max_d > 10:
                    await bot.reply_to(message, "Задержки должны быть 0–10 сек, и min <= max! 🚫")
                    return
                async with aiosqlite.connect('users.db') as db:
                    await db.execute("UPDATE settings SET freeze_min_delay = ?, freeze_max_delay = ? WHERE id = 1", (min_d, max_d))
                    await db.commit()
                config.FREEZE_DELAY['min'] = min_d
                config.FREEZE_DELAY['max'] = max_d
                await bot.reply_to(message, f"Задержки заморозки установлены: {min_d}–{max_d} сек ⏱️")
                await bot.send_message(config.LOG_CHAT, f"Обновлены задержки заморозки ❄️\n\nАдмин: `{user_id}`\nДиапазон: {min_d}–{max_d} сек", parse_mode="Markdown")
            else:
                await bot.reply_to(message, "Неверный тип задержки! Используйте: freeze или cooldown 🚫")
        elif action == 'admin_create_promo':
            parts = message.text.strip().split()
            if len(parts) != 3:
                await bot.reply_to(message, "Формат: промокод использования дни 🚫")
                return
            code, uses_left, days = parts[0], int(parts[1]), int(parts[2])
            async with aiosqlite.connect('users.db') as db:
                await db.execute("INSERT OR REPLACE INTO promocodes (code, uses_left, days) VALUES (?, ?, ?)", (code, uses_left, days))
                await db.commit()
            await bot.reply_to(message, f"Промокод `{code}` создан: {uses_left} использований, {days} дней 🎟️")
        elif action == 'awaiting_promocode':
            full_name = f"{message.from_user.first_name} {message.from_user.last_name or ''}".strip()
            if not full_name or config.BOT_TAG.lower() not in full_name.lower():
                await bot.reply_to(message, f"Добавьте тег бота `{config.BOT_TAG}` в никнейм.", parse_mode="Markdown")
                return
            code = message.text.strip()
            async with aiosqlite.connect('users.db') as db:
                cursor = await db.execute("SELECT 1 FROM promocode_usages WHERE user_id = ? AND code = ?", (user_id, code))
                if await cursor.fetchone():
                    await bot.reply_to(message, "Вы уже использовали этот промокод! 🚫")
                    return
                cursor = await db.execute("SELECT uses_left, days FROM promocodes WHERE code = ?", (code,))
                result = await cursor.fetchone()
                if not result or result[0] <= 0:
                    await bot.reply_to(message, "Неверный или исчерпанный промокод! 🚫")
                    return
                uses_left, days = result
                new_uses = uses_left - 1
                await db.execute("UPDATE promocodes SET uses_left = ? WHERE code = ?", (new_uses, code))
                await db.execute("INSERT INTO promocode_usages (user_id, code) VALUES (?, ?)", (user_id, code))
                await db.execute("INSERT OR IGNORE INTO users (user_id, subscribe) VALUES (?, ?)", (user_id, "1999-01-01 00:00:00"))
                cursor = await db.execute("SELECT subscribe FROM users WHERE user_id = ?", (user_id,))
                current_sub = (await cursor.fetchone())[0]
                try:
                    current_date = datetime.strptime(current_sub, "%Y-%m-%d %H:%M:%S")
                    new_date = current_date + timedelta(days=days) if current_date > datetime.now() else datetime.now() + timedelta(days=days)
                except:
                    new_date = datetime.now() + timedelta(days=days)
                await db.execute("UPDATE users SET subscribe = ? WHERE user_id = ?", (new_date.strftime("%Y-%m-%d %H:%M:%S"), user_id))
                await db.commit()
            await bot.reply_to(message, f"Промокод успешно активирован! 🎉 вам выдана подписка на {days} дней.")
            await bot.send_message(config.LOG_CHAT, f"Промокод активирован 🎟️\n\nПользователь: `{user_id}`\nКод: `{code}`\nДней: {days}\nОсталось использований: {new_uses}", parse_mode="Markdown")
        elif action == 'admin_ban_user':
            parts = message.text.strip().split()
            if len(parts) < 1 or len(parts) > 2:
                await bot.reply_to(message, "Формат: ID [часы]")
                return
            target_id = int(parts[0])
            hours = int(parts[1]) if len(parts) == 2 else None
            reason = f"Banned by admin {user_id}"
            await ban_user(target_id, reason, duration_hours=hours)
            duration_str = f"на {hours} часов" if hours else "навсегда"
            await bot.reply_to(message, f"Пользователь `{target_id}` забанен {duration_str} ⛔", parse_mode="Markdown")
            await bot.send_message(config.LOG_CHAT, f"Пользователь забанен ⛔\nАдмин: `{user_id}`\nПользователь: `{target_id}`\nСрок: {duration_str}", parse_mode="Markdown")
        elif action == 'admin_unban_user':
            target_id = int(message.text.strip())
            await unban_user(target_id)
            await bot.reply_to(message, f"Пользователь `{target_id}` разбанен ♻️", parse_mode="Markdown")
            await bot.send_message(config.LOG_CHAT, f"Пользователь разбанен ♻️\nАдмин: `{user_id}`\nПользователь: `{target_id}`", parse_mode="Markdown")
        elif action == 'awaiting_manti_target':
            user_id = message.from_user.id
            if not await check_channel_subscription(user_id):
                await prompt_subscription(message)
                return
            state = user_states.pop(user_id, None)
            target_username = message.text.strip().lstrip("@")
            bot_username = config.BOT_TAG.lstrip("@").lower()
            if target_username.lower() == bot_username:
                await bot.reply_to(message, "🛡️ Этот бот находится под защитой!")
                return
            processing_msg = await bot.reply_to(message, "⚡️ Запуск MantiМашина...")
            await run_manti_attack(user_id, target_username, processing_msg.message_id)


    except Exception as e:
        logger.error(f"Ошибка при обработке действия {action}: {e}")
        await bot.reply_to(message, f"Ошибка: {str(e)[:100]} 🚫", parse_mode="Markdown")
@bot.message_handler(content_types=['text'])
async def handle_text(message):
    await bot.reply_to(message, "К сожалению я не знаю такую команду!", parse_mode="Markdown")

# ====== ЗАПУСК ======
async def main():
    await init_db()
    await load_freeze_delays()
    logger.info("Игровой бот запущен!")
    try:
        await bot.polling(none_stop=True, interval=0)
    except Exception as e:
        logger.error(f"Ошибка в polling: {e}")
        await asyncio.sleep(5)
        await main()

if __name__ == '__main__':
    asyncio.run(main())
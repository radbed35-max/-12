import logging
import os
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    ConversationHandler,
    filters,
    CallbackQueryHandler
)

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Конфигурация
TOKEN = "8494495529:AAFIG5dL_NfQbi55-_QxwUtM30uO69QWMNE"
ADMIN_IDS = [6620385107]  # Добавьте ID админов, если нужно

# Папки для хранения данных
SCREENSHOTS_DIR = "screenshots"
DATA_FILE = "submissions.txt"
os.makedirs(SCREENSHOTS_DIR, exist_ok=True)

# Состояния для ConversationHandler
WAITING_FOR_NICKNAME, WAITING_FOR_BANK, WAITING_FOR_RATING, WAITING_FOR_SCREENSHOTS = range(4)

# Хранилище временных данных
user_data_store = {}

# Команда /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    
    keyboard = [
        [InlineKeyboardButton("Отправить отчет", callback_data="submit_report")],
        [InlineKeyboardButton("Помощь", callback_data="help")]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(
        f"Привет, {user.first_name}!\n\n"
        f"Это бот для сбора отчетов по рейтингу из игры.\n\n"
        f"Требования к отчету:\n"
        f"1. 2 скриншота с командой /time\n"
        f"2. Заполненная текстовая информация\n\n"
        f"Пример никнейма: Rick_Romankov или Rick_Black\n\n"
        f"Нажмите кнопку ниже, чтобы начать отправку отчета.\n"
        f"В любой момент можно отменить отправку командой /cancel",
        reply_markup=reply_markup
    )

# Команда /help
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = """
Инструкция по отправке отчета:

1. Скриншоты:
   - Скриншот №1: общий рейтинг игроков за день (/time)
   - Скриншот №2: личная карточка с рейтингом (/time)

2. Текстовая информация:
   Ваш ник:
   Банковский счет:
   - Сколько рейтинга сделали:
   - Топ дня(Если заняли топ дня):
   - Топ недели(Если заняли топ недели):

3. Пример никнейма: Rick_Romankov или Rick_Black

4. Процесс отправки:
   - Нажмите "Отправить отчет" или используйте /report
   - Заполните все поля по очереди
   - Отправьте 2 скриншота
   - Укажите дополнительную информацию о топах

5. Команды:
   /start - Начать работу
   /report - Начать отправку отчета
   /help - Эта справка
   /cancel - Отменить текущую отправку отчета
   /getmyid - Получить свой ID (для админов)

Важно: Скриншоты должны быть четкими, чтобы было видно рейтинг и никнеймы.
Отправку можно отменить в любой момент командой /cancel
    """
    await update.message.reply_text(help_text)

# Команда для получения ID
async def getmyid(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда для получения ID пользователя"""
    user = update.effective_user
    
    info_message = (
        f"Ваши данные для бота:\n\n"
        f"User ID: {user.id}\n"
        f"Имя: {user.first_name}\n"
        f"Username: @{user.username if user.username else 'отсутствует'}\n\n"
        f"Чтобы стать администратором:\n"
        f"1. Откройте файл бота\n"
        f"2. Найдите строку с ADMIN_IDS = []\n"
        f"3. Добавьте ваш ID: ADMIN_IDS = [{user.id}]\n"
        f"4. Перезапустите бота"
    )
    
    await update.message.reply_text(info_message)

# Проверка прав администратора
async def check_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Проверка, является ли пользователь администратором"""
    user_id = update.effective_user.id
    
    if user_id in ADMIN_IDS:
        await update.message.reply_text(
            "Вы администратор этого бота!\n"
            "Доступны команды: /view, /stats"
        )
    else:
        admin_list = ', '.join(str(id) for id in ADMIN_IDS) if ADMIN_IDS else 'не назначены'
        await update.message.reply_text(
            f"Вы не администратор.\n"
            f"Ваш ID: {user_id}\n"
            f"Текущие админы: {admin_list}"
        )

# Начало отправки отчета
async def start_report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.callback_query:
        query = update.callback_query
        await query.answer()
        chat_id = query.message.chat_id
        await context.bot.send_message(chat_id=chat_id, text="Начинаем отправку отчета...")
    elif update.message:
        chat_id = update.message.chat_id
    else:
        return ConversationHandler.END
    
    user_data_store[chat_id] = {
        'step': 'nickname',
        'data': {},
        'screenshots': []
    }
    
    await context.bot.send_message(
        chat_id=chat_id,
        text="Шаг 1 из 5\n\nВведите ваш игровой ник (например: Rick_Romankov или Rick_Black):"
    )
    
    return WAITING_FOR_NICKNAME

# Обработка ника
async def process_nickname(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    nickname = update.message.text.strip()
    
    if chat_id not in user_data_store:
        await update.message.reply_text("Сессия истекла. Начните заново с /report")
        return ConversationHandler.END
    
    # Проверка формата ника (опционально)
    if not nickname or len(nickname) < 3:
        await update.message.reply_text("Пожалуйста, введите корректный ник (минимум 3 символа). Пример: Rick_Romankov")
        return WAITING_FOR_NICKNAME
    
    user_data_store[chat_id]['data']['nickname'] = nickname
    user_data_store[chat_id]['step'] = 'bank'
    
    await update.message.reply_text(
        f"Ник '{nickname}' сохранен!\n\n"
        "Шаг 2 из 5\n"
        "Введите сумму на банковском счету (только цифры):"
    )
    
    return WAITING_FOR_BANK

# Обработка банковского счета
async def process_bank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    bank_account = update.message.text.strip()
    
    if chat_id not in user_data_store:
        await update.message.reply_text("Сессия истекла. Начните заново с /report")
        return ConversationHandler.END
    
    # Проверка что это число
    if not bank_account.replace(',', '').replace('.', '').isdigit():
        await update.message.reply_text("Пожалуйста, введите число (только цифры). Например: 10000")
        return WAITING_FOR_BANK
    
    user_data_store[chat_id]['data']['bank_account'] = bank_account
    user_data_store[chat_id]['step'] = 'rating'
    
    await update.message.reply_text(
        f"Банковский счет '{bank_account}' сохранен!\n\n"
        "Шаг 3 из 5\n"
        "Введите сколько рейтинга сделали (только цифры):"
    )
    
    return WAITING_FOR_RATING

# Обработка рейтинга
async def process_rating(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    rating = update.message.text.strip()
    
    if chat_id not in user_data_store:
        await update.message.reply_text("Сессия истекла. Начните заново с /report")
        return ConversationHandler.END
    
    # Проверка что это число
    if not rating.replace(',', '').replace('.', '').isdigit():
        await update.message.reply_text("Пожалуйста, введите число (только цифры). Например: 1500")
        return WAITING_FOR_RATING
    
    user_data_store[chat_id]['data']['rating_done'] = rating
    user_data_store[chat_id]['step'] = 'screenshots'
    
    await update.message.reply_text(
        f"Рейтинг '{rating}' сохранен!\n\n"
        "Шаг 4 из 5\n"
        "Теперь отправьте 2 скриншота с командой /time:\n\n"
        "1. Общий рейтинг игроков за день\n"
        "2. Личная карточка с рейтингом\n\n"
        "Отправляйте скриншоты по одному, в хорошем качестве.\n"
        "Для отмены отправьте /cancel"
    )
    
    return WAITING_FOR_SCREENSHOTS

# Обработка скриншотов
async def process_screenshots(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    
    if chat_id not in user_data_store:
        await update.message.reply_text("Сессия истекла. Начните заново с /report")
        return ConversationHandler.END
    
    if not update.message.photo:
        await update.message.reply_text("Пожалуйста, отправьте скриншот (фото). Для отмены отправьте /cancel")
        return WAITING_FOR_SCREENSHOTS
    
    photo = update.message.photo[-1]
    file_id = photo.file_id
    
    user_data_store[chat_id]['screenshots'].append(file_id)
    screenshot_count = len(user_data_store[chat_id]['screenshots'])
    
    if screenshot_count == 1:
        await update.message.reply_text(
            "Первый скриншот получен!\n"
            "Теперь отправьте второй скриншот (личная карточка с /time)."
        )
        return WAITING_FOR_SCREENSHOTS
    
    elif screenshot_count == 2:
        await update.message.reply_text("Второй скриншот получен!")
        await show_confirmation(update, context)
        return ConversationHandler.END

# Показ подтверждения
async def show_confirmation(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    user_data = user_data_store[chat_id]
    
    confirmation_text = f"""
Все данные получены!

Ваш отчет:

Ник: {user_data['data']['nickname']}
Банковский счет: {user_data['data']['bank_account']}
Сделано рейтинга: {user_data['data']['rating_done']}
Скриншотов: 2 шт.

Дополнительно укажите:
- Топ дня (если заняли):
- Топ недели (если заняли):

---
Шаг 5 из 5
Укажите доп. информацию (или напишите "нет", если не заняли):
"""
    
    await update.message.reply_text(confirmation_text)
    
    user_data['step'] = 'additional_info'

# Команда /report (альтернативный способ начать)
async def report_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Начинаем отправку отчета...")
    return await start_report(update, context)

# Сохранение данных после получения доп. информации
async def save_complete_report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.message.chat_id
    
    if chat_id not in user_data_store:
        return
    
    user_data = user_data_store[chat_id]
    additional_info = update.message.text.strip()
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    username = update.effective_user.username if update.effective_user.username else "без username"
    
    # Определяем топы
    top_day = "Не занял"
    top_week = "Не занял"
    
    if additional_info.lower() != "нет":
        if "топ дня" in additional_info.lower():
            top_day = additional_info
        if "топ недели" in additional_info.lower():
            top_week = additional_info
    
    report = f"""
Новый отчет - {timestamp}
Отправитель: @{username} (ID: {chat_id})

Данные отчета:
Ваш ник: {user_data['data']['nickname']}
Банковский счет: {user_data['data']['bank_account']}
- Сколько рейтинга сделали: {user_data['data']['rating_done']}
- Топ дня: {top_day}
- Топ недели: {top_week}

Скриншоты:
ID скриншотов: {', '.join(user_data['screenshots'])}
"""
    
    try:
        with open(DATA_FILE, 'a', encoding='utf-8') as f:
            f.write(report + "\n" + "="*50 + "\n\n")
    except Exception as e:
        logger.error(f"Ошибка записи в файл: {e}")
        await update.message.reply_text("Ошибка сохранения отчета. Попробуйте еще раз.")
        return
    
    await update.message.reply_text(
        "Отчет успешно сохранен!\n\n"
        "Ваши данные и скриншоты получены и записаны.\n"
        "Спасибо за отчет!"
    )
    
    if ADMIN_IDS:
        for admin_id in ADMIN_IDS:
            try:
                await context.bot.send_message(
                    chat_id=admin_id,
                    text=report
                )
                for screenshot_id in user_data['screenshots']:
                    await context.bot.send_photo(
                        chat_id=admin_id,
                        photo=screenshot_id,
                        caption=f"Скриншот от @{username}"
                    )
            except Exception as e:
                logger.error(f"Ошибка отправки админу {admin_id}: {e}")
    
    if chat_id in user_data_store:
        del user_data_store[chat_id]

# Команда /view для просмотра отчетов (только для админов)
async def view_reports(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("Эта команда только для администраторов.")
        return
    
    if not os.path.exists(DATA_FILE):
        await update.message.reply_text("Отчетов пока нет.")
        return
    
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if len(content) > 4000:
            parts = [content[i:i+4000] for i in range(0, len(content), 4000)]
            for i, part in enumerate(parts, 1):
                await update.message.reply_text(f"Часть {i}:\n\n{part}")
        else:
            await update.message.reply_text(f"Все отчеты:\n\n{content}")
    except Exception as e:
        logger.error(f"Ошибка чтения файла: {e}")
        await update.message.reply_text("Ошибка чтения файла отчетов.")

# Команда /stats для статистики
async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id not in ADMIN_IDS:
        await update.message.reply_text("Эта команда только для администраторов.")
        return
    
    if not os.path.exists(DATA_FILE):
        await update.message.reply_text("Отчетов пока нет.")
        return
    
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            content = f.read()
            reports = content.count("Новый отчет")
    except Exception as e:
        logger.error(f"Ошибка чтения файла: {e}")
        await update.message.reply_text("Ошибка чтения файла отчетов.")
        return
    
    await update.message.reply_text(
        f"Статистика отчетов:\n\n"
        f"Всего отчетов: {reports}\n"
        f"Активных сессий: {len(user_data_store)}\n"
        f"Файл с отчетами: {DATA_FILE}\n"
        f"Папка скриншотов: {SCREENSHOTS_DIR}/"
    )

# Обработка кнопок
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == "submit_report":
        await start_report(update, context)
    elif query.data == "help":
        await help_command_from_button(update, context)

# Обработка кнопки помощи (отдельная функция)
async def help_command_from_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    help_text = """
Инструкция по отправке отчета:

1. Скриншоты:
   - Скриншот №1: общий рейтинг игроков за день (/time)
   - Скриншот №2: личная карточка с рейтингом (/time)

2. Текстовая информация:
   Ваш ник:
   Банковский счет:
   - Сколько рейтинга сделали:
   - Топ дня(Если заняли топ дня):
   - Топ недели(Если заняли топ недели):

3. Пример никнейма: Rick_Romankov или Rick_Black

4. Процесс отправки:
   - Нажмите "Отправить отчет" или используйте /report
   - Заполните все поля по очереди
   - Отправьте 2 скриншота
   - Укажите дополнительную информацию о топах

5. Команды:
   /start - Начать работу
   /report - Начать отправку отчета
   /help - Эта справка
   /cancel - Отменить текущую отправку отчета
   /getmyid - Получить свой ID (для админов)

Важно: Скриншоты должны быть четкими, чтобы было видно рейтинг и никнеймы.
Отправку можно отменить в любой момент командой /cancel
    """
    
    await query.edit_message_text(help_text)

# Отмена - исправленная версия
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id in user_data_store:
        del user_data_store[user_id]
        await update.message.reply_text(
            "Отправка отчета отменена.\n"
            "Для начала новой отправки используйте /report или кнопку 'Отправить отчет'"
        )
    else:
        await update.message.reply_text(
            "Нет активной отправки для отмены.\n"
            "Для начала отправки используйте /report"
        )
    
    return ConversationHandler.END

# Основная функция
def main():
    application = Application.builder().token(TOKEN).build()
    
    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler('report', start_report),
            CommandHandler('start', start),
        ],
        states={
            WAITING_FOR_NICKNAME: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_nickname),
                CommandHandler('cancel', cancel)
            ],
            WAITING_FOR_BANK: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_bank),
                CommandHandler('cancel', cancel)
            ],
            WAITING_FOR_RATING: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, process_rating),
                CommandHandler('cancel', cancel)
            ],
            WAITING_FOR_SCREENSHOTS: [
                MessageHandler(filters.PHOTO, process_screenshots),
                CommandHandler('cancel', cancel)
            ],
        },
        fallbacks=[
            CommandHandler('cancel', cancel),
            CommandHandler('help', help_command),
            CommandHandler('start', start)
        ],
    )
    
    application.add_handler(conv_handler)
    application.add_handler(CommandHandler('help', help_command))
    application.add_handler(CommandHandler('view', view_reports))
    application.add_handler(CommandHandler('stats', stats))
    application.add_handler(CommandHandler('getmyid', getmyid))
    application.add_handler(CommandHandler('checkadmin', check_admin))
    application.add_handler(CommandHandler('cancel', cancel))
    application.add_handler(CallbackQueryHandler(button_handler))
    
    application.add_handler(MessageHandler(
        filters.TEXT & ~filters.COMMAND,
        save_complete_report
    ))
    
    print("Бот для сбора отчетов запущен...")
    print("Токен бота:", TOKEN)
    print("Админы:", ADMIN_IDS)
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
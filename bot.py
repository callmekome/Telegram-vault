import os
import json
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    CallbackQueryHandler,
    filters,
)

import os
TOKEN = os.getenv("8722171522:AAEzeNkWDUw9yqAAmVvMA1LuNb1LKeT_lvc")
DATA_FILE = "vault_files.json"

user_states = {}


def load_data():
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                return data
            return {}
    except:
        return {}


def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def get_user_key(update: Update):
    return str(update.effective_user.id)


def get_user_files(update: Update):
    data = load_data()
    user_key = get_user_key(update)

    if user_key not in data:
        data[user_key] = []

    return data, user_key, data[user_key]


def main_menu():
    keyboard = [
        ["➕ Add File", "📂 My Files"],
        ["🔎 Find File", "📥 Get File"],
        ["🗑 Delete File", "❌ Cancel"],
        ["ℹ️ Help"],
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Welcome to Vault Bot 📁\n\n"
        "Tap ➕ Add File to save a file with your own custom name.\n\n"
        "Commands:\n"
        "/files - list your saved files\n"
        "/find <name> - search for your file\n"
        "/get <filename> - get your file back\n"
        "/delete <filename> - delete your saved file",
        reply_markup=main_menu()
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "How to use this bot:\n\n"
        "1. Tap ➕ Add File\n"
        "2. Send the name you want to save the file as\n"
        "3. Send the actual file\n"
        "4. The bot saves it with that name\n\n"
        "Commands:\n"
        "/files\n"
        "/find filename\n"
        "/get filename\n"
        "/delete filename\n"
        "/cancel",
        reply_markup=main_menu()
    )


async def cancel_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_states.pop(user_id, None)

    await update.message.reply_text(
        "Cancelled.",
        reply_markup=main_menu()
    )


async def list_files(update: Update, context: ContextTypes.DEFAULT_TYPE):
    _, _, user_files = get_user_files(update)

    if not user_files:
        await update.message.reply_text(
            "Your vault is empty.",
            reply_markup=main_menu()
        )
        return

    lines = [f"• {item['name']}" for item in user_files[:50]]

    await update.message.reply_text(
        "Your saved files:\n\n" + "\n".join(lines),
        reply_markup=main_menu()
    )


async def find_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Use:\n/find filename",
            reply_markup=main_menu()
        )
        return

    search_text = " ".join(context.args).lower()
    _, _, user_files = get_user_files(update)

    matches = [item["name"] for item in user_files if search_text in item["name"].lower()]

    if not matches:
        await update.message.reply_text(
            "No matching file found in your vault.",
            reply_markup=main_menu()
        )
        return

    await update.message.reply_text(
        "Matching files:\n\n" + "\n".join(f"• {name}" for name in matches[:20]),
        reply_markup=main_menu()
    )


async def get_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Use:\n/get filename",
            reply_markup=main_menu()
        )
        return

    search_text = " ".join(context.args).lower()
    _, _, user_files = get_user_files(update)

    for item in user_files:
        if item["name"].lower() == search_text:
            file_type = item.get("type", "document")

            if file_type == "photo":
                await update.message.reply_photo(photo=item["file_id"])
            elif file_type == "video":
                await update.message.reply_video(video=item["file_id"])
            elif file_type == "audio":
                await update.message.reply_audio(audio=item["file_id"])
            else:
                await update.message.reply_document(document=item["file_id"])
            return

    await update.message.reply_text(
        "File not found in your vault.",
        reply_markup=main_menu()
    )


async def delete_file(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text(
            "Use:\n/delete filename",
            reply_markup=main_menu()
        )
        return

    search_text = " ".join(context.args).lower()
    data, user_key, user_files = get_user_files(update)

    new_user_files = [item for item in user_files if item["name"].lower() != search_text]

    if len(new_user_files) == len(user_files):
        await update.message.reply_text(
            "File not found in your vault.",
            reply_markup=main_menu()
        )
        return

    data[user_key] = new_user_files
    save_data(data)

    await update.message.reply_text(
        "🗑 File removed from your vault.",
        reply_markup=main_menu()
    )


async def handle_named_add_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_states[user_id] = {"step": "waiting_for_custom_name"}

    await update.message.reply_text(
        "Send the name you want to save the file as.\n\n"
        "Example:\nmy assignment.pdf",
        reply_markup=main_menu()
    )


async def show_file_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    _, _, user_files = get_user_files(update)

    if not user_files:
        await update.message.reply_text(
            "No files in your vault.",
            reply_markup=main_menu()
        )
        return

    buttons = []
    for item in user_files[:20]:
        buttons.append([
            InlineKeyboardButton(item["name"], callback_data=f"get|{item['name']}")
        ])

    keyboard = InlineKeyboardMarkup(buttons)

    await update.message.reply_text(
        "Tap a file to get it:",
        reply_markup=keyboard
    )


async def handle_button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data

    if data.startswith("get|"):
        file_name = data.split("|", 1)[1].lower()

        _, _, user_files = get_user_files(update)

        for item in user_files:
            if item["name"].lower() == file_name:
                file_type = item.get("type", "document")

                if file_type == "photo":
                    await query.message.reply_photo(photo=item["file_id"])
                elif file_type == "video":
                    await query.message.reply_video(video=item["file_id"])
                elif file_type == "audio":
                    await query.message.reply_audio(audio=item["file_id"])
                else:
                    await query.message.reply_document(document=item["file_id"])
                return

        await query.message.reply_text("File not found.")


async def save_record(update: Update, file_type: str, original_name: str, file_id: str, mime_type: str):
    user_id = update.effective_user.id

    if user_id in user_states and user_states[user_id].get("step") == "waiting_for_file":
        saved_name = user_states[user_id].get("custom_name", original_name)
        user_states.pop(user_id, None)
    else:
        saved_name = original_name

    data, user_key, user_files = get_user_files(update)

    user_files = [item for item in user_files if item["name"].lower() != saved_name.lower()]

    user_files.append({
        "type": file_type,
        "name": saved_name,
        "file_id": file_id,
        "mime_type": mime_type
    })

    data[user_key] = user_files
    save_data(data)

    await update.message.reply_text(
        f"✅ Saved to your vault\n"
        f"Saved name: {saved_name}\n"
        f"Original file: {original_name}",
        reply_markup=main_menu()
    )


async def handle_document(update: Update, context: ContextTypes.DEFAULT_TYPE):
    document = update.message.document
    await save_record(
        update,
        "document",
        document.file_name,
        document.file_id,
        document.mime_type or "document"
    )


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    photo = update.message.photo[-1]
    original_name = f"photo_{update.message.message_id}.jpg"
    await save_record(
        update,
        "photo",
        original_name,
        photo.file_id,
        "image/jpeg"
    )


async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    video = update.message.video
    original_name = video.file_name or f"video_{update.message.message_id}.mp4"
    await save_record(
        update,
        "video",
        original_name,
        video.file_id,
        video.mime_type or "video/mp4"
    )


async def handle_audio(update: Update, context: ContextTypes.DEFAULT_TYPE):
    audio = update.message.audio
    original_name = audio.file_name or f"audio_{update.message.message_id}.mp3"
    await save_record(
        update,
        "audio",
        original_name,
        audio.file_id,
        audio.mime_type or "audio/mpeg"
    )


async def handle_text_buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text.strip()
    text_lower = text.lower()

    # buttons first
    if text_lower == "➕ add file":
        await handle_named_add_start(update, context)
        return

    if text_lower == "📂 my files":
        await list_files(update, context)
        return

    if text_lower == "🔎 find file":
        await update.message.reply_text(
            "Use:\n/find filename",
            reply_markup=main_menu()
        )
        return

    if text_lower == "📥 get file":
        await show_file_buttons(update, context)
        return

    if text_lower == "🗑 delete file":
        await update.message.reply_text(
            "Use:\n/delete filename",
            reply_markup=main_menu()
        )
        return

    if text_lower == "❌ cancel":
        await cancel_action(update, context)
        return

    if text_lower == "ℹ️ help":
        await help_command(update, context)
        return

    # step flow after buttons
    if user_id in user_states and user_states[user_id].get("step") == "waiting_for_custom_name":
        custom_name = text

        if not custom_name:
            await update.message.reply_text(
                "Please send a valid file name.",
                reply_markup=main_menu()
            )
            return

        user_states[user_id] = {
            "step": "waiting_for_file",
            "custom_name": custom_name
        }

        await update.message.reply_text(
            f"Okay ✅\nNow send the file.\nIt will be saved as:\n{custom_name}",
            reply_markup=main_menu()
        )
        return

    await update.message.reply_text(
        "Use ➕ Add File to save a file, or /help for commands.",
        reply_markup=main_menu()
    )


def main():
    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("files", list_files))
    app.add_handler(CommandHandler("find", find_file))
    app.add_handler(CommandHandler("get", get_file))
    app.add_handler(CommandHandler("delete", delete_file))
    app.add_handler(CommandHandler("cancel", cancel_action))

    app.add_handler(MessageHandler(filters.Document.ALL, handle_document))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.VIDEO, handle_video))
    app.add_handler(MessageHandler(filters.AUDIO, handle_audio))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_buttons))
    app.add_handler(CallbackQueryHandler(handle_button_click))

    print("Vault bot is running...")
    app.run_polling()


if __name__ == "__main__":
    main()
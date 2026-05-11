from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import (
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)

from app.helpers.constants import STATUS
from app.helpers.task import (
    find_task_by_id,
    format_task,
    format_task_detail,
    generate_task_id,
    get_rows_with_index,
    get_user_data,
    is_owner,
)
from app.services.spreadsheet import append_task, update_cell_by_header

ADD_TUGAS, ADD_DETAIL, ADD_DEADLINE, ADD_OUTPUT = range(4)
UPDATE_STATUS = 10


def _get_sheet(context):
    return context.application.bot_data["sheet"]


async def _get_user_or_reply(update):
    if update.message is None:
        return None

    user = update.effective_user
    if user is None:
        return None

    data = get_user_data(user.id)
    if not data:
        await update.message.reply_text("User tidak terdaftar")
        return None

    return {"user_id": user.id, **data}


async def start(update, context):
    if update.message is None:
        return

    await update.message.reply_text(
        "Command: /add, /update T001, /next T001 isi next todo, /mytask"
    )


async def add_start(update, context):
    user = await _get_user_or_reply(update)
    if not user:
        return ConversationHandler.END

    context.user_data["add"] = {
        "user_id": user["user_id"],
        "nama": user["nama"],
        "divisi": user["divisi"],
        "tugas": "",
        "detail": "",
        "deadline": "",
        "output": "",
    }

    await update.message.reply_text("Tugas?")
    return ADD_TUGAS


async def add_tugas(update, context):
    context.user_data["add"]["tugas"] = (update.message.text or "").strip()
    await update.message.reply_text("Detail Tugas?")
    return ADD_DETAIL


async def add_detail(update, context):
    context.user_data["add"]["detail"] = (update.message.text or "").strip()
    await update.message.reply_text("Deadline? (YYYY-MM-DD)")
    return ADD_DEADLINE


async def add_deadline(update, context):
    add_data = context.user_data["add"]
    add_data["deadline"] = (update.message.text or "").strip()

    if add_data["divisi"] == "Bisnis":
        await update.message.reply_text("Output?")
        return ADD_OUTPUT

    add_data["output"] = "-"
    return await _add_finalize(update, context)


async def add_output(update, context):
    context.user_data["add"]["output"] = (update.message.text or "").strip()
    return await _add_finalize(update, context)


async def _add_finalize(update, context):
    sheet = _get_sheet(context)
    add_data = context.user_data.get("add", {})

    task_id = await generate_task_id(sheet)
    await append_task(
        sheet,
        {
            "User ID": add_data.get("user_id"),
            "Task ID": task_id,
            "Nama": add_data.get("nama"),
            "Divisi": add_data.get("divisi"),
            "Tugas": add_data.get("tugas"),
            "Detail Tugas": add_data.get("detail"),
            "Output": add_data.get("output"),
            "Deadline": add_data.get("deadline"),
            "Status": "Todo",
            "Next To Do": "-",
        },
    )

    context.user_data.pop("add", None)
    await update.message.reply_text(f"Task {task_id} berhasil ditambahkan")
    return ConversationHandler.END


async def update_start(update, context):
    user = await _get_user_or_reply(update)
    if not user:
        return ConversationHandler.END

    if not context.args:
        await update.message.reply_text("Format salah. Contoh: /update T001")
        return ConversationHandler.END

    task_id = context.args[0].strip()
    sheet = _get_sheet(context)
    row = await find_task_by_id(sheet, task_id)

    if not row:
        await update.message.reply_text("Task ID tidak ditemukan")
        return ConversationHandler.END

    if not is_owner(row, user["user_id"]):
        await update.message.reply_text("Task bukan milik Anda")
        return ConversationHandler.END

    context.user_data["update"] = {"row": row}

    await update.message.reply_text(format_task_detail(row))
    await update.message.reply_text(
        "Pilih status:",
        reply_markup=ReplyKeyboardMarkup(
            [[status] for status in STATUS],
            one_time_keyboard=True,
            resize_keyboard=True,
        ),
    )

    return UPDATE_STATUS


async def update_status(update, context):
    status = (update.message.text or "").strip()
    if status not in STATUS:
        await update.message.reply_text(
            f"Status tidak valid. Pilih salah satu: {', '.join(STATUS)}"
        )
        return UPDATE_STATUS

    sheet = _get_sheet(context)
    row = context.user_data.get("update", {}).get("row")
    if not row:
        return ConversationHandler.END

    await update_cell_by_header(sheet, row["_row_index"], "Status", status)
    context.user_data.pop("update", None)

    await update.message.reply_text(
        f"Status task {row.get('Task ID', '-')} berhasil diupdate",
        reply_markup=ReplyKeyboardRemove(),
    )

    return ConversationHandler.END


async def next_cmd(update, context):
    user = await _get_user_or_reply(update)
    if not user:
        return

    if len(context.args) < 2:
        await update.message.reply_text("Format salah. Contoh: /next T001 Fix login API")
        return

    task_id = context.args[0].strip()
    next_todo = " ".join(context.args[1:]).strip()

    sheet = _get_sheet(context)
    row = await find_task_by_id(sheet, task_id)

    if not row:
        await update.message.reply_text("Task ID tidak ditemukan")
        return

    if not is_owner(row, user["user_id"]):
        await update.message.reply_text("Task bukan milik Anda")
        return

    await update_cell_by_header(sheet, row["_row_index"], "Next To Do", next_todo)
    await update.message.reply_text(f"Next To Do task {task_id} berhasil diupdate")


async def mytask_cmd(update, context):
    user = await _get_user_or_reply(update)
    if not user:
        return

    sheet = _get_sheet(context)
    _, rows = await get_rows_with_index(sheet)
    tasks = [row for row in rows if is_owner(row, user["user_id"]) ]

    if not tasks:
        await update.message.reply_text("Belum ada task")
        return

    output = "\n\n".join(format_task(row) for row in tasks)
    await update.message.reply_text(output)


def register_handlers(application, sheet):
    application.bot_data["sheet"] = sheet

    add_conv = ConversationHandler(
        entry_points=[CommandHandler("add", add_start)],
        states={
            ADD_TUGAS: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_tugas)],
            ADD_DETAIL: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_detail)],
            ADD_DEADLINE: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_deadline)],
            ADD_OUTPUT: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_output)],
        },
        fallbacks=[],
    )

    update_conv = ConversationHandler(
        entry_points=[CommandHandler("update", update_start)],
        states={
            UPDATE_STATUS: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, update_status)
            ]
        },
        fallbacks=[],
    )

    application.add_handler(CommandHandler(["start", "help"], start))
    application.add_handler(add_conv)
    application.add_handler(update_conv)
    application.add_handler(CommandHandler("next", next_cmd))
    application.add_handler(CommandHandler("mytask", mytask_cmd))

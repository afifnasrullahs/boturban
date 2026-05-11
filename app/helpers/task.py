import asyncio
import re

from app.data.users import USERS


def get_user_data(user_id):
    return USERS.get(int(user_id))


def normalize_task_id(task_id):
    return str(task_id).strip().upper()


async def get_rows_with_index(sheet):
    values = await asyncio.to_thread(sheet.get_all_values)
    if not values:
        return [], []

    headers = values[0]
    rows = []

    for row_index, row_values in enumerate(values[1:], start=2):
        row_dict = {
            headers[i]: row_values[i] if i < len(row_values) else ""
            for i in range(len(headers))
        }
        row_dict["_row_index"] = row_index
        rows.append(row_dict)

    return headers, rows


async def generate_task_id(sheet):
    _, rows = await get_rows_with_index(sheet)
    max_id = 0

    for row in rows:
        raw_id = normalize_task_id(row.get("Task ID", ""))
        match = re.match(r"^T(\d+)$", raw_id)
        if match:
            num = int(match.group(1))
            if num > max_id:
                max_id = num

    next_id = max_id + 1
    return f"T{next_id:03d}"


async def find_task_by_id(sheet, task_id):
    target = normalize_task_id(task_id)
    _, rows = await get_rows_with_index(sheet)

    for row in rows:
        if normalize_task_id(row.get("Task ID", "")) == target:
            return row

    return None


def is_owner(row, user_id):
    return str(row.get("User ID", "")).strip() == str(user_id)


def format_task(row):
    return (
        f"[{row.get('Task ID', '-')}]\n"
        f"Tugas: {row.get('Tugas', '-')}\n"
        f"Status: {row.get('Status', '-')}\n"
        f"Deadline: {row.get('Deadline', '-')}\n"
        f"Next To Do: {row.get('Next To Do', '-') or '-'}"
    )


def format_task_detail(row):
    return (
        f"[{row.get('Task ID', '-')}]\n"
        f"Nama: {row.get('Nama', '-')}\n"
        f"Divisi: {row.get('Divisi', '-')}\n"
        f"Tugas: {row.get('Tugas', '-')}\n"
        f"Detail Tugas: {row.get('Detail Tugas', '-')}\n"
        f"Output: {row.get('Output', '-') or '-'}\n"
        f"Deadline: {row.get('Deadline', '-')}\n"
        f"Status: {row.get('Status', '-')}\n"
        f"Next To Do: {row.get('Next To Do', '-') or '-'}"
    )

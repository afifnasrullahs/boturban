import asyncio

import gspread
from google.oauth2.service_account import Credentials

from app.config import (
    GOOGLE_PRIVATE_KEY,
    GOOGLE_SERVICE_ACCOUNT_EMAIL,
    SHEET_TITLE,
    SPREADSHEET_ID,
)
from app.helpers.constants import REQUIRED_HEADERS

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


def ensure_headers(sheet):
    headers = sheet.row_values(1)

    if not headers:
        sheet.update("A1:J1", [REQUIRED_HEADERS])
        return

    missing = [header for header in REQUIRED_HEADERS if header not in headers]
    if missing:
        raise RuntimeError(f"Missing required headers: {', '.join(missing)}")


def get_sheet():
    info = {
        "type": "service_account",
        "client_email": GOOGLE_SERVICE_ACCOUNT_EMAIL,
        "private_key": GOOGLE_PRIVATE_KEY,
        "token_uri": "https://oauth2.googleapis.com/token",
    }

    creds = Credentials.from_service_account_info(info, scopes=SCOPES)
    client = gspread.authorize(creds)
    spreadsheet = client.open_by_key(SPREADSHEET_ID)

    try:
        sheet = spreadsheet.worksheet(SHEET_TITLE)
    except gspread.WorksheetNotFound:
        sheet = spreadsheet.get_worksheet(0)

    if sheet is None:
        raise RuntimeError("Sheet not found")

    ensure_headers(sheet)
    return sheet


async def append_task(sheet, row_data):
    values = [row_data.get(header, "") for header in REQUIRED_HEADERS]
    await asyncio.to_thread(sheet.append_row, values, value_input_option="USER_ENTERED")


async def update_cell_by_header(sheet, row_index, header, value):
    headers = await asyncio.to_thread(sheet.row_values, 1)
    if header not in headers:
        raise RuntimeError(f"Header not found: {header}")

    col_index = headers.index(header) + 1
    await asyncio.to_thread(sheet.update_cell, row_index, col_index, value)

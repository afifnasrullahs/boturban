# Telegram Progress Bot (Python)

Bot Telegram untuk tracking progress pekerjaan menggunakan Google Spreadsheet.

## Struktur Spreadsheet

Pastikan header sheet sama persis seperti ini:

| User ID | Task ID | Nama | Divisi | Tugas | Detail Tugas | Output | Deadline | Status | Next To Do |

## Setup

1. Install dependencies:

   pip install -r requirements.txt

2. Buat Service Account di Google Cloud dan download JSON key.
3. Share spreadsheet ke email service account.
4. Copy .env.example menjadi .env lalu isi nilainya:

   - BOT_TOKEN
   - SPREADSHEET_ID
   - SHEET_TITLE (optional, default Sheet1)
   - GOOGLE_SERVICE_ACCOUNT_EMAIL
   - GOOGLE_PRIVATE_KEY (gunakan \n untuk line break)

5. Update user mapping di app/data/users.py.

## Jalankan Bot

python main.py

## Command

- /add
- /update T001
- /next T001 isi next todo
- /mytask

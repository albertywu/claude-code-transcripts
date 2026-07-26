# google_sheets.py

A standalone script for creating, reading, appending to, and editing Google
Sheets in place, using your own Google account's OAuth credentials. Dependencies
are declared inline ([PEP 723](https://peps.python.org/pep-0723/)), so `uv run`
installs them automatically — no changes to this project's dependencies.

## One-time OAuth setup

1. Go to the [Google Cloud Console](https://console.cloud.google.com/) and
   create a project (or pick an existing one).
2. Enable the **Google Sheets API**: APIs & Services → Library → search
   "Google Sheets API" → Enable.
3. Create OAuth credentials: APIs & Services → Credentials → Create
   Credentials → **OAuth client ID** → Application type **Desktop app**.
   - If prompted to configure the consent screen first, choose **External**,
     fill in the required fields, and add your own Google account as a test
     user.
4. Download the client secret JSON and save it as:

       ~/.config/google-sheets-cli/credentials.json

   (Or keep it anywhere and pass `--credentials /path/to/credentials.json`.)

The first command you run opens a browser window to sign in and authorize the
`spreadsheets` scope. The resulting token is cached at
`~/.config/google-sheets-cli/token.json` and refreshed automatically, so you
only sign in once.

## Usage

Create a sheet with some rows (prints the sheet URL):

    uv run scripts/google_sheets.py create "Grocery List" \
        --row "Item,Category,Quantity" \
        --row "Apples,Fruit,12"

Append rows to an existing sheet (the ID is the long segment in the sheet URL):

    uv run scripts/google_sheets.py append SPREADSHEET_ID --row "Bread,Bakery,2"

Edit cells in place, starting at the top-left of the given range:

    uv run scripts/google_sheets.py update SPREADSHEET_ID "Sheet1!C2" --row "24"

Read values back as CSV:

    uv run scripts/google_sheets.py read SPREADSHEET_ID --range "A1:D10"

Each `--row` is one CSV-formatted row; repeat the flag for multiple rows.
Values are interpreted as if typed into the sheet (`USER_ENTERED`), so numbers,
dates, and formulas like `=SUM(C2:C10)` work.

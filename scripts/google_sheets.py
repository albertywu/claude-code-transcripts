# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "google-api-python-client",
#     "google-auth-oauthlib",
# ]
# ///
"""Create, read, append to, and edit Google Sheets using your own OAuth credentials.

Run with uv (dependencies are declared inline above):

    uv run scripts/google_sheets.py create "My Sheet" --row "Item,Qty" --row "Apples,12"
    uv run scripts/google_sheets.py append SPREADSHEET_ID --row "Bread,2"
    uv run scripts/google_sheets.py update SPREADSHEET_ID "Sheet1!B2" --row "3"
    uv run scripts/google_sheets.py read SPREADSHEET_ID --range "A1:D10"

See scripts/README.md for one-time OAuth setup instructions.
"""

import argparse
import csv
import io
import json
import sys
from pathlib import Path

SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]
DEFAULT_CONFIG_DIR = Path.home() / ".config" / "google-sheets-cli"


def parse_rows(csv_lines):
    """Parse a list of CSV-formatted strings into rows of cell values."""
    rows = []
    for line in csv_lines:
        rows.extend(csv.reader(io.StringIO(line)))
    return rows


def create_spreadsheet(service, title):
    """Create a new spreadsheet and return the API response."""
    return (
        service.spreadsheets().create(body={"properties": {"title": title}}).execute()
    )


def append_rows(service, spreadsheet_id, rows):
    """Append rows after the last row of data in the first sheet."""
    return (
        service.spreadsheets()
        .values()
        .append(
            spreadsheetId=spreadsheet_id,
            range="A1",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": rows},
        )
        .execute()
    )


def update_range(service, spreadsheet_id, range_, rows):
    """Overwrite cells starting at the top-left of range_ with rows."""
    return (
        service.spreadsheets()
        .values()
        .update(
            spreadsheetId=spreadsheet_id,
            range=range_,
            valueInputOption="USER_ENTERED",
            body={"values": rows},
        )
        .execute()
    )


def read_range(service, spreadsheet_id, range_):
    """Return the cell values in range_ as a list of rows."""
    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=spreadsheet_id, range=range_)
        .execute()
    )
    return result.get("values", [])


def get_service(credentials_path, token_path):
    """Build an authenticated Sheets API service, running the OAuth flow if needed."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build

    creds = None
    token_path = Path(token_path)
    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            credentials_path = Path(credentials_path)
            if not credentials_path.exists():
                sys.exit(
                    f"OAuth client credentials not found at {credentials_path}.\n"
                    "Follow the setup instructions in scripts/README.md, then pass "
                    "--credentials or place the file at that path."
                )
            flow = InstalledAppFlow.from_client_secrets_file(
                str(credentials_path), SCOPES
            )
            creds = flow.run_local_server(port=0)
        token_path.parent.mkdir(parents=True, exist_ok=True)
        token_path.write_text(creds.to_json())
    return build("sheets", "v4", credentials=creds)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Create and edit Google Sheets with your own OAuth credentials."
    )
    parser.add_argument(
        "--credentials",
        default=str(DEFAULT_CONFIG_DIR / "credentials.json"),
        help="Path to OAuth client credentials.json (see scripts/README.md)",
    )
    parser.add_argument(
        "--token",
        default=str(DEFAULT_CONFIG_DIR / "token.json"),
        help="Path where the OAuth token is cached after first login",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    create_p = subparsers.add_parser("create", help="Create a new spreadsheet")
    create_p.add_argument("title")
    create_p.add_argument(
        "--row", action="append", default=[], help="CSV row to add (repeatable)"
    )

    append_p = subparsers.add_parser("append", help="Append rows to a spreadsheet")
    append_p.add_argument("spreadsheet_id")
    append_p.add_argument(
        "--row", action="append", required=True, help="CSV row to append (repeatable)"
    )

    update_p = subparsers.add_parser("update", help="Overwrite cells in a range")
    update_p.add_argument("spreadsheet_id")
    update_p.add_argument("range", help='A1 notation, e.g. "Sheet1!B2"')
    update_p.add_argument(
        "--row", action="append", required=True, help="CSV row of new values"
    )

    read_p = subparsers.add_parser("read", help="Read cell values")
    read_p.add_argument("spreadsheet_id")
    read_p.add_argument("--range", default="A1:Z1000", help="A1 notation range")

    args = parser.parse_args(argv)
    service = get_service(args.credentials, args.token)

    if args.command == "create":
        result = create_spreadsheet(service, args.title)
        if args.row:
            append_rows(service, result["spreadsheetId"], parse_rows(args.row))
        print(result["spreadsheetUrl"])
    elif args.command == "append":
        result = append_rows(service, args.spreadsheet_id, parse_rows(args.row))
        print(json.dumps(result.get("updates", result), indent=2))
    elif args.command == "update":
        result = update_range(
            service, args.spreadsheet_id, args.range, parse_rows(args.row)
        )
        print(json.dumps(result, indent=2))
    elif args.command == "read":
        for row in read_range(service, args.spreadsheet_id, args.range):
            print(",".join(row))


if __name__ == "__main__":
    main()

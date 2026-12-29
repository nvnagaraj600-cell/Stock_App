from google.oauth2 import service_account
from googleapiclient.discovery import build

from app.core.config import settings

SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]


class GoogleSheetsError(RuntimeError):
    pass


def fetch_sheet():
    if not settings.google_spreadsheet_id:
        raise GoogleSheetsError("GOOGLE_SPREADSHEET_ID is not configured")
    if not settings.google_service_account_json:
        raise GoogleSheetsError("GOOGLE_SERVICE_ACCOUNT_JSON is not configured")
    try:
        credentials = service_account.Credentials.from_service_account_file(
            settings.google_service_account_json, scopes=SCOPES
        )
        service = build("sheets", "v4", credentials=credentials)
        ranges = [
            f"{settings.google_worksheet_name}!A:ZZ",
        ]
        formula_result = service.spreadsheets().values().batchGet(
            spreadsheetId=settings.google_spreadsheet_id,
            ranges=ranges,
            majorDimension="ROWS",
            valueRenderOption="FORMULA",
        ).execute()
        rendered_result = service.spreadsheets().values().batchGet(
            spreadsheetId=settings.google_spreadsheet_id,
            ranges=ranges,
            majorDimension="ROWS",
            valueRenderOption="FORMATTED_VALUE",
        ).execute()
        formula_values = formula_result["valueRanges"][0].get("values", [])
        rendered_values = rendered_result["valueRanges"][0].get("values", [])
        values = rendered_values or formula_values
        if not values:
            return [], []
        headers = values[0]
        records = []
        for row in values[1:]:
            padded = row + [""] * (len(headers) - len(row))
            records.append(dict(zip(headers, padded)))
        return headers, records
    except Exception as exc:
        raise GoogleSheetsError(str(exc)) from exc

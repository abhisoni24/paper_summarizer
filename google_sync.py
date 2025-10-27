"""
Google Sheets synchronization utilities.
"""

import logging
import pandas as pd
from pathlib import Path

import gspread
from google.oauth2.service_account import Credentials

logger = logging.getLogger(__name__)


def sync_csv_to_google_sheets(csv_path: str, sheet_id: str, credentials_path: str):
    """
    Sync the local CSV file to Google Sheets.

    Args:
        csv_path (str): Path to the local CSV file.
        sheet_id (str): Google Sheets ID.
        credentials_path (str): Path to the service account credentials JSON.
    """
    try:
        # Authenticate with proper scopes
        scopes = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]
        creds = Credentials.from_service_account_file(credentials_path, scopes=scopes)
        client = gspread.authorize(creds)

        # Open the sheet
        sheet = client.open_by_key(sheet_id).sheet1  # Assuming first sheet

        # Read CSV
        df = pd.read_csv(csv_path)

        # Replace NaN with empty strings
        df = df.fillna('')

        # Clear existing data and update
        sheet.clear()
        sheet.update([df.columns.values.tolist()] + df.values.tolist())

        logger.info(f"Synced {len(df)} rows to Google Sheets")

    except Exception as e:
        logger.error(f"Failed to sync to Google Sheets: {e}")
        raise
"""
Main entry point for the Paper Summarizer application.
Monitors a folder for new PDF files, summarizes them using OpenAI API, and syncs to Google Sheets.
"""

import argparse
import json
import logging
import os
import sys
import time
from pathlib import Path

import colorama
from colorama import Fore, Style
from dotenv import load_dotenv
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from google_sync import sync_csv_to_google_sheets
from llm_runner import LLMSummarizer
from pdf_utils import extract_text_from_pdf

# Initialize colorama for colored logs
colorama.init(autoreset=True)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()
FOLDER_PATH = os.getenv('FOLDER_PATH')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY')
GOOGLE_SHEET_ID = os.getenv('GOOGLE_SHEET_ID')
GOOGLE_SERVICE_ACCOUNT = os.getenv('GOOGLE_SERVICE_ACCOUNT')
EXPORT_PATH = os.getenv('EXPORT_PATH')

# Paths
SCRIPT_DIR = Path(__file__).parent
PROCESSED_FILE = SCRIPT_DIR / 'processed.json'
SUMMARIES_CSV = SCRIPT_DIR / 'summaries.csv'


class PaperHandler(FileSystemEventHandler):
    """
    Handles file system events for new PDF files.
    """

    def __init__(self, summarizer: LLMSummarizer, dry_run: bool = False, test_mode: bool = False):
        self.summarizer = summarizer
        self.dry_run = dry_run
        self.test_mode = test_mode
        self.processed = self._load_processed()

    def _load_processed(self) -> dict:
        """Load the processed files tracking."""
        if PROCESSED_FILE.exists():
            with open(PROCESSED_FILE, 'r') as f:
                return json.load(f)
        return {}

    def _save_processed(self):
        """Save the processed files tracking."""
        with open(PROCESSED_FILE, 'w') as f:
            json.dump(self.processed, f, indent=2)

    def _process_existing_files(self):
        """Process any existing PDFs that haven't been processed yet."""
        folder_path = Path(str(FOLDER_PATH))
        if not folder_path.exists():
            return
        
        for pdf_file in folder_path.glob("*.pdf"):
            filename = pdf_file.name
            if filename not in self.processed:
                logger.info(f"Processing existing unprocessed file: {filename}")
                # Simulate the on_created event
                event = type('Event', (), {'is_directory': False, 'src_path': str(pdf_file)})()
                self.on_created(event)

    def on_created(self, event):
        """Handle new file creation."""
        if event.is_directory:
            return

        file_path = Path(event.src_path)
        if file_path.suffix.lower() != '.pdf':
            return

        filename = file_path.name
        if filename in self.processed:
            logger.info(f"{Fore.YELLOW}Skipped already processed: {filename}{Style.RESET_ALL}")
            return

        logger.info(f"{Fore.GREEN}Processing new file: {filename}{Style.RESET_ALL}")

        if not self.dry_run:
            try:
                # Extract text
                if self.test_mode:
                    paper_text = "This is dummy paper text for testing."
                else:
                    paper_text = extract_text_from_pdf(str(file_path))
                if not paper_text.strip():
                    logger.warning(f"No text extracted from {filename}")
                    return

                # Summarize
                summary = self.summarizer.summarize_paper(paper_text)

                # Store to CSV
                self._append_to_csv(filename, summary)

                # Mark as processed
                self.processed[filename] = time.time()
                self._save_processed()

                # Sync to Google Sheets
                sync_csv_to_google_sheets(str(SUMMARIES_CSV), str(GOOGLE_SHEET_ID), str(GOOGLE_SERVICE_ACCOUNT))

                # Move PDF to category subdirectory
                self._move_to_category_folder(filename, summary.get('research_category', ''))

                logger.info(f"{Fore.BLUE}Synced summary for {filename}{Style.RESET_ALL}")

                # Optional macOS notification
                self._notify_completion(filename)

            except Exception as e:
                logger.error(f"Failed to process {filename}: {e}")
        else:
            logger.info(f"{Fore.CYAN}Dry run: Would process {filename}{Style.RESET_ALL}")

    def _append_to_csv(self, filename: str, summary: dict):
        """Append summary to CSV."""
        import pandas as pd

        row = {
            'filename': filename,
            **summary
        }
        df = pd.DataFrame([row])
        
        # If file exists and we're appending (not writing headers), add newline first
        if SUMMARIES_CSV.exists() and SUMMARIES_CSV.stat().st_size > 0:
            with open(SUMMARIES_CSV, 'a', newline='') as f:
                f.write('\n')
        
        df.to_csv(SUMMARIES_CSV, mode='a', header=not SUMMARIES_CSV.exists(), index=False)

    def _notify_completion(self, filename: str):
        """Send macOS notification."""
        try:
            os.system(f"osascript -e 'display notification \"Summary completed for {filename}\" with title \"Paper Summarizer\"'")
        except Exception as e:
            logger.debug(f"Notification failed: {e}")

    def _move_to_category_folder(self, filename: str, category: str):
        """Move processed PDF to category subdirectory."""
        if not category or not EXPORT_PATH:
            return
        
        try:
            # Sanitize category name for folder name
            safe_category = "".join(c for c in category.lower().replace(" ", "_") if c.isalnum() or c == "_")
            if not safe_category:
                safe_category = "uncategorized"
            
            # Create category directory
            category_dir = Path(str(EXPORT_PATH)) / safe_category
            category_dir.mkdir(parents=True, exist_ok=True)
            
            # Move file
            source_path = Path(str(FOLDER_PATH)) / filename
            dest_path = category_dir / filename
            
            if source_path.exists():
                import shutil
                shutil.move(str(source_path), str(dest_path))
                logger.info(f"Moved {filename} to category folder: {safe_category}")
            else:
                logger.warning(f"Source file not found for moving: {source_path}")
                
        except Exception as e:
            logger.error(f"Failed to move {filename} to category folder: {e}")


def resync_csv():
    """Resync the entire CSV to Google Sheets."""
    logger.info("Resyncing CSV to Google Sheets")
    sync_csv_to_google_sheets(str(SUMMARIES_CSV), str(GOOGLE_SHEET_ID), str(GOOGLE_SERVICE_ACCOUNT))
    logger.info("Resync completed")


def reprocess_file(filename: str, summarizer: LLMSummarizer):
    """Reprocess a specific file."""
    file_path = Path(str(FOLDER_PATH)) / filename
    if not file_path.exists():
        logger.error(f"File not found: {file_path}")
        return

    logger.info(f"Reprocessing {filename}")
    paper_text = extract_text_from_pdf(str(file_path))
    summary = summarizer.summarize_paper(paper_text)
    handler = PaperHandler(summarizer)
    handler._append_to_csv(filename, summary)
    sync_csv_to_google_sheets(str(SUMMARIES_CSV), str(GOOGLE_SHEET_ID), str(GOOGLE_SERVICE_ACCOUNT))
    
    # Move PDF to category subdirectory
    handler._move_to_category_folder(filename, summary.get('research_category', ''))
    
    logger.info(f"Reprocessed and synced {filename}")


def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Research Paper Summarizer")
    parser.add_argument('--resync', action='store_true', help='Resync CSV to Google Sheets')
    parser.add_argument('--reprocess', type=str, help='Reprocess a specific file')
    parser.add_argument('--dry-run', action='store_true', help='Dry run mode')
    parser.add_argument('--test', action='store_true', help='Test mode with mock summarization')

    args = parser.parse_args()

    # Validate environment
    if not all([FOLDER_PATH, OPENAI_API_KEY, GOOGLE_SHEET_ID, GOOGLE_SERVICE_ACCOUNT, EXPORT_PATH]):
        logger.error("Missing environment variables. Check .env file.")
        sys.exit(1)

    if not Path(str(FOLDER_PATH)).exists():
        logger.error(f"Folder path does not exist: {FOLDER_PATH}")
        sys.exit(1)

    if not args.dry_run or args.resync:
        if not Path(str(GOOGLE_SERVICE_ACCOUNT)).exists():
            logger.error(f"Service account file does not exist: {GOOGLE_SERVICE_ACCOUNT}")
            sys.exit(1)

    # Initialize summarizer
    if not args.resync:
        summarizer = LLMSummarizer(test_mode=args.test)

    if args.resync:
        resync_csv()
        return

    if args.reprocess:
        reprocess_file(args.reprocess, summarizer)
        return

    # Start monitoring
    event_handler = PaperHandler(summarizer, dry_run=args.dry_run, test_mode=args.test)
    
    # Process any existing unprocessed PDFs on startup
    if not args.dry_run:
        event_handler._process_existing_files()
    
    observer = Observer()
    observer.schedule(event_handler, str(FOLDER_PATH), recursive=False)
    observer.start()

    logger.info(f"{Fore.GREEN}Monitoring folder: {FOLDER_PATH}{Style.RESET_ALL}")
    logger.info("Press Ctrl+C to stop")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
        logger.info("Stopped monitoring")

    observer.join()


if __name__ == "__main__":
    main()
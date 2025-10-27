# Research Paper Summarizer with OpenAI API

A lightweight macOS automation tool that monitors a folder for new PDF research papers, summarizes them using OpenAI's GPT-3.5-turbo API, and syncs structured summaries to Google Sheets.

## Features

- **Folder Monitoring**: Automatically detects new PDF files in a specified directory
- **OpenAI API Summarization**: Uses GPT-3.5-turbo for high-quality, fast processing
- **Detailed Summaries**: Comprehensive analysis with expanded sections (200-400 words each)
- **Research Categorization**: Automatic classification into research sub-fields with category learning
- **File Organization**: Automatic sorting of processed PDFs into category-based subdirectories
- **Structured Output**: JSON-formatted summaries with predefined fields
- **Google Sheets Sync**: Appends summaries to a Google Sheet
- **CLI Options**: Resync, reprocess specific files, dry-run mode
- **Colored Logs**: Visual feedback for different operations
- **macOS Notifications**: Alerts on summary completion

## Prerequisites

- Python 3.11+
- macOS
- OpenAI API key with credits
- Google Cloud Project with Sheets API enabled
- Service account credentials for Google Sheets

## Installation

1. Clone or download this repository
2. Navigate to the project directory:
   ```bash
   cd paper_summarizer
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## OpenAI API Setup

1. Sign up for an OpenAI account at [platform.openai.com](https://platform.openai.com)
2. Generate an API key from the dashboard
3. Add credits to your account (GPT-3.5-turbo is very cost-effective)

## Google Sheets Setup

1. Create a new Google Cloud Project or use an existing one
2. Enable the Google Sheets API
3. Create a service account and download the JSON credentials file
4. Create a new Google Sheet and note its ID (from the URL)
5. Share the sheet with the service account email (found in credentials JSON)

## Configuration

1. Edit `.env` with your paths and credentials:
   ```
   FOLDER_PATH=/Users/obby/Documents/papers
   OPENAI_API_KEY=your_openai_api_key_here
   GOOGLE_SHEET_ID=your_google_sheet_id_here
   GOOGLE_SERVICE_ACCOUNT=path/to/credentials.json
   EXPORT_PATH=/Users/obby/Documents/processed_papers
   ```

## Usage

### Start Monitoring

Run the application to start monitoring the folder:

```bash
python main.py
```

The application will:
- Monitor the specified folder for new PDF files
- Extract text from new PDFs
- Generate summaries using OpenAI GPT-3.5-turbo
- Append summaries to `summaries.csv`
- Sync to Google Sheets

### CLI Options

- **Resync CSV**: Sync the entire CSV to Google Sheets without processing new files
  ```bash
  python main.py --resync
  ```

- **Reprocess File**: Reprocess a specific PDF file
  ```bash
  python main.py --reprocess "paper.pdf"
  ```

- **Dry Run**: Simulate processing without actually running the API or syncing
  ```bash
  python main.py --dry-run
  ```

- **Test Mode**: Use mock summaries for testing
  ```bash
  python main.py --test
  ```

### Stopping the Monitor

Press `Ctrl+C` to stop monitoring.

## Cost Estimation

Using GPT-3.5-turbo for summarization:

- **Input tokens**: ~1,000-2,000 per paper (depending on length)
- **Output tokens**: ~200-300 per summary
- **Cost**: Approximately $0.001-0.003 per paper
- **Example**: 100 papers = ~$0.20-0.60

This is significantly cheaper and more reliable than running local models.

## Output Format

Summaries are stored in `summaries.csv` with the following columns:

- `filename`: Original PDF filename
- `title`: Extracted or summarized title
- `abstract_summary`: Detailed summary of the abstract and main contributions (200-400 words)
- `methods`: Detailed description of research methods, techniques, and experimental setup (200-400 words)
- `results`: Detailed key findings, results, and experimental outcomes (200-400 words)
- `limitations`: Detailed limitations of the study and potential future work (150-300 words)
- `key_insights`: Important insights, implications, and conclusions from the research (200-400 words)
- `research_category`: Specific research sub-field this paper contributes to

The CSV is automatically synced to Google Sheets after each new summary.

### File Organization

After processing, PDFs are automatically moved to subdirectories in the `EXPORT_PATH` based on their research category:

```
EXPORT_PATH/
├── adversarial_prompting/
│   ├── paper1.pdf
│   └── paper2.pdf
├── automated_program_repair/
│   └── paper3.pdf
└── bias_mitigation/
    └── paper4.pdf
```

This helps organize your research papers by topic for easier browsing and management.

## Troubleshooting

### OpenAI API Issues
- Verify your API key is correct and has credits
- Check your internet connection
- Monitor API rate limits (GPT-3.5-turbo has generous limits)

### Google Sheets Sync Issues
- Verify service account credentials are valid
- Ensure the sheet ID is correct
- Check that the service account has edit access to the sheet

### PDF Extraction Issues
- Ensure PDFs are not password-protected
- Check that PDFs contain selectable text (not just images)

### Performance
- API calls are fast (seconds per paper)
- Large PDFs may take longer to extract text
- Consider chunking for very long papers (implemented for papers >12k chars)

## Development

The code is modular and extensible:

- `main.py`: Entry point and folder monitoring
- `llm_runner.py`: OpenAI API integration
- `pdf_utils.py`: PDF text extraction
- `google_sync.py`: Google Sheets integration

## License

This project is open-source. Please check individual library licenses for dependencies.
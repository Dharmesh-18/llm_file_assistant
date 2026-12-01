# LLM File System Assistant (Cohere Tool Use)

An AI-powered command-line file assistant built with Python and Cohere's Tool Use (Function Calling) API. The assistant autonomously inspects directories, extracts text from `.pdf`, `.docx`, and `.txt` resumes, searches keywords with surrounding context, and writes structured summary files.

## Project Structure

```text
llm-file-assistant/
├── fs_tools.py             # Core file system tools (read, list, write, search)
├── llm_file_assistant.py   # Cohere V2 tool-calling agent loop & CLI interface
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
├── README.md               # Setup and usage instructions
└── resumes/                # Sample resume dataset (.pdf, .docx, .txt)
```

## Features & Tools (`fs_tools.py`)

1. **`read_file(filepath: str) -> dict`**
   - Extracts text from `.pdf` (`pypdf`), `.docx` (`python-docx`, including embedded tables), and `.txt` files.
   - Returns structured content alongside file metadata (`name`, `size_bytes`, `modified_date`) and handles missing or unsupported files gracefully.

2. **`list_files(directory: str, extension: str = None) -> list`**
   - Lists all visible files in a directory with metadata and supports case-insensitive extension filtering (e.g., `.pdf`, `docx`).

3. **`write_file(filepath: str, content: str) -> dict`**
   - Writes text content to a destination path and automatically creates parent directories if they do not exist.

4. **`search_in_file(filepath: str, keyword: str) -> dict`**
   - Performs case-insensitive keyword searches and returns match counts along with surrounding text snippets.

## Setup Instructions

### 1. Navigate to Project Directory

```bash
cd llm-file-assistant
```

### 2. Create & Activate Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate      # On Windows: venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API Key

Copy `.env.example` to `.env` and add your Cohere API key:

```bash
cp .env.example .env
```

Inside `.env`:

```env
COHERE_API_KEY=your_cohere_api_key_here
```

## Usage

Run the interactive assistant:

```bash
python3 llm_file_assistant.py
```

### Example Queries

- `"Read all resumes in the resumes folder and give a brief of each"`
- `"Find resumes mentioning Python experience"`
- `"Create a summary file for <your_resume_filename> in output/summary.txt"`
- `"List only PDF files in the resumes folder"`

Type `clear` to reset conversation history or `exit` to quit.

# EduMind – AI Study Assistant

EduMind is an AI-powered study assistant built with Streamlit. It helps students understand learning materials, ask questions, summarize content, and practice through automatically generated quizzes.

The application uses a Retrieval-Augmented Generation (RAG) approach so answers can be grounded in relevant learning content retrieved from a flashcard dataset or an uploaded PDF.

## Features

- **AI Chat Assistant** – Ask questions and get answers based on retrieved learning materials.
- **Simple Explanation** – Get learning concepts explained in a simpler, student-friendly way.
- **Summarization** – Generate concise summaries of learning content.
- **Quiz Generation** – Create practice questions from learning materials.
- **PDF Upload** – Upload a PDF and use its content as additional context.
- **Chat History** – Review the conversation during a study session.

## Tech Stack

| Component | Technology | Purpose |
|---|---|---|
| Web application | Streamlit | User interface |
| Large Language Model (LLM) | Google Gemini 3.5 Flash Lite | Generates explanations and responses |
| Embedding model | `intfloat/multilingual-e5-small` | Converts text into vector representations |
| Vector store | FAISS | Retrieves relevant learning content |
| LLM orchestration | LangChain | Connects prompts, models, retrieval, and output parsing |
| Dataset processing | Hugging Face Datasets, Pandas | Loads and prepares flashcard data |
| PDF processing | pypdf | Extracts text from uploaded PDF files |

## RAG Workflow

1. The user submits a question or uploads a PDF.
2. The embedding model converts the query into a vector representation.
3. FAISS searches for relevant learning materials.
4. The retrieved context is passed to Gemini.
5. Gemini generates a response using the retrieved context.

For PDF uploads, EduMind extracts and splits the document text before creating a searchable vector store.

## Project Structure

```text
EduMind/
├── app.py
├── rag.py
├── build_bilingual_dataset.py
├── style.css
├── requirements.txt
├── data/
│   └── flashcards_bilingual.parquet   # generated locally
├── vectorstore/                       # generated locally
└── .env                               # local API key; do not commit
```

Generated data, vector indexes, environment files, and translation checkpoints are excluded from this repository through `.gitignore`.

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/keylaanin/EduMind.git
cd EduMind
```

### 2. Create and activate a virtual environment (recommended)

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

macOS / Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure the Gemini API key

Create a `.env` file in the project root and add your Google/Gemini API key using the environment variable name expected by `rag.py`.

For example, if the code reads `GOOGLE_API_KEY`:

```env
GOOGLE_API_KEY=your_api_key_here
```

Do not share or commit your `.env` file.

### 5. Prepare the bilingual dataset

The application expects the generated dataset at:

```text
data/flashcards_bilingual.parquet
```

If the dataset has not been generated yet, configure the required API key for the translation script and run:

```bash
python build_bilingual_dataset.py
```

The script uses a checkpoint so completed translations can be reused if the process is interrupted. Keep the checkpoint files while translation is in progress.

### 6. Run EduMind

```bash
streamlit run app.py
```

Streamlit will provide a local URL to open the application in your browser.

## Notes

- The bilingual dataset and FAISS index are generated locally and are not included in this GitHub repository.
- The first run may take longer because the embedding model needs to be downloaded and the vector store may need to be created.
- Gemini API usage is subject to the quota and rate limits of the API account.
- Never publish API keys, `.env` files, or private credentials.

## Author

**Keyla Anindita**

GitHub: [@keylaanin](https://github.com/keylaanin)

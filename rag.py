import io
import json
import os
import re
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from pypdf import PdfReader

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env")

KENARI_API_KEY = os.getenv("KENARI_API_KEY")

if not KENARI_API_KEY:
    raise ValueError("KENARI_API_KEY belum ditemukan di file .env.")

DATASET_PATH = ROOT_DIR / "data" / "flashcards_bilingual.parquet"
VECTORSTORE_PATH = ROOT_DIR / "vectorstore"

MAX_DATA = 15000
EMBEDDING_MODEL = "intfloat/multilingual-e5-small"

MODEL_NAME = "gpt-oss-120b"

api_key = os.getenv("KENARI_API_KEY")

if not api_key:
    raise ValueError("KENARI_API_KEY belum ditemukan di file .env.")

llm = ChatOpenAI(
    model=MODEL_NAME,
    base_url="https://kenari.id/v1",
    api_key=api_key,
    temperature=0.2,
)

embeddings = HuggingFaceEmbeddings(
    model_name=EMBEDDING_MODEL,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)


def load_data():

    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset tidak ditemukan: {DATASET_PATH}"
        )

    df = pd.read_parquet(DATASET_PATH).head(MAX_DATA)

    required_columns = [
        "id",
        "subject",
        "topic",
        "difficulty",
        "source_text",
        "source_text_id",
        "summary",
        "summary_id",
        "question",
        "question_id",
        "answer",
        "answer_id",
    ]

    for column in required_columns:
        if column not in df.columns:
            raise ValueError(
                f"Kolom {column} tidak ditemukan dalam dataset."
            )

    documents = []

    for _, row in df.iterrows():

        content = f"""
Subject: {row['subject']}
Topic: {row['topic']}
Difficulty: {row['difficulty']}

English Material:
{row['source_text']}

Indonesian Material:
{row['source_text_id']}

English Summary:
{row['summary']}

Indonesian Summary:
{row['summary_id']}

English Question:
{row['question']}

Indonesian Question:
{row['question_id']}

English Answer:
{row['answer']}

Indonesian Answer:
{row['answer_id']}
"""

        documents.append(
            Document(
                page_content="passage: " + content,
                metadata={
                    "id": str(row["id"]),
                    "subject": str(row["subject"]),
                    "topic": str(row["topic"]),
                    "difficulty": str(row["difficulty"]),
                },
            )
        )

    return documents


def create_vectorstore():

    VECTORSTORE_PATH.mkdir(
        parents=True,
        exist_ok=True,
    )

    documents = load_data()

    vectorstore = FAISS.from_documents(
        documents,
        embeddings,
    )

    vectorstore.save_local(str(VECTORSTORE_PATH))

    return vectorstore


def get_vectorstore():

    VECTORSTORE_PATH.mkdir(
        parents=True,
        exist_ok=True,
    )

    index_path = VECTORSTORE_PATH / "index.faiss"

    if index_path.exists():

        return FAISS.load_local(
            str(VECTORSTORE_PATH),
            embeddings,
            allow_dangerous_deserialization=True,
        )

    return create_vectorstore()


def get_retriever():

    vectorstore = get_vectorstore()

    return vectorstore.as_retriever(
        search_kwargs={"k": 4}
    )


def process_pdf(pdf_file):

    pdf_bytes = pdf_file.read()

    reader = PdfReader(
        io.BytesIO(pdf_bytes)
    )

    text = ""

    for page in reader.pages:

        page_text = page.extract_text()

        if page_text:
            text += page_text + "\n"

    if not text.strip():
        raise ValueError(
            "Tidak ada teks yang berhasil dibaca dari PDF."
        )

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
    )

    chunks = splitter.split_text(text)

    documents = [
        Document(
            page_content="passage: " + chunk,
            metadata={"source": pdf_file.name},
        )
        for chunk in chunks
    ]

    return FAISS.from_documents(
        documents,
        embeddings,
    )


def retrieve_context(
    question,
    retriever,
    pdf_vectorstore=None,
):

    query = "query: " + question

    dataset_docs = retriever.invoke(query)

    context_parts = []

    if dataset_docs:

        dataset_context = "\n\n".join(
            doc.page_content
            for doc in dataset_docs
        )

        context_parts.append(
            "DATASET MATERIAL:\n" + dataset_context
        )

    if pdf_vectorstore is not None:

        pdf_docs = pdf_vectorstore.similarity_search(
            query,
            k=3,
        )

        if pdf_docs:

            pdf_context = "\n\n".join(
                doc.page_content
                for doc in pdf_docs
            )

            context_parts.append(
                "UPLOADED PDF MATERIAL:\n" + pdf_context
            )

    return "\n\n".join(context_parts)


prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
You are EduMind, an AI Study Assistant.

STRICT SOURCE RULES:

1. Answer ONLY using information explicitly available
   in the retrieved context.
2. Do not add facts from your general knowledge.
3. Do not make assumptions or invent information.
4. If the context does not contain the answer,
   clearly explain that the information is unavailable
   in the provided dataset or PDF.
5. Answer in the same language as the user's question.
6. Use simple and understandable language.

Learning Level:
{difficulty}

Learning Mode:
{mode}

Retrieved Context:
{context}

Conversation History:
{history}
""",
    ),
    ("human", "{question}"),
])


def ask_question(
    question,
    mode,
    difficulty,
    retriever,
    pdf_vectorstore=None,
    history="",
):
    start = time.perf_counter()

    context = retrieve_context(
        question, retriever, pdf_vectorstore
    )

    if not context.strip():
        return "Materi tidak ditemukan dalam dataset."

    chain = prompt | llm | StrOutputParser()

    response = chain.invoke({
        "context": context,
        "question": question,
        "difficulty": difficulty,
        "mode": mode,
        "history": history,
    })

    elapsed = time.perf_counter() - start

    return (
        f"{response}\n\n"
        f"⏱️ **Waktu respons:** {elapsed:.2f} detik"
    )


def generate_quiz(
    topic,
    difficulty,
    retriever,
    pdf_vectorstore=None,
    num_questions=5,
):

    context = retrieve_context(
        topic,
        retriever,
        pdf_vectorstore,
    )

    if not context.strip():
        raise ValueError(
            "Tidak ditemukan materi dalam dataset atau PDF."
        )

    quiz_prompt = f"""
You are an educational quiz generator.

Use ONLY information explicitly stated in the
learning material below.

Do not use outside knowledge.
Do not invent facts, options, or explanations.

Create EXACTLY {num_questions} multiple-choice questions.

Difficulty: {difficulty}
Topic: {topic}

Requirements:
1. Exactly {num_questions} questions.
2. Each question has four options: A, B, C, D.
3. Only one correct answer.
4. Include a short explanation based on the material.
5. Use the same language as the user's request.
6. Do not repeat questions.

Return ONLY valid JSON.
Do not use Markdown code blocks.

Required structure:

{{
    "questions": [
        {{
            "question": "Question text",
            "options": {{
                "A": "Option A",
                "B": "Option B",
                "C": "Option C",
                "D": "Option D"
            }},
            "correct_answer": "A",
            "explanation": "Short explanation"
        }}
    ]
}}

Learning Material:
{context}
"""

    response = llm.invoke(quiz_prompt)

    content = response.content

    if isinstance(content, list):

        content = "".join(
            item.get("text", "")
            if isinstance(item, dict)
            else str(item)
            for item in content
        )

    if not isinstance(content, str) or not content.strip():
        raise ValueError("AI tidak memberikan respons.")

    content = re.sub(
        r"```(?:json)?|```",
        "",
        content,
    ).strip()

    match = re.search(
        r"\{.*\}",
        content,
        flags=re.S,
    )

    if match:
        content = match.group(0)

    try:
        quiz_data = json.loads(content)

    except json.JSONDecodeError as exc:
        raise ValueError(
            f"Respons AI bukan JSON valid: {exc}"
        )

    questions = (
        quiz_data.get("questions")
        if isinstance(quiz_data, dict)
        else None
    )

    if (
        not isinstance(questions, list)
        or len(questions) != num_questions
    ):

        count = (
            len(questions)
            if isinstance(questions, list)
            else 0
        )

        raise ValueError(
            f"AI menghasilkan {count} soal, "
            f"padahal diminta {num_questions} soal. "
            "Silakan coba generate ulang."
        )

    for question in questions:

        if not isinstance(question, dict):
            raise ValueError("Format soal tidak valid.")

        required_fields = [
            "question",
            "options",
            "correct_answer",
            "explanation",
        ]

        for field in required_fields:

            if field not in question:
                raise ValueError(
                    f"Field {field} tidak ditemukan."
                )

        options = question["options"]

        if (
            not isinstance(options, dict)
            or set(options.keys()) != {"A", "B", "C", "D"}
        ):

            raise ValueError(
                "Setiap soal harus memiliki pilihan A-D."
            )

        if question["correct_answer"] not in [
            "A", "B", "C", "D"
        ]:

            raise ValueError(
                "Jawaban benar harus A, B, C, atau D."
            )

    return questions
import io
import json
import os
import re

from dotenv import load_dotenv
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
import pandas as pd
from pypdf import PdfReader

load_dotenv()

DATASET_PATH = "data/flashcards_bilingual.parquet"
VECTORSTORE_PATH = "vectorstore"
MAX_DATA = 15000

EMBEDDING_MODEL = "intfloat/multilingual-e5-small"

llm = ChatGoogleGenerativeAI(model="gemini-3.5-flash-lite")

embeddings = HuggingFaceEmbeddings(
    model_name=EMBEDDING_MODEL,
    model_kwargs={"device": "cpu"},
    encode_kwargs={"normalize_embeddings": True},
)


def load_data():
    df = pd.read_parquet(DATASET_PATH)
    df = df.head(MAX_DATA)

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
            raise ValueError(f"Kolom {column} tidak ditemukan dalam dataset.")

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
    os.makedirs(VECTORSTORE_PATH, exist_ok=True)

    documents = load_data()

    vectorstore = FAISS.from_documents(documents, embeddings)

    vectorstore.save_local(VECTORSTORE_PATH)

    return vectorstore


def get_vectorstore():
    os.makedirs(VECTORSTORE_PATH, exist_ok=True)

    index_path = os.path.join(VECTORSTORE_PATH, "index.faiss")

    if os.path.exists(index_path):
        vectorstore = FAISS.load_local(
            VECTORSTORE_PATH, embeddings, allow_dangerous_deserialization=True
        )

    else:
        vectorstore = create_vectorstore()

    return vectorstore


def get_retriever():
    vectorstore = get_vectorstore()

    retriever = vectorstore.as_retriever(search_kwargs={"k": 4})

    return retriever


def process_pdf(pdf_file):
    pdf_bytes = pdf_file.read()

    pdf_reader = PdfReader(io.BytesIO(pdf_bytes))

    text = ""

    for page in pdf_reader.pages:
        page_text = page.extract_text()

        if page_text:
            text += page_text + "\n"

    if not text.strip():
        raise ValueError("Tidak ada teks yang berhasil dibaca dari PDF.")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000, chunk_overlap=150
    )

    chunks = splitter.split_text(text)

    documents = [
        Document(
            page_content="passage: " + chunk, metadata={"source": pdf_file.name}
        )
        for chunk in chunks
    ]

    pdf_vectorstore = FAISS.from_documents(documents, embeddings)

    return pdf_vectorstore


def retrieve_context(question, retriever, pdf_vectorstore=None):
    query = "query: " + question

    dataset_docs = retriever.invoke(query)

    context = ""

    if dataset_docs:
        context += "DATASET MATERIAL:\n"

        for doc in dataset_docs:
            context += doc.page_content + "\n\n"

    if pdf_vectorstore is not None:
        pdf_docs = pdf_vectorstore.similarity_search(query, k=3)

        if pdf_docs:
            context += "\nUPLOADED PDF MATERIAL:\n"

            for doc in pdf_docs:
                context += doc.page_content + "\n\n"

    return context


prompt = ChatPromptTemplate.from_messages([
    (
        "system",
        """
        You are an AI Study Assistant.

        Answer questions based on the provided context.

        Instructions:
- Use simple and understandable language.
- Answer in the same language as the user's question.
- Do not make up information.
- If the context does not contain the answer,
          explain that the information is not available.
- Use examples when helpful.

        Learning Level:
        {difficulty}

        Learning Mode:
        {mode}

        Learning instructions:
- Beginner: Explain basic concepts using simple language.
- Intermediate: Explain concepts and their applications.
- Advanced: Give deeper and more detailed explanations.

        Context:
        {context}

        Conversation History:
        {history}
        """,
    ),
    ("human", "{question}"),
])


def ask_question(
    question, mode, difficulty, retriever, pdf_vectorstore=None, history=""
):
    context = retrieve_context(question, retriever, pdf_vectorstore)

    chain = prompt | llm | StrOutputParser()

    response = chain.invoke({
        "context": context,
        "question": question,
        "difficulty": difficulty,
        "mode": mode,
        "history": history,
    })

    return response


def generate_quiz(
    topic, difficulty, retriever, pdf_vectorstore=None, num_questions=5
):
    context = retrieve_context(topic, retriever, pdf_vectorstore)

    if not context.strip():
        raise ValueError("Tidak ditemukan materi untuk membuat quiz.")

    quiz_prompt = f"""
    You are an educational quiz generator.

    Create EXACTLY {num_questions} multiple-choice questions
    based on the following learning material.

    Difficulty level: {difficulty}
    Topic: {topic}

    Requirements:
1. Generate exactly {num_questions} questions.
2. Each question must have 4 options: A, B, C, D.
3. Only one option is correct.
4. Include the correct answer.
5. Include a short explanation.
6. Questions must be based on the provided context.
7. Use the same language as the user's request.
8. Do not repeat questions.

    Return ONLY valid JSON.
    Do not use Markdown code blocks.

    Required JSON structure:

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
            item.get("text", "") if isinstance(item, dict) else str(item)
            for item in content
        )

    content = re.sub(r"```(?:json)?", "", content).replace("```", "").strip()

    quiz_data = json.loads(content)

    questions = quiz_data.get("questions", [])

    if len(questions) != num_questions:
        raise ValueError(
            f"AI menghasilkan {len(questions)} soal, "
            f"padahal diminta {num_questions} soal. "
            "Silakan generate ulang."
        )

    for question in questions:
        required = ["question", "options", "correct_answer", "explanation"]

        for field in required:
            if field not in question:
                raise ValueError(f"Field {field} tidak ditemukan.")

        if set(question["options"].keys()) != {"A", "B", "C", "D"}:
            raise ValueError("Setiap soal harus memiliki pilihan A-D.")
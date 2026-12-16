# EDUMIND AI

**AI Study Assistant Using RAG and LangChain**

EduMind AI is an AI-powered study assistant that helps students understand learning materials more easily.

Users can ask questions, get simple explanations, summarize study materials, and generate quizzes based on the available learning data or uploaded PDF documents.

## Features

- **AI Chat Assistant** – Ask questions about learning materials and get AI-generated answers.
- **Simple Explanation** – Understand difficult topics through simpler and easier-to-understand explanations.
- **Text Summarization** – Get short summaries of learning materials to make studying easier.
- **Quiz Generation** – Generate practice questions based on learning materials.
- **PDF Upload** – Upload PDF documents and ask questions based on their content.

## Tools and Technologies

- Python
- Streamlit
- LangChain
- Google Gemini 3.5 Flash Lite
- Hugging Face Embeddings (`multilingual-e5-small`)
- FAISS Vector Database
- PyPDF

## Dataset

This project uses the [AI Flashcards 300K QA for EdTech and NLP](https://huggingface.co/datasets/haoxianc/hajraamir21_ai-flashcards-300k-qa-for-edtech-and-nlp) dataset from Hugging Face.

The dataset is processed into bilingual English and Indonesian learning materials to support the study assistant.

## How It Works

EduMind AI uses **Retrieval-Augmented Generation (RAG)** with LangChain. It retrieves relevant learning materials from the dataset or uploaded PDF documents and uses Google Gemini to generate answers based on the retrieved context.
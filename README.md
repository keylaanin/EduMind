# 📖 EduMind AI Study Assistant

EduMind adalah asisten belajar berbasis AI yang menggunakan Retrieval-Augmented Generation (RAG) untuk membantu pengguna memahami materi pendidikan.

## 👥 Project Members

**Class 3 AIDA 2 – Group 4**

- Dyah Listia Ningrum
- Keyla Anindita

## ✨ Features

- **Chat Assistant** — Tanya jawab materi.
- **Simple Explanation** — Penjelasan sederhana.
- **Summarization** — Ringkasan materi.
- **Quiz Generation** — Kuis interaktif.
- **PDF Upload** — Menambahkan sumber materi PDF.
- **Chat History** — Mengelola percakapan selama sesi berlangsung.

## 🛠️ Technologies

Python, Streamlit, LangChain, FAISS, Sentence Transformers, HTML, dan CSS.

Model yang dikonfigurasi di `rag.py` adalah `gpt-oss-120b` dengan embedding `intfloat/multilingual-e5-small`.

## 📂 Project Structure

```text
EduMind/
├── app.py
├── rag.py
├── style.css
├── data/
│   └── flashcards_bilingual.parquet
├── vectorstore/
│   ├── index.faiss
│   └── index.pkl
├── .env
├── requirements.txt
└── README.md
```

## 💡 How to Use

1. Pilih Learning Mode dan Learning Level.
2. Ketik pertanyaan pada kolom chat.
3. Untuk kuis, pilih Quiz Generation lalu ketik misalnya `Buatkan 5 soal tentang sel`.
4. Unggah PDF melalui sidebar jika ingin menggunakan materi tambahan.

---

**EduMind — Learn Smarter. Understand Better.**

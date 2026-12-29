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

## 🚀 Installation

Buka terminal PowerShell di folder `EduMind`. Gunakan Python 3.11 dan koneksi internet.

Pastikan file `.env` berisi API key Kenari yang aktif. Jika file sudah ada, tidak perlu membuatnya lagi.

```dotenv
KENARI_API_KEY=your_api_key_here
```

Jangan bagikan API key atau file `.env`.

Buat environment dan install library:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Jalankan aplikasi:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Buka **Local URL** yang muncul. Tekan `Ctrl + C` untuk menghentikan aplikasi.

Jika `.venv` berada di folder induk, gunakan `..\.venv\Scripts\python.exe` sebagai pengganti `.\.venv\Scripts\python.exe` pada perintah dari folder `EduMind`.

## 💡 How to Use

1. Pilih Learning Mode dan Learning Level.
2. Ketik pertanyaan pada kolom chat.
3. Untuk kuis, pilih Quiz Generation lalu ketik misalnya `Buatkan 5 soal tentang sel`.
4. Unggah PDF melalui sidebar jika ingin menggunakan materi tambahan.

---

**EduMind — Learn Smarter. Understand Better.**

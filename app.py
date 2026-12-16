import re
import uuid

from rag import ask_question, generate_quiz, get_retriever, process_pdf
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Edumind", page_icon="📖", layout="wide")


def load_css(file_name):
    with open(file_name) as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)


load_css("style.css")

if "chats" not in st.session_state:
    chat_id = str(uuid.uuid4())

    st.session_state.chats = [
        {
            "id": chat_id,
            "title": "New Chat",
            "messages": [],
            "quiz": None,
            "quiz_index": 0,
            "quiz_answers": [],
            "quiz_submitted": False,
        }
    ]

    st.session_state.active_chat_id = chat_id


if "active_chat_id" not in st.session_state:
    st.session_state.active_chat_id = st.session_state.chats[0]["id"]


if "messages" not in st.session_state:
    st.session_state.messages = []


if "pdf_vectorstore" not in st.session_state:
    st.session_state.pdf_vectorstore = None


if "pdf_name" not in st.session_state:
    st.session_state.pdf_name = None


if "quiz" not in st.session_state:
    st.session_state.quiz = None


if "quiz_index" not in st.session_state:
    st.session_state.quiz_index = 0


if "quiz_answers" not in st.session_state:
    st.session_state.quiz_answers = []


if "quiz_submitted" not in st.session_state:
    st.session_state.quiz_submitted = False


def reset_quiz_widgets():
    for i in range(30):
        key = f"answer_question_{i}"

        if key in st.session_state:
            del st.session_state[key]


def save_active_chat():
    for chat in st.session_state.chats:
        if chat["id"] == st.session_state.active_chat_id:
            chat["messages"] = st.session_state.messages.copy()

            chat["quiz"] = st.session_state.quiz

            chat["quiz_index"] = st.session_state.quiz_index

            chat["quiz_answers"] = st.session_state.quiz_answers.copy()

            chat["quiz_submitted"] = st.session_state.quiz_submitted

            for message in st.session_state.messages:
                if message["role"] == "user":
                    chat["title"] = message["content"][:35]

                    break


def create_new_chat():
    chat_id = str(uuid.uuid4())

    new_chat = {
        "id": chat_id,
        "title": "New Chat",
        "messages": [],
        "quiz": None,
        "quiz_index": 0,
        "quiz_answers": [],
        "quiz_submitted": False,
    }

    st.session_state.chats.insert(0, new_chat)

    st.session_state.active_chat_id = chat_id

    st.session_state.messages = []

    st.session_state.quiz = None
    st.session_state.quiz_index = 0
    st.session_state.quiz_answers = []
    st.session_state.quiz_submitted = False

    reset_quiz_widgets()


def open_chat(chat_id):
    save_active_chat()

    for chat in st.session_state.chats:
        if chat["id"] == chat_id:
            st.session_state.active_chat_id = chat_id

            st.session_state.messages = chat["messages"].copy()

            st.session_state.quiz = chat["quiz"]

            st.session_state.quiz_index = chat["quiz_index"]

            st.session_state.quiz_answers = chat["quiz_answers"].copy()

            st.session_state.quiz_submitted = chat["quiz_submitted"]

            break

    reset_quiz_widgets()

    if (
        st.session_state.quiz is not None
        and st.session_state.quiz_submitted
        and st.session_state.quiz_index < len(st.session_state.quiz)
    ):
        index = st.session_state.quiz_index

        if index < len(st.session_state.quiz_answers):
            answer = st.session_state.quiz_answers[index]

            option_text = st.session_state.quiz[index]["options"][answer]

            st.session_state[f"answer_question_{index}"] = (
                f"{answer}. {option_text}"
            )


@st.cache_resource
def initialize_retriever():
    return get_retriever()


try:
    retriever = initialize_retriever()

except Exception as e:
    st.error(f"Failed to initialize dataset: {e}")
    st.stop()


st.markdown(
    """
<div class="app-header">
    <h1>📖 EduMind</h1>
    <p>Your Personal AI Learning Companion</p>
</div>
""",
    unsafe_allow_html=True,
)

st.markdown(
    "<hr style='margin: 10px 0 25px 0;'>", unsafe_allow_html=True
)

with st.sidebar:
    st.header("⚙️ Settings")

    mode = st.selectbox(
        "Learning Mode",
        [
            "Chat Assistant",
            "Simple Explanation",
            "Summarization",
            "Quiz Generation",
        ],
    )

    difficulty = st.selectbox(
        "Learning Level", ["Beginner", "Intermediate", "Advanced"]
    )

    st.divider()

    st.subheader("📄 Upload Learning Material")

    uploaded_file = st.file_uploader("Upload PDF", type=["pdf"])

    if uploaded_file is not None:
        if st.button("Process PDF", use_container_width=True):
            try:
                with st.spinner("Processing PDF..."):
                    st.session_state.pdf_vectorstore = process_pdf(
                        uploaded_file
                    )

                    st.session_state.pdf_name = uploaded_file.name

                st.success("PDF processed successfully!")

            except Exception as e:
                st.error(f"PDF processing failed: {e}")

    if st.session_state.pdf_name:
        st.success(f"Active PDF: {st.session_state.pdf_name}")

        if st.button("Remove PDF", use_container_width=True):
            st.session_state.pdf_vectorstore = None
            st.session_state.pdf_name = None

            st.rerun()

    st.divider()

    st.divider()
    st.subheader("💬 Chat History")

    if st.button(
        "＋ New Chat", key="new_chat_button", use_container_width=True
    ):
        save_active_chat()
        create_new_chat()
        st.rerun()

    for chat in reversed(st.session_state.chats.copy()):
        is_active = chat["id"] == st.session_state.active_chat_id

        title = chat["title"]

        if is_active:
            title = "📌 " + title
        else:
            title = "💬 " + title

        col1, col2 = st.columns([5, 1])

        with col1:
            if st.button(
                title,
                key=f"chat_{chat['id']}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                open_chat(chat["id"])
                st.rerun()

        with col2:
            if st.button(
                "🗑️",
                key=f"delete_{chat['id']}",
                use_container_width=True,
                help="Delete this conversation",
            ):
                save_active_chat()

                is_deleting_active = (
                    chat["id"] == st.session_state.active_chat_id
                )

                st.session_state.chats = [
                    c for c in st.session_state.chats if c["id"] != chat["id"]
                ]

                if is_deleting_active:
                    reset_quiz_widgets()

                    if st.session_state.chats:
                        next_chat_id = st.session_state.chats[0]["id"]
                        open_chat(next_chat_id)
                    else:
                        create_new_chat()

                st.rerun()

    st.caption(f"{len(st.session_state.chats)} conversations")


if not st.session_state.messages:
    st.markdown("### 👋 Welcome to Study Assistant!")

    st.write(
        "Ask questions, understand difficult topics, "
        "summarize learning materials, or practice "
        "with AI-generated quizzes."
    )


for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])


question = st.chat_input("Ask something about your learning material...")


if question:
    st.session_state.messages.append({"role": "user", "content": question})

    with st.chat_message("user"):
        st.markdown(question)

    if mode == "Quiz Generation":
        try:
            match = re.search(
                r"\b(\d+)\s*(?:soal|pertanyaan|questions?)\b", question.lower()
            )

            if match:
                num_questions = int(match.group(1))

            else:
                num_questions = 5

            if num_questions < 1:
                raise ValueError("Jumlah soal harus minimal 1.")

            if num_questions > 30:
                raise ValueError("Jumlah soal maksimal adalah 30.")

            with st.spinner(f"Generating {num_questions} questions..."):
                quiz = generate_quiz(
                    topic=question,
                    difficulty=difficulty,
                    retriever=retriever,
                    pdf_vectorstore=(st.session_state.pdf_vectorstore),
                    num_questions=num_questions,
                )

            st.session_state.quiz = quiz

            st.session_state.quiz_index = 0

            st.session_state.quiz_answers = []

            st.session_state.quiz_submitted = False

            reset_quiz_widgets()

            response = (
                f"Your quiz with {len(quiz)} questions "
                "has been generated! "
                "Answer the questions below."
            )

        except Exception as e:
            response = f"Failed to generate quiz: {e}"

    else:
        try:
            history = ""

            for message in st.session_state.messages[:-1]:
                role = message["role"]

                history += f"{role}: {message['content']}\n"

            with st.spinner("Thinking..."):
                response = ask_question(
                    question=question,
                    mode=mode,
                    difficulty=difficulty,
                    retriever=retriever,
                    pdf_vectorstore=(st.session_state.pdf_vectorstore),
                    history=history,
                )

        except Exception as e:
            response = f"Something went wrong: {e}"

    st.session_state.messages.append({"role": "assistant", "content": response})

    save_active_chat()

    with st.chat_message("assistant"):
        st.markdown(response)

    st.rerun()


if st.session_state.quiz is not None:
    st.divider()

    st.header("📝 Practice Quiz")

    questions = st.session_state.quiz

    total_questions = len(questions)

    current_index = st.session_state.quiz_index

    if current_index >= total_questions:
        score = sum(
            1
            for i, question_data in enumerate(questions)
            if st.session_state.quiz_answers[i]
            == question_data["correct_answer"]
        )

        percentage = (score / total_questions) * 100

        st.success("🎉 Quiz Completed!")

        st.subheader("Your Final Score")

        st.metric("Score", f"{score}/{total_questions}")

        st.progress(percentage / 100)

        st.write(f"Your accuracy: {percentage:.0f}%")

        st.divider()

        st.subheader("📋 Answer Review")

        for i, question_data in enumerate(questions):
            user_answer = st.session_state.quiz_answers[i]

            correct_answer = question_data["correct_answer"]

            is_correct = user_answer == correct_answer

            with st.expander(
                f"Question {i + 1} - "
                f"{'Correct' if is_correct else 'Incorrect'}"
            ):
                st.write(question_data["question"])

                st.write(f"Your answer: {user_answer}")

                st.write(f"Correct answer: {correct_answer}")

                st.write(f"Explanation: {question_data['explanation']}")

        if st.button("🔄 Try Again", use_container_width=True):
            st.session_state.quiz_index = 0

            st.session_state.quiz_answers = []

            st.session_state.quiz_submitted = False

            reset_quiz_widgets()

            save_active_chat()

            st.rerun()

    else:
        question_data = questions[current_index]

        progress = current_index / total_questions

        st.progress(progress)

        st.caption(f"Question {current_index + 1} of {total_questions}")

        with st.container(border=True):
            st.subheader(f"Question {current_index + 1}")

            st.markdown(f"**{question_data['question']}**")

            options = question_data["options"]

            selected = st.radio(
                "Choose your answer:",
                options=[f"{key}. {value}" for key, value in options.items()],
                index=None,
                key=f"answer_question_{current_index}",
                disabled=st.session_state.quiz_submitted,
            )

            if not st.session_state.quiz_submitted:
                if st.button("Submit Answer", use_container_width=True):
                    if selected is None:
                        st.warning("Please select an answer first.")

                    else:
                        selected_answer = selected[0]

                        st.session_state.quiz_answers.append(selected_answer)

                        st.session_state.quiz_submitted = True

                        save_active_chat()

                        st.rerun()

            else:
                user_answer = st.session_state.quiz_answers[current_index]

                correct_answer = question_data["correct_answer"]

                if user_answer == correct_answer:
                    st.success("🎉 Correct! Great job!")

                else:
                    st.error("❌ Incorrect. Keep learning!")

                st.markdown(f"**Your answer:** {user_answer}")

                st.markdown(f"**Correct answer:** {correct_answer}")

                st.info(f"💡 Explanation: {question_data['explanation']}")

                if current_index < total_questions - 1:
                    button_label = "Next Question"

                else:
                    button_label = "See Final Results 🏆"

                if st.button(button_label, use_container_width=True):
                    st.session_state.quiz_index += 1

                    st.session_state.quiz_submitted = False

                    save_active_chat()

                    st.rerun()


components.html(
    """
    <script>
        function scrollToBottom() {

            const parent = window.parent.document;

            const containers = [
                parent.querySelector('[data-testid="stAppViewContainer"]'),
                parent.querySelector('section.main')
            ];

            containers.forEach(container => {

                if (container) {

                    container.scrollTo({
                        top: container.scrollHeight,
                        behavior: "smooth"
                    });

                }

            });
        }

        setTimeout(scrollToBottom, 200);
        setTimeout(scrollToBottom, 500);
    </script>
    """,
    height=0,
)
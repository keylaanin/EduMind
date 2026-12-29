import re
import uuid
import json
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from rag import (
    ask_question,
    generate_quiz,
    get_retriever,
    process_pdf,
)

st.set_page_config(
    page_title="EduMind AI Study Assistant",
    page_icon="📖",
    layout="wide",
)

css_path = Path(__file__).with_name("style.css")

if css_path.exists():
    st.markdown(
        f"<style>{css_path.read_text(encoding='utf-8')}</style>",
        unsafe_allow_html=True,
    )

LEARNING_MODES = [
    (
        "✦",
        "Chat Assistant",
        "Ask questions about your learning materials.",
    ),
    (
        "💡",
        "Simple Explanation",
        "Understand difficult concepts step by step.",
    ),
    (
        "▤",
        "Summarization",
        "Get the key points from longer lessons.",
    ),
    (
        "✓",
        "Quiz Generation",
        "Practice your understanding with quizzes.",
    ),
]

MODE_NAMES = [mode[1] for mode in LEARNING_MODES]

def new_chat():
    return {
        "id": str(uuid.uuid4()),
        "title": "New Chat",
        "messages": [],
    }


if "current_page" not in st.session_state:
    st.session_state.current_page = "Study Assistant"

if "chats" not in st.session_state:
    first_chat = new_chat()
    st.session_state.chats = [first_chat]
    st.session_state.active_chat_id = first_chat["id"]

if "learning_mode" not in st.session_state:
    st.session_state.learning_mode = "Chat Assistant"

if "pdf_vectorstore" not in st.session_state:
    st.session_state.pdf_vectorstore = None

if "pdf_name" not in st.session_state:
    st.session_state.pdf_name = None


def set_page(page_name):
    st.session_state.current_page = page_name


def select_learning_mode(selected_mode):
    st.session_state.learning_mode = selected_mode
    st.session_state.scroll_target = "chat_end"


def get_active_chat():
    for chat in st.session_state.chats:
        if chat["id"] == st.session_state.active_chat_id:
            return chat

    return st.session_state.chats[0]


def create_chat():
    chat = new_chat()

    st.session_state.chats.insert(0, chat)
    st.session_state.active_chat_id = chat["id"]


def open_chat(chat_id):
    st.session_state.active_chat_id = chat_id
    st.session_state.scroll_target = "last_message"


def delete_chat(chat_id):
    st.session_state.chats = [
        chat
        for chat in st.session_state.chats
        if chat["id"] != chat_id
    ]

    if not st.session_state.chats:
        create_chat()

    elif st.session_state.active_chat_id == chat_id:
        st.session_state.active_chat_id = (
            st.session_state.chats[0]["id"]
        )


with st.sidebar:

    st.markdown(
        '<div class="sidebar-brand">📖 EduMind</div>'
        '<div class="sidebar-caption">'
        'AI STUDY WORKSPACE</div>',
        unsafe_allow_html=True,
    )

    st.divider()

    st.markdown(
        '<div class="sidebar-label">WORKSPACE</div>',
        unsafe_allow_html=True,
    )

    with st.container(key="workspace_nav"):

        st.button(
            "💬 Study Assistant",
            key="nav_study",
            type=(
                "primary"
                if st.session_state.current_page == "Study Assistant"
                else "secondary"
            ),
            use_container_width=True,
            on_click=set_page,
            args=("Study Assistant",),
        )

        st.button(
            "📘 About",
            key="nav_about",
            type=(
                "primary"
                if st.session_state.current_page == "About"
                else "secondary"
            ),
            use_container_width=True,
            on_click=set_page,
            args=("About",),
        )

    page = st.session_state.current_page

    if page == "Study Assistant":

        st.divider()

        st.markdown(
            '<div class="sidebar-label">'
            'CHAT HISTORY</div>',
            unsafe_allow_html=True,
        )

        if st.button(
            "＋ New Chat",
            key="new_chat_button",
            type="primary",
            use_container_width=True,
        ):
            create_chat()
            st.rerun()

        for chat in st.session_state.chats:

            active = (
                chat["id"] == st.session_state.active_chat_id
            )

            col1, col2 = st.columns([5, 1])

            with col1:

                st.button(
                    chat["title"],
                    key=f"open_{chat['id']}",
                    type=(
                        "primary"
                        if active
                        else "secondary"
                    ),
                    use_container_width=True,
                    on_click=open_chat,
                    args=(chat["id"],),
                )

            with col2:

                if st.button(
                    "🗑️",
                    key=f"delete_{chat['id']}",
                    help="Delete chat",
                ):
                    delete_chat(chat["id"])
                    st.rerun()

        st.caption(
            f"{len(st.session_state.chats)} conversations"
        )

        st.divider()

        st.markdown(
            '<div class="sidebar-label">SETTINGS</div>',
            unsafe_allow_html=True,
        )

        mode = st.selectbox(
            "Learning Mode",
            MODE_NAMES,
            key="learning_mode",
        )

        difficulty = st.selectbox(
            "Learning Level",
            [
                "Beginner",
                "Intermediate",
                "Advanced",
            ],
        )

        st.divider()

        st.markdown(
            '<div class="sidebar-label">'
            'LEARNING MATERIALS</div>',
            unsafe_allow_html=True,
        )

        uploaded_file = st.file_uploader(
            "Upload PDF",
            type=["pdf"],
        )

        if uploaded_file is not None:

            if st.button(
                "Process PDF",
                use_container_width=True,
            ):

                try:
                    uploaded_file.seek(0)

                    with st.spinner("Processing PDF..."):

                        st.session_state.pdf_vectorstore = (
                            process_pdf(uploaded_file)
                        )

                        st.session_state.pdf_name = (
                            uploaded_file.name
                        )

                    st.success("PDF processed successfully!")

                except Exception as e:
                    st.error(
                        f"Failed to process PDF: {e}"
                    )

        if st.session_state.pdf_name:

            st.caption(
                f"Active PDF: {st.session_state.pdf_name}"
            )

            if st.button(
                "Remove PDF",
                use_container_width=True,
            ):
                st.session_state.pdf_vectorstore = None
                st.session_state.pdf_name = None
                st.rerun()


if page == "About":

    st.html("""
    <div class="em-about">

        <div class="em-about-hero">

            <div class="em-hero-copy">

                <span class="em-badge">
                    PROJECT OVERVIEW
                </span>

                <h1>About EduMind.</h1>

                <p>
                    Your AI-powered study companion for clearer
                    explanations, focused summaries, and
                    interactive quizzes.
                </p>

                <div class="em-tags">
                    <span>Class 3 AIDA 2</span>
                    <span>Group 4</span>
                    <span>RAG Assistant</span>
                </div>

            </div>

            <div class="em-book-art">

                <svg viewBox="0 0 200 180"
                     xmlns="http://www.w3.org/2000/svg">

                    <circle
                        cx="100" cy="90" r="67"
                        fill="#ffffff10"
                        stroke="#ffffff55"
                    />

                    <ellipse
                        cx="100" cy="90"
                        rx="88" ry="32"
                        transform="rotate(-30 100 90)"
                        fill="none"
                        stroke="#d7caff"
                        stroke-width="1.5"
                    />

                    <g transform="rotate(-10 100 90)">

                        <path
                            d="M34 55 Q67 45 100 67
                               Q133 45 166 55
                               L166 117
                               Q133 108 100 130
                               Q67 108 34 117Z"
                            fill="#9274ef"
                        />

                        <path
                            d="M40 47 Q70 38 100 58
                               L100 121
                               Q70 102 40 109Z"
                            fill="#eee7ff"
                        />

                        <path
                            d="M100 58 Q130 38 160 47
                               L160 109
                               Q130 102 100 121Z"
                            fill="#d5c7ff"
                        />

                        <path
                            d="M100 58 L100 121"
                            stroke="#a38cdd"
                            stroke-width="2"
                        />

                        <g
                            stroke="#a994d9"
                            stroke-width="2"
                            fill="none"
                        >
                            <path d="M48 63 Q70 58 91 72"/>
                            <path d="M48 76 Q70 71 91 85"/>
                            <path d="M48 89 Q70 84 91 98"/>

                            <path d="M109 72 Q130 58 152 63"/>
                            <path d="M109 85 Q130 71 152 76"/>
                            <path d="M109 98 Q130 84 152 89"/>
                        </g>

                    </g>

                    <path
                        d="M158 12 L162 23 L174 27
                           L162 31 L158 43 L154 31
                           L142 27 L154 23Z"
                        fill="#eee7ff"
                    />

                </svg>

            </div>

        </div>

        <section class="em-section">

            <h2>What EduMind Does</h2>

            <div class="em-feature-grid">

                <div class="em-card">
                    <div class="em-icon">✦</div>
                    <h3>Study Assistant</h3>
                    <p>
                        Ask questions and explore learning
                        materials with AI-powered explanations.
                    </p>
                </div>

                <div class="em-card">
                    <div class="em-icon">▤</div>
                    <h3>Summarization</h3>
                    <p>
                        Turn educational content into
                        concise and useful summaries.
                    </p>
                </div>

                <div class="em-card">
                    <div class="em-icon">✓</div>
                    <h3>Interactive Quizzes</h3>
                    <p>
                        Practice with quizzes, answer
                        explanations, and final scores.
                    </p>
                </div>

            </div>

        </section>

        <section class="em-section">

            <h2>Project Members</h2>

            <div class="em-team-grid">

                <div class="em-card em-person">

                    <div class="em-avatar">DL</div>

                    <div>
                        <h3>Dyah Listia Ningrum</h3>
                        <p>Project Member</p>
                    </div>

                </div>

                <div class="em-card em-person">

                    <div class="em-avatar em-avatar-teal">
                        KA
                    </div>

                    <div>
                        <h3>Keyla Anindita</h3>
                        <p>Project Member</p>
                    </div>

                </div>

            </div>

        </section>

        <section class="em-section">

            <h2>Technology Stack</h2>

            <div class="em-card">

                <div class="em-tech-tags">
                    <span>Python</span>
                    <span>Streamlit</span>
                    <span>LangChain</span>
                    <span>GPT-OSS</span>
                    <span>FAISS</span>
                    <span>Sentence Transformers</span>
                    <span>RAG</span>
                </div>

            </div>

        </section>

        <section class="em-section">

            <h2>Database & Dataset</h2>

            <div class="em-card">

                <p><strong>Vector Database</strong><br>FAISS</p>

                <p>
                    <strong>Dataset Source</strong><br>
                    Hugging Face – AI Flashcards 300K QA
                    for EdTech and NLP
                </p>

                <p>
                    <strong>Dataset Used</strong><br>
                    2,000 selected records from the original dataset
                </p>

                <p>
                    <strong>Dataset Language</strong><br>
                    English and Indonesian
                </p>

                <p>
                    <strong>Additional Sources</strong><br>
                    User-uploaded PDF documents
                </p>

            </div>

        </section>

        <div class="em-footer">
            EduMind · Learn Smarter. Understand Better.
        </div>

    </div>
    """)

    st.stop()


@st.cache_resource
def initialize_retriever():
    return get_retriever()


try:
    retriever = initialize_retriever()

except Exception as e:
    st.error(
        f"Failed to initialize dataset: {e}"
    )
    st.stop()


active_chat = get_active_chat()
messages = active_chat["messages"]


st.html("""
<div class="workspace-topbar">

    <span>
        Workspace / Study Assistant
    </span>

    <span class="workspace-status">
        ● &nbsp; Study Mode
    </span>

</div>
""")


if not messages:

    st.html("""
    <div class="study-hero">

        <div class="study-hero-copy">

            <span class="study-badge">
                LEARNING WORKSPACE
            </span>

            <h1>Welcome to EduMind.</h1>

            <p>
                Your personal AI study companion.
                Explore topics, simplify lessons,
                and practice with quizzes.
            </p>

        </div>

        <div class="study-book">
            📖
        </div>

    </div>
    """)

    st.markdown(
        '<div class="study-section-title">'
        'Explore Learning Modes</div>',
        unsafe_allow_html=True,
    )

    for row in range(2):

        columns = st.columns(2)

        for col in range(2):

            index = row * 2 + col

            icon, name, description = (
                LEARNING_MODES[index]
            )

            with columns[col]:

                with st.container(
                    key=f"mode_card_{index}"
                ):

                    st.button(
                        f"**{icon} {name}**  \n{description}",
                        key=f"choose_mode_{index}",
                        type=(
                            "primary"
                            if st.session_state.learning_mode == name
                            else "secondary"
                        ),
                        use_container_width=True,
                        on_click=select_learning_mode,
                        args=(name,),
                    )

else:

    st.markdown(
        '<div class="app-header">'
        '<h1>📖 EduMind</h1>'
        '<p>Your Personal AI Learning Companion</p>'
        '</div>',
        unsafe_allow_html=True,
    )


def move_quiz(quiz_state, direction):
    total = len(quiz_state["questions"])

    if direction == "next":
        quiz_state["index"] = min(
            quiz_state["index"] + 1,
            total,
        )

    elif direction == "previous":
        quiz_state["index"] = max(
            quiz_state["index"] - 1,
            0,
        )


def retry_quiz(quiz_state):
    quiz_state["index"] = 0
    quiz_state["answers"] = [
        None
    ] * len(quiz_state["questions"])

    quiz_state["attempt"] += 1


def display_quiz(quiz_state, quiz_id):

    questions = quiz_state["questions"]
    answers = quiz_state["answers"]

    total = len(questions)
    current = quiz_state["index"]
    attempt = quiz_state["attempt"]

    if total == 0:
        st.warning("No questions were generated.")
        return

    st.html(
        f'<div id="quiz-{quiz_id}"></div>'
    )

    with st.container(
        key=f"quiz_panel_{quiz_id}",
        border=True,
    ):

        st.subheader("📝 Practice Quiz")

        if current >= total:

            score = sum(
                answer == question["correct_answer"]
                for answer, question in zip(
                    answers, questions
                )
            )

            percentage = score / total

            st.success("🎉 Quiz Completed!")

            col1, col2 = st.columns(2)

            with col1:
                st.metric(
                    "Final Score",
                    f"{score}/{total}",
                )

            with col2:
                st.metric(
                    "Accuracy",
                    f"{percentage:.0%}",
                )

            st.progress(percentage)

            st.divider()

            st.subheader("📋 Answer Review")

            for i, question in enumerate(questions):

                user_answer = answers[i]
                correct_answer = question["correct_answer"]

                is_correct = (
                    user_answer == correct_answer
                )

                status = (
                    "✅ Correct"
                    if is_correct
                    else "❌ Incorrect"
                )

                with st.expander(
                    f"Question {i + 1} — {status}"
                ):

                    st.write(question["question"])

                    st.write(
                        f"Your answer: {user_answer or 'Not answered'}"
                    )

                    st.write(
                        f"Correct answer: {correct_answer}"
                    )

                    st.info(
                        f"💡 Explanation: "
                        f"{question.get('explanation', '')}"
                    )

            if st.button(
                "🔄 Try Again",
                key=f"retry_{quiz_id}",
                type="primary",
                use_container_width=True,
            ):

                retry_quiz(quiz_state)

                st.session_state.scroll_target = (
                    f"quiz-{quiz_id}"
                )

                st.rerun()

            return

        question_data = questions[current]

        options = question_data["options"]

        option_keys = list(options.keys())

        saved_answer = answers[current]

        submitted = saved_answer is not None

        st.caption(
            f"Question {current + 1} of {total}"
        )

        st.progress(
            (current + 1) / total
        )

        st.markdown(
            f"### Question {current + 1}"
        )

        st.markdown(
            f"**{question_data['question']}**"
        )

        selected = st.radio(
            "Choose your answer:",
            options=option_keys,
            format_func=lambda key: (
                f"{key}. {options[key]}"
            ),
            index=(
                option_keys.index(saved_answer)
                if saved_answer in option_keys
                else None
            ),
            key=f"answer_{quiz_id}_{attempt}_{current}",
            disabled=submitted,
        )

        if not submitted:

            if st.button(
                "Submit Answer",
                key=f"submit_{quiz_id}",
                type="primary",
                use_container_width=True,
            ):

                if selected is None:

                    st.warning(
                        "Please select an answer first."
                    )

                else:

                    quiz_state["answers"][current] = (
                        selected
                    )

                    st.session_state.scroll_target = (
                        f"feedback-{quiz_id}"
                    )

                    st.rerun()

        if submitted:

            st.html(
                f'<div id="feedback-{quiz_id}"></div>'
            )

            correct_answer = (
                question_data["correct_answer"]
            )

            if saved_answer == correct_answer:

                st.success(
                    "🎉 Correct! Great job!"
                )

            else:

                st.error(
                    "❌ Incorrect. Keep learning!"
                )

            st.markdown(
                f"**Your answer:** {saved_answer}"
            )

            st.markdown(
                f"**Correct answer:** {correct_answer}"
            )

            explanation = question_data.get(
                "explanation",
                "No explanation available.",
            )

            st.info(
                f"💡 Explanation: {explanation}"
            )

        prev_col, next_col = st.columns(2)

        with prev_col:

            if st.button(
                "⬅ Previous Question",
                key=f"previous_{quiz_id}",
                type="primary",
                disabled=current == 0,
                use_container_width=True,
            ):

                move_quiz(
                    quiz_state,
                    "previous",
                )

                st.session_state.scroll_target = (
                    f"quiz-{quiz_id}"
                )

                st.rerun()

        with next_col:

            next_label = (
                "🏆 Final Score"
                if current == total - 1
                else "Next Question ➡"
            )

            if st.button(
                next_label,
                key=f"next_{quiz_id}",
                type="primary",
                disabled=not submitted,
                use_container_width=True,
            ):

                move_quiz(
                    quiz_state,
                    "next",
                )

                st.session_state.scroll_target = (
                    f"quiz-{quiz_id}"
                )

                st.rerun()


for message in messages:

    with st.chat_message(
        message["role"]
    ):

        st.markdown(
            message["content"]
        )

    if message.get("quiz_state"):

        display_quiz(
            message["quiz_state"],
            message["quiz_id"],
        )


st.html(
    '<div id="edumind-chat-end"></div>'
)


question = st.chat_input(
    "Ask something about your learning material..."
)


if question:

    previous_messages = messages.copy()

    messages.append({
        "role": "user",
        "content": question,
    })

    if active_chat["title"] == "New Chat":
        active_chat["title"] = question[:35]

    try:

        if mode == "Quiz Generation":

            match = re.search(
                r"\b(\d+)\s*(?:soal|pertanyaan|questions?)\b",
                question.lower(),
            )

            num_questions = (
                int(match.group(1))
                if match
                else 5
            )

            if not 1 <= num_questions <= 30:

                raise ValueError(
                    "Jumlah soal harus antara 1 sampai 30."
                )

            with st.spinner(
                "Generating quiz..."
            ):

                quiz = generate_quiz(
                    topic=question,
                    difficulty=difficulty,
                    retriever=retriever,
                    pdf_vectorstore=(
                        st.session_state.pdf_vectorstore
                    ),
                    num_questions=num_questions,
                )

            if not quiz:
                raise ValueError(
                    "Quiz generation returned no questions."
                )

            quiz_id = str(uuid.uuid4())

            quiz_state = {
                "questions": quiz,
                "answers": [None] * len(quiz),
                "index": 0,
                "attempt": 0,
            }

            messages.append({
                "role": "assistant",
                "content": (
                    f"Your quiz with {len(quiz)} "
                    "questions is ready!"
                ),
                "quiz_id": quiz_id,
                "quiz_state": quiz_state,
            })

            st.session_state.scroll_target = (
                f"quiz-{quiz_id}"
            )

        else:

            history = "\n".join(
                f"{message['role']}: "
                f"{message['content']}"
                for message in previous_messages
            )

            with st.spinner("Thinking..."):

                response = ask_question(
                    question=question,
                    mode=mode,
                    difficulty=difficulty,
                    retriever=retriever,
                    pdf_vectorstore=(
                        st.session_state.pdf_vectorstore
                    ),
                    history=history,
                )

            messages.append({
                "role": "assistant",
                "content": response,
            })

            st.session_state.scroll_target = (
                "last_message"
            )

    except Exception as e:

        messages.append({
            "role": "assistant",
            "content": f"Something went wrong: {e}",
        })

        st.session_state.scroll_target = (
            "last_message"
        )

    st.rerun()


if "scroll_target" in st.session_state:

    target = st.session_state.pop(
        "scroll_target"
    )

    scroll_script = """
    <script>

    const target = TARGET_VALUE;

    function scrollToTarget() {

        try {

            const doc = window.parent.document;

            let element = null;

            if (target === "last_message") {

                const messages = doc.querySelectorAll(
                    '[data-testid="stChatMessage"]'
                );

                if (messages.length > 0) {
                    element = messages[messages.length - 1];
                }

            } else {

                element = doc.getElementById(target);

            }

            if (element) {

                element.scrollIntoView({
                    behavior: "smooth",
                    block: target.startsWith("quiz-")
                        ? "start"
                        : "end"
                });

            }

        } catch (error) {

            console.log("Auto-scroll unavailable.");

        }

    }

    setTimeout(scrollToTarget, 500);

    </script>
    """

    scroll_script = scroll_script.replace(
        "TARGET_VALUE",
        json.dumps(target),
    )

    components.html(
        scroll_script,
        height=0,
    )
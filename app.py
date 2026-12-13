"""쿨초이 초등 3학년 시험 대비 문제집 (Streamlit)."""
import hmac
import random

import streamlit as st

import bank_korean
import bank_science
import bank_social
import photo_quiz

st.set_page_config(page_title="쿨초이 3학년 시험 대비", page_icon="🐣", layout="centered")

SUBJECTS = {"국어": bank_korean, "사회": bank_social, "과학": bank_science}
LEVELS = {"1. 기본": "기본", "2. 응용": "응용", "3. 심화": "심화"}
BANK_ATTR = {"기본": "BASIC", "응용": "APPLIED", "심화": "ADVANCED"}
CIRCLED = "①②③④⑤"
POINT = 5
SUBJECT_ICONS = {"국어": "📖", "사회": "🌏", "과학": "🔬"}
BANK = "📘 기본 문제집"
TITLE = "쿨초이 3학년 시험 대비 test"

# 화면 꾸미기 (글씨 30% 확대 포함)
STYLE = """
<style>
html { font-size: 130% !important; }
.block-container { max-width: 900px; padding-top: 3.5rem; }
[data-testid="stMarkdownContainer"] p { line-height: 1.6; }

.hero { display: flex; align-items: center; gap: .9rem;
        padding: 0 0 1rem; margin-bottom: 1.1rem; border-bottom: 1px solid #eef0f4; }
.hero .icon { flex: none; width: 3.4rem; height: 3.4rem; border-radius: 50%; background: #fff4cc;
              display: flex; align-items: center; justify-content: center; font-size: 1.9rem; }
.hero .title { font-size: 1.6rem; font-weight: 800; letter-spacing: -.02em;
               line-height: 1.35; word-break: keep-all; }
.hero .sub { color: #8b8f9a; font-size: .8rem; margin-top: .15rem; }

.score { background: #fff; border: 2px solid #e0e7ff; border-radius: 18px;
         padding: .8rem 1.2rem; margin-bottom: .8rem; text-align: center; color: #4b5563; }
.score b { display: block; font-size: 2.1rem; color: #4f46e5; line-height: 1.4; }

/* 채점 버튼 */
.st-key-grade_on button, .st-key-grade_off button, .st-key-retry button,
.st-key-grade_on_bottom button, .st-key-grade_off_bottom button {
    min-height: 3.2rem; border-radius: 999px; font-weight: 800; }
.st-key-grade_on button, .st-key-grade_on_bottom button { border: 0; color: #fff;
    background: linear-gradient(135deg, #10b981, #059669);
    box-shadow: 0 6px 16px rgba(5, 150, 105, .35); }
.st-key-grade_on button:hover, .st-key-grade_on_bottom button:hover { color: #fff; transform: translateY(-2px); }

/* 과목 선택 카드 */
.st-key-subject [data-testid="stElementContainer"], .st-key-subject [data-testid="stRadio"],
.st-key-subject div[role="radiogroup"] { width: 100% !important; }
.st-key-subject div[role="radiogroup"] { display: flex; flex-wrap: nowrap; gap: .7rem; }
.st-key-subject div[role="radiogroup"] > div { flex: 1; display: flex; }
.st-key-subject div[role="radiogroup"] label {
    flex: 1; justify-content: center; margin: 0; padding: .85rem .5rem; cursor: pointer;
    background: #fff; border: 1px solid #e8eaf0; border-radius: 18px;
    box-shadow: 0 2px 8px rgba(17, 24, 39, .05); transition: all .18s ease; }
.st-key-subject div[role="radiogroup"] label:hover {
    transform: translateY(-2px); box-shadow: 0 8px 18px rgba(17, 24, 39, .09); }
.st-key-subject label > div > div:first-child { display: none; }  /* 동그라미 숨김 */
.st-key-subject label div { width: 100%; justify-content: center; text-align: center; margin: 0; padding-left: 0; }
.st-key-subject div[role="radiogroup"] label p {
    font-size: 1.25rem; font-weight: 700; color: #6b7280; text-align: center; }
.st-key-subject div[role="radiogroup"] label:has(input:checked) {
    background: #f5f6ff; border: 2px solid #6366f1; box-shadow: 0 8px 20px rgba(99, 102, 241, .18); }
.st-key-subject div[role="radiogroup"] label:has(input:checked) p { color: #312e81; font-weight: 800; }
div[class*="st-key-q-"] label > div > div:first-child { transform: scale(1.25); margin-right: .35rem; }

/* 문제 보기 */
div[class*="st-key-q-"] label { padding: .25rem 0; cursor: pointer; }
.qnum { display: inline-block; background: #4f46e5; color: #fff; font-weight: 800;
        border-radius: 999px; padding: .1rem .85rem; margin-right: .5rem; }
.qpoint { color: #8b8fa3; font-size: .85rem; }
hr.qline { border: 0; border-top: 3px solid #c7d2fe; margin: 1.4rem 0 1.6rem; }
</style>
"""

state = st.session_state
state.setdefault("answers", {})
state.setdefault("attempts", {})
state.setdefault("photo_sets", {})
state.setdefault("source", BANK)
state.setdefault("graded", None)  # 채점이 열린 (문제집, 회차)
st.markdown(STYLE, unsafe_allow_html=True)


def secret(name: str, default: str = "") -> str:
    try:
        return str(st.secrets.get(name, default))
    except Exception:  # secrets.toml 파일이 없는 경우
        return default


def find_picture(pictures: dict, question: str) -> str:
    """문제 첫 부분이 그림 목록의 제목과 같으면 그 그림을 돌려준다."""
    return next((svg for title, svg in pictures.items() if question.startswith(title)), "")


def bank_questions(subject: str, level: str) -> list:
    module = SUBJECTS[subject]
    return [
        {
            "unit": unit,
            "question": question,
            "answer": answer,
            "wrong": wrong.split("|"),
            "explanation": explanation,
            "concept": module.NOTES[unit],
            "passage": rest[0] if rest else "",
            "picture": find_picture(getattr(module, "PICTURES", {}), question),
        }
        for unit, question, answer, wrong, explanation, *rest in getattr(module, BANK_ATTR[level])
    ]


def show_passage(start: int, questions: list) -> None:
    """같은 지문을 쓰는 문제 묶음 앞에 지문을 한 번 보여준다."""
    passage = questions[start]["passage"]
    end = start
    while end + 1 < len(questions) and questions[end + 1].get("passage") == passage:
        end += 1
    numbers = f"{start + 1}번" if end == start else f"{start + 1}~{end + 1}번"
    lead = "다음 자료를 보고" if "|---" in passage else "다음 글을 읽고"
    st.markdown(f"**※ {lead} 물음에 답하세요. [{numbers}]**")
    with st.container(border=True):
        # 표는 그대로, 일반 글은 줄바꿈을 살려서 출력
        st.markdown(passage if "|---" in passage else passage.replace("\n", "  \n"))


def save_answer(answer_key: tuple, widget_key: str) -> None:
    state.answers[answer_key] = state[widget_key]


def retry(set_id: str) -> None:
    state.attempts[set_id] = state.attempts.get(set_id, 0) + 1
    state.graded = None


def close_grading() -> None:
    state.graded = None


@st.dialog("🔒 채점 비밀번호")
def ask_grade_password(target: tuple) -> None:
    with st.form("grade_form"):
        typed = st.text_input("비밀번호를 입력하세요", type="password")
        submitted = st.form_submit_button("확인", type="primary", use_container_width=True)
    if submitted:
        password = secret("GRADE_PASSWORD", "5133")
        if hmac.compare_digest(typed.encode(), password.encode()):
            state.graded = target
            st.rerun()
        st.error("비밀번호가 맞지 않아요.")


# ───────────────────────── 좌측 탭 ─────────────────────────
with st.sidebar:
    st.header("📚 문제 고르기")
    level_label = st.radio("난이도", list(LEVELS))
    level = LEVELS[level_label]

    st.divider()
    st.header("📷 사진으로 새 문제")
    photos = st.file_uploader(
        f"교재 사진 올리기 (최대 {photo_quiz.MAX_PHOTOS}장)",
        type=["jpg", "jpeg", "png", "webp"],
        accept_multiple_files=True,
    )
    photo_subject = st.selectbox("사진의 과목", list(SUBJECTS))

    shared_key = secret("ANTHROPIC_API_KEY")
    app_password = secret("APP_PASSWORD")
    api_key = ""
    if shared_key and app_password:
        typed = st.text_input("비밀번호", type="password")
        if typed and hmac.compare_digest(typed.encode(), app_password.encode()):
            api_key = shared_key
        elif typed:
            st.caption("비밀번호가 맞지 않아요.")
    else:
        api_key = st.text_input("Anthropic API 키", type="password")

    if st.button(f"✨ '{level}' 새 문제 20개 만들기", use_container_width=True):
        if not photos:
            st.warning("먼저 사진을 올려 주세요.")
        elif not api_key:
            st.warning("비밀번호 또는 API 키를 입력해 주세요.")
        else:
            try:
                with st.spinner("사진을 읽고 문제를 만드는 중이에요. 몇 분 걸릴 수 있어요."):
                    questions = photo_quiz.generate_questions(
                        api_key,
                        [p.getvalue() for p in photos],
                        photo_subject,
                        level,
                        model=secret("MODEL", photo_quiz.DEFAULT_MODEL),
                    )
                name = f"📷 {photo_subject} {level} #{len(state.photo_sets) + 1}"
                state.photo_sets[name] = questions
                state.source = name
                st.success("새 문제를 만들었어요!")
            except Exception as error:
                st.error(f"문제를 만들지 못했어요: {error}")

    if state.photo_sets:
        st.divider()
        st.radio("풀 문제집", [BANK] + list(state.photo_sets), key="source")
        st.caption("사진으로 만든 문제는 새로고침하면 사라져요.")

# ───────────────────────── 본문 ─────────────────────────
st.markdown(
    f'<div class="hero"><div class="icon">🐣</div><div><div class="title">{TITLE}</div>'
    '<div class="sub">국어 · 사회 · 과학 | 5지선다 20문제 | 한 문제 5점</div></div></div>',
    unsafe_allow_html=True,
)
score_area = st.container()

if state.source == BANK:
    with st.container(key="subject"):
        subject = st.radio(
            "과목",
            list(SUBJECTS),
            horizontal=True,
            label_visibility="collapsed",
            format_func=lambda name: f"{SUBJECT_ICONS[name]}  {name}",
        )
    questions = bank_questions(subject, level)
    set_id = f"{subject}|{level}"
    st.subheader(f"{subject} · {level} · 20문제")
    if subject == "국어" and not any(q["passage"] for q in questions):
        st.warning("지문이 없는 예전 국어 파일이에요. GitHub의 bank_korean.py를 새 파일로 바꿔 주세요.")
else:
    questions = state.photo_sets[state.source]
    set_id = state.source
    st.subheader(f"{state.source} · 20문제")

attempt = state.attempts.get(set_id, 0)
target = (set_id, attempt)
if state.graded != target:  # 다른 문제집으로 옮기면 채점이 다시 잠김
    state.graded = None
graded = state.graded == target

with score_area:
    score_box = st.empty()
    left, right = st.columns(2)
    if graded:
        left.button("🔒 채점 닫기", key="grade_off", on_click=close_grading,
                    use_container_width=True)
    elif left.button("📝 채점하기", key="grade_on", use_container_width=True):
        ask_grade_password(target)
    right.button("🔄 다시 풀기", key="retry", on_click=retry, args=(set_id,),
                 use_container_width=True)
    status_area = st.empty()

st.markdown('<hr class="qline">', unsafe_allow_html=True)

score, solved, wrong_numbers = 0, 0, []

for index, item in enumerate(questions):
    number = index + 1
    options = [item["answer"]] + list(item["wrong"])
    random.Random(f"{set_id}|{attempt}|{index}").shuffle(options)

    answer_key = (set_id, attempt, index)
    widget_key = f"q-{set_id}-{attempt}-{index}"
    if widget_key not in state and answer_key in state.answers:
        state[widget_key] = state.answers[answer_key]

    passage = item.get("passage", "")
    if passage and (index == 0 or questions[index - 1].get("passage") != passage):
        show_passage(index, questions)

    body = item["question"].replace("\n", "  \n")
    st.markdown(
        f'<span class="qnum">{number}번</span><span class="qpoint">{POINT}점</span>',
        unsafe_allow_html=True,
    )
    st.markdown(f"**{body}**" if "\n" not in item["question"] else body)
    if item.get("picture"):
        st.image(item["picture"], width="stretch")
    choice = st.radio(
        f"{number}번 답",
        options,
        index=None,
        key=widget_key,
        format_func=lambda text, opts=options: f"{CIRCLED[opts.index(text)]} {text}",
        label_visibility="collapsed",
        disabled=graded,
        on_change=save_answer,
        args=(answer_key, widget_key),
    )

    if choice is not None:
        solved += 1
    correct = choice == item["answer"]
    if correct:
        score += POINT
    else:
        wrong_numbers.append(number)

    if graded:
        answer_mark = f"{CIRCLED[options.index(item['answer'])]} {item['answer']}"
        if correct:
            st.success(f"정답이에요! (+{POINT}점)")
        elif choice is None:
            st.warning(f"안 풀었어요. 정답은 {answer_mark}")
        else:
            st.error(f"아쉬워요. 정답은 {answer_mark}")
        st.info(f"**풀이과정**  \n{item['explanation']}\n\n**개념 설명**  \n{item['concept']}")

    st.markdown('<hr class="qline">', unsafe_allow_html=True)

# 마지막 문제 아래의 채점 버튼
if graded:
    st.button("🔒 채점 닫기", key="grade_off_bottom", on_click=close_grading,
              use_container_width=True)
elif st.button("📝 채점하기", key="grade_on_bottom", use_container_width=True):
    ask_grade_password(target)

score_text = f"{score}점 / 100점" if graded else "채점 전"
if graded:  # 아래에서도 점수를 바로 확인
    st.markdown(f'<div class="score">내 점수<b>{score_text}</b></div>', unsafe_allow_html=True)
score_box.markdown(f'<div class="score">내 점수<b>{score_text}</b></div>', unsafe_allow_html=True)

if graded:
    if wrong_numbers:
        status_area.write("다시 볼 문제: " + ", ".join(f"{n}번" for n in wrong_numbers))
    else:
        status_area.write("🎉 100점! 정말 잘했어요.")
        if f"balloons|{set_id}|{attempt}" not in state:
            state[f"balloons|{set_id}|{attempt}"] = True
            st.balloons()
else:
    status_area.write(f"푼 문제: {solved} / {len(questions)}  ·  다 풀면 '채점하기'를 눌러 주세요.")

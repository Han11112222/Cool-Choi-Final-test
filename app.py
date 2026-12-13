"""쿨초이 초등 3학년 시험 대비 문제집 (Streamlit)."""
import hmac
import random

import streamlit as st

import bank_korean
import bank_science
import bank_social
import photo_quiz

st.set_page_config(page_title="쿨초이 3학년 시험 대비", page_icon="📚", layout="centered")

SUBJECTS = {"국어": bank_korean, "사회": bank_social, "과학": bank_science}
LEVELS = {"1. 기본": "기본", "2. 응용": "응용", "3. 심화": "심화"}
BANK_ATTR = {"기본": "BASIC", "응용": "APPLIED", "심화": "ADVANCED"}
CIRCLED = "①②③④⑤"
POINT = 5
BANK = "📘 기본 문제집"

state = st.session_state
state.setdefault("answers", {})
state.setdefault("attempts", {})
state.setdefault("photo_sets", {})
state.setdefault("source", BANK)


def secret(name: str, default: str = "") -> str:
    try:
        return str(st.secrets.get(name, default))
    except Exception:  # secrets.toml 파일이 없는 경우
        return default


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
        }
        for unit, question, answer, wrong, explanation in getattr(module, BANK_ATTR[level])
    ]


def save_answer(answer_key: tuple, widget_key: str) -> None:
    state.answers[answer_key] = state[widget_key]


def retry(set_id: str) -> None:
    state.attempts[set_id] = state.attempts.get(set_id, 0) + 1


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
st.title("📚 쿨초이 3학년 시험 대비")
score_area = st.container()

if state.source == BANK:
    subject = st.radio("과목", list(SUBJECTS), horizontal=True)
    questions = bank_questions(subject, level)
    set_id = f"{subject}|{level}"
    st.subheader(f"{subject} · {level} · 20문제")
else:
    questions = state.photo_sets[state.source]
    set_id = state.source
    st.subheader(f"{state.source} · 20문제")

attempt = state.attempts.get(set_id, 0)

with score_area:
    score_box = st.empty()
    left, right = st.columns(2)
    graded = left.toggle("✅ 채점", key=f"grade|{set_id}|{attempt}")
    right.button("🔄 다시 풀기", on_click=retry, args=(set_id,), use_container_width=True)
    status_area = st.empty()
    st.divider()

score, solved, wrong_numbers = 0, 0, []

for index, item in enumerate(questions):
    number = index + 1
    options = [item["answer"]] + list(item["wrong"])
    random.Random(f"{set_id}|{attempt}|{index}").shuffle(options)

    answer_key = (set_id, attempt, index)
    widget_key = f"q|{set_id}|{attempt}|{index}"
    if widget_key not in state and answer_key in state.answers:
        state[widget_key] = state.answers[answer_key]

    body = item["question"].replace("\n", "  \n")
    st.markdown(f"**{number}.** `{POINT}점`  \n**{body}**" if "\n" not in item["question"]
                else f"**{number}.** `{POINT}점`  \n{body}")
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
    st.write("")

if graded:
    score_box.metric("내 점수", f"{score}점 / 100점")
    if wrong_numbers:
        status_area.write("다시 볼 문제: " + ", ".join(f"{n}번" for n in wrong_numbers))
    else:
        status_area.write("🎉 100점! 정말 잘했어요.")
        if f"balloons|{set_id}|{attempt}" not in state:
            state[f"balloons|{set_id}|{attempt}"] = True
            st.balloons()
else:
    score_box.metric("내 점수", "채점 전")
    status_area.write(f"푼 문제: {solved} / {len(questions)}  ·  다 풀고 '채점'을 켜 주세요.")

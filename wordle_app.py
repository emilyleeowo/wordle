import random
import urllib.request

import streamlit as st

# ── 設定 ────────────────────────────────────────────────
ANSWER_URL = "https://raw.githubusercontent.com/charlesreid1/five-letter-words/master/sgb-words.txt"  # 常見字，當作謎底
VALID_URL = "https://raw.githubusercontent.com/tabatkins/wordle-list/main/words"  # 大詞庫，用來檢查猜測是否合法
MAX_TRIES = 6
WORD_LEN = 5
FALLBACK = ["apple", "brave", "crane", "dream", "eagle", "flame", "grape", "house", "ivory", "jolly"]

COLORS = {"correct": "#6aaa64", "present": "#c9b458", "absent": "#787c7e", "empty": "#ffffff"}


# ── 詞庫：從網路抓，並用 st.cache_data 快取 ──────────────
@st.cache_data(show_spinner="下載詞庫中…", ttl=24 * 3600)
def load_words(url: str) -> list[str]:
    try:
        with urllib.request.urlopen(url, timeout=10) as r:
            text = r.read().decode("utf-8")
        words = {w.strip().lower() for w in text.splitlines()}
        return sorted(w for w in words if len(w) == WORD_LEN and w.isalpha())
    except Exception:
        return []


# ── 遊戲邏輯 ────────────────────────────────────────────
def evaluate(guess: str, answer: str) -> list[str]:
    """回傳每個字母的狀態：correct / present / absent（正確處理重複字母）"""
    result = ["absent"] * WORD_LEN
    remaining = list(answer)
    for i in range(WORD_LEN):          # 先標出位置完全正確的
        if guess[i] == answer[i]:
            result[i] = "correct"
            remaining[i] = None
    for i in range(WORD_LEN):          # 再標出「有但位置錯」的
        if result[i] == "absent" and guess[i] in remaining:
            result[i] = "present"
            remaining[remaining.index(guess[i])] = None
    return result


def new_game():
    answers = load_words(ANSWER_URL) or FALLBACK
    st.session_state.answer = random.choice(answers)
    st.session_state.guesses = []      # list[(word, states)]
    st.session_state.status = "playing"  # playing / won / lost
    st.session_state.msg = ""


def submit_guess():
    """表單送出時的 callback"""
    guess = st.session_state.guess_input.strip().lower()
    valid = set(load_words(VALID_URL)) | set(load_words(ANSWER_URL)) | set(FALLBACK)

    if st.session_state.status != "playing":
        return
    if len(guess) != WORD_LEN or not guess.isalpha():
        st.session_state.msg = f"請輸入 {WORD_LEN} 個英文字母"
        return
    if guess not in valid:
        st.session_state.msg = f"「{guess}」不在詞庫裡"
        return

    states = evaluate(guess, st.session_state.answer)
    st.session_state.guesses.append((guess, states))
    st.session_state.msg = ""
    if guess == st.session_state.answer:
        st.session_state.status = "won"
    elif len(st.session_state.guesses) >= MAX_TRIES:
        st.session_state.status = "lost"


# ── 畫面元件 ────────────────────────────────────────────
def tile(letter: str, state: str, size: int = 56) -> str:
    color = COLORS[state]
    text_color = "#222" if state == "empty" else "#fff"
    border = "2px solid #d3d6da" if state == "empty" else f"2px solid {color}"
    return (
        f"<div style='width:{size}px;height:{size}px;display:flex;align-items:center;"
        f"justify-content:center;background:{color};color:{text_color};border:{border};"
        f"font-size:{size * 0.5}px;font-weight:700;text-transform:uppercase;border-radius:4px'>"
        f"{letter}</div>"
    )


def render_board():
    rows = []
    for r in range(MAX_TRIES):
        if r < len(st.session_state.guesses):
            word, states = st.session_state.guesses[r]
            cells = "".join(tile(c, s) for c, s in zip(word, states))
        else:
            cells = "".join(tile("", "empty") for _ in range(WORD_LEN))
        rows.append(f"<div style='display:flex;gap:6px;justify-content:center;margin-bottom:6px'>{cells}</div>")
    st.markdown("".join(rows), unsafe_allow_html=True)


def render_keyboard():
    best = {}  # 每個字母目前最佳狀態
    rank = {"absent": 0, "present": 1, "correct": 2}
    for word, states in st.session_state.guesses:
        for c, s in zip(word, states):
            if c not in best or rank[s] > rank[best[c]]:
                best[c] = s
    html = ""
    for row in ["qwertyuiop", "asdfghjkl", "zxcvbnm"]:
        cells = ""
        for c in row:
            if c in best:
                cells += tile(c, best[c], size=34)
            else:
                cells += (
                    "<div style='width:34px;height:34px;display:flex;align-items:center;"
                    "justify-content:center;background:#d3d6da;border-radius:4px;"
                    f"font-weight:700;text-transform:uppercase'>{c}</div>"
                )
        html += f"<div style='display:flex;gap:4px;justify-content:center;margin-bottom:4px'>{cells}</div>"
    st.markdown(html, unsafe_allow_html=True)


# ── 主程式 ──────────────────────────────────────────────
st.set_page_config(page_title="Wordle", page_icon="🟩", layout="centered")
st.title("🟩 Wordle")

if "answer" not in st.session_state:
    new_game()

valid_count = len(load_words(VALID_URL))
if valid_count == 0:
    st.warning("詞庫下載失敗，目前使用內建的小詞庫。請檢查網路後重新整理。")
else:
    st.caption(f"詞庫：{valid_count:,} 個可猜單字")

render_board()

if st.session_state.status == "playing":
    with st.form("guess_form", clear_on_submit=True):
        st.text_input("輸入 5 個字母的英文單字", max_chars=WORD_LEN, key="guess_input")
        st.form_submit_button("送出", on_click=submit_guess, use_container_width=True)
    if st.session_state.msg:
        st.error(st.session_state.msg)
elif st.session_state.status == "won":
    st.success(f"太電了！恭喜你猜對了~!你用了 {len(st.session_state.guesses)} 次")
else:
    st.error(f"菜就多練，答案是 **{st.session_state.answer.upper()}**")

st.divider()
render_keyboard()

if st.button("🔄 重新開始", use_container_width=True):
    new_game()
    st.rerun()

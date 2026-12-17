# ============================================================
#  偽。wordle —— 用 Streamlit 做的猜單字小遊戲
#  單字範圍：台灣高中英文參考詞彙表（約 7000 字）裡的 5 個字母單字
# ============================================================

import random                  # 用來隨機抽題目
import urllib.request          # 用來從網路下載單字表
import streamlit as st         # 用來做網頁畫面

# ---------- 基本設定 ----------

# 台灣高中 7000 單字表（網路上的文字檔，檔案編碼是 gb18030）
ANSWER_URL = "https://raw.githubusercontent.com/mahavivo/english-wordlists/master/%E5%8F%B0%E7%81%A3%E9%AB%98%E4%B8%AD%E8%8B%B1%E6%96%87%E5%8F%83%E8%80%83%E8%A9%9E%E5%BD%99%E8%A1%A8.txt"

# 比較大的英文單字表，用來檢查玩家輸入的是不是真的英文單字
VALID_URL = "https://raw.githubusercontent.com/tabatkins/wordle-list/main/words"

MAX_TRIES = 6                  # 最多可以猜 6 次

# 網路下載失敗時才會用到的備用題庫（格式：單字: 中文意思）
BACKUP_WORDS = {
    "apple": "n.蘋果",
    "brave": "adj.勇敢的",
    "chair": "n.椅子",
    "dream": "n./v.夢；做夢",
    "earth": "n.地球",
    "grape": "n.葡萄",
    "house": "n.房子",
    "light": "n.光；adj.輕的",
    "water": "n.水",
}


# ---------- 函式區 ----------

def download_text(url, encoding):
    """從網路下載文字檔，回傳整份文字"""
    data = urllib.request.urlopen(url, timeout=10).read()
    return data.decode(encoding)


def load_answer_words():
    """下載 7000 單字表，只留下 5 個字母的單字，回傳 {單字: 中文意思}"""
    text = download_text(ANSWER_URL, "gb18030")
    words = {}
    for line in text.splitlines():            # 一行一行處理
        parts = line.split(None, 1)           # 用空白切成「單字」和「詞性＋意思」
        if len(parts) == 0:                   # 空白行就跳過
            continue
        word = parts[0].lstrip("*")           # 有些單字前面有 * 號，把它拿掉
        meaning = ""
        if len(parts) == 2:
            meaning = parts[1].strip()        # strip() 會去掉前後多餘的空白
        # 只收「5 個字母、全部是小寫英文字母」的單字
        if len(word) == 5 and word.isascii() and word.isalpha() and word.islower():
            words[word] = meaning
    return words


def load_valid_words():
    """下載大單字表，回傳 set（用 set 查單字比 list 快）"""
    text = download_text(VALID_URL, "utf-8")
    return set(text.split())


def load_all_words():
    """載入題庫。如果網路失敗，就改用備用題庫"""
    try:
        answers = load_answer_words()
        valid = load_valid_words()
        # 把不是正常英文單字的資料刪掉（例如原始檔裡的打字錯誤）
        clean = {}
        for word in answers:
            if word in valid:
                clean[word] = answers[word]
        answers = clean
        ok = True
    except Exception:
        answers = BACKUP_WORDS
        valid = set(BACKUP_WORDS.keys())
        ok = False
    return answers, valid, ok


def start_new_game():
    """開始新的一局：抽一個新答案，並把紀錄清空"""
    st.session_state.answer = random.choice(list(st.session_state.answers.keys()))
    st.session_state.guesses = []      # 已經猜過的單字
    st.session_state.colors = []       # 每個單字對應的顏色
    st.session_state.game_over = False # 遊戲是否結束
    st.session_state.won = False       # 玩家是否猜對


def check_guess(guess, answer):
    """比對猜的單字和答案，回傳 5 個顏色（green / orange / gray）"""
    result = ["gray", "gray", "gray", "gray", "gray"]   # 先全部當作灰色
    left = list(answer)                                 # 還沒被配對掉的答案字母

    # 第一輪：找綠色（字母對、位置也對）
    for i in range(5):
        if guess[i] == answer[i]:
            result[i] = "green"
            left[i] = ""                                # 這個答案字母已經用掉了

    # 第二輪：找橘色（答案裡有這個字母，但位置不對）
    for i in range(5):
        if result[i] == "gray" and guess[i] in left:
            result[i] = "orange"
            left[left.index(guess[i])] = ""             # 用掉一個，避免重複字母算太多

    return result


def show_board():
    """把目前的猜測結果畫在網頁上（固定 6 列）"""
    for row in range(MAX_TRIES):
        if row < len(st.session_state.guesses):
            # 這一列已經猜過了：每個字母畫成有顏色的方塊
            word = st.session_state.guesses[row]
            colors = st.session_state.colors[row]
            line = ""
            for i in range(5):
                letter = word[i].upper()
                line = line + ":" + colors[i] + "-background[ **" + letter + "** ]  "
            st.markdown(line)
        else:
            # 這一列還沒猜：畫 5 個空格
            st.markdown("⬜ ⬜ ⬜ ⬜ ⬜")


# ---------- 網頁主畫面 ----------

st.set_page_config(page_title="偽。wordle", page_icon="🟩")
st.title("🟩 偽。wordle")

# 第一次進入網頁時：下載單字表，然後開始第一局
if "answers" not in st.session_state:
    with st.spinner("單字表下載中…"):
        answers, valid, ok = load_all_words()
    st.session_state.answers = answers
    st.session_state.valid = valid
    st.session_state.download_ok = ok
    start_new_game()

# 遊戲說明
with st.expander("📖 遊戲說明", expanded=True):
    st.markdown("""
**目標**：在 6 次機會內，猜出電腦選的 5 個字母英文單字。

**玩法**
1. 電腦會從「台灣高中 7000 單字」裡，隨機選一個 5 個字母的單字當答案。
2. 在下面輸入一個 5 個字母的英文單字，按「送出」。
3. 每個字母會變色，告訴你猜得怎麼樣：

| 顏色 | 意思 |
|---|---|
| :green-background[ **綠色** ] | 字母對了，位置也對 |
| :orange-background[ **橘色** ] | 答案裡有這個字母，但位置不對 |
| :gray-background[ **灰色** ] | 答案裡沒有這個字母 |

4. 根據顏色線索，再猜下一個單字。
5. 6 次內猜中就獲勝！結束後會顯示答案和中文意思。

**小提醒**
- 輸入的必須是真的英文單字，不是單字或字數不對**不會**扣次數。
- 答案如果只有一個 E，你猜的單字有兩個 E，只會有一個 E 被標成綠色或橘色。
""")

# 下載失敗的話，提醒玩家
if not st.session_state.download_ok:
    st.warning("單字表下載失敗，目前改用備用的小題庫。")
else:
    st.caption("題庫：台灣高中 7000 單字中的 " + str(len(st.session_state.answers)) + " 個 5 字母單字")

# 輸入區：遊戲還沒結束才顯示
if not st.session_state.game_over:
    with st.form("guess_form", clear_on_submit=True):
        guess = st.text_input("輸入一個 5 個字母的英文單字", max_chars=5)
        submitted = st.form_submit_button("送出")

    # 玩家按下「送出」之後
    if submitted:
        guess = guess.strip().lower()                # 去掉空白、轉小寫

        if len(guess) != 5 or not guess.isalpha():
            st.warning("請輸入 5 個英文字母")
        elif guess not in st.session_state.valid:
            st.warning("「" + guess + "」不是有效的英文單字")
        else:
            # 是有效的猜測：比對顏色，並記錄下來
            colors = check_guess(guess, st.session_state.answer)
            st.session_state.guesses.append(guess)
            st.session_state.colors.append(colors)

            if guess == st.session_state.answer:     # 猜對了
                st.session_state.game_over = True
                st.session_state.won = True
            elif len(st.session_state.guesses) == MAX_TRIES:   # 次數用完了
                st.session_state.game_over = True

            if st.session_state.game_over:
                st.rerun()                           # 重新整理畫面，輸入框就會消失

# 顯示目前已猜 幾次 / 總次數，以及棋盤
st.caption("已猜 " + str(len(st.session_state.guesses)) + " / " + str(MAX_TRIES) + " 次")
show_board()

# 遊戲結束：顯示結果
if st.session_state.game_over:
    answer = st.session_state.answer
    meaning = st.session_state.answers[answer]       # 查這個單字的中文意思
    if st.session_state.won:
        st.success(f"答對了，你太電了!！答案是 {answer.upper()}（{meaning}），你用了 {len(st.session_state.guesses)} 次")
    else:
        st.error(f"好可惜，次數用完了，再接再厲!答案是 {answer.upper()}（{meaning}）")

# 重新開始的按鈕（按下去會執行 start_new_game）
st.button("🔄 重新開始", on_click=start_new_game)

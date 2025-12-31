import streamlit as st
import pandas as pd
import random
import os

# --- 1. アプリの設定 ---
st.set_page_config(page_title="Accounting English Quiz", layout="centered")

# クイズの1セットの問題数
QUIZ_LENGTH = 10

# ファイルと表示名のマッピング
FILES = {
    "financial": {"file": "financial_vocab.csv", "name": "📘 財務会計 (Financial)", "desc": "B/S, P/L, IFRS, GAAPなど"},
    "managerial": {"file": "managerial_vocab.csv", "name": "📗 管理会計 (Managerial)", "desc": "原価計算, 予算, CVP分析など"},
    "audit": {"file": "audit_vocab.csv", "name": "📙 監査 (Audit)", "desc": "内部統制, 監査手続, リスクなど"}
}

# --- 2. データ読み込み関数（デバッグ強化版） ---
# トラブルシューティングのためキャッシュ(@st.cache_data)は一時的に外しています
def load_data(category_key):
    try:
        # app.py のある場所を基準にする
        current_dir = os.path.dirname(os.path.abspath(__file__))
        filename = FILES[category_key]["file"]
        file_path = os.path.join(current_dir, filename)
        
        # A. ファイル存在チェック
        if not os.path.exists(file_path):
            # フォルダの中身を確認して表示する（デバッグ用）
            files_in_dir = os.listdir(current_dir)
            return f"エラー: ファイル '{filename}' が見つかりません。\n\n現在のフォルダ: {current_dir}\n\nフォルダ内のファイル一覧: {files_in_dir}"

        # B. CSV読み込みトライ
        try:
            df = pd.read_csv(file_path, encoding='utf-8')
        except UnicodeDecodeError:
            # Shift-JISで保存されてしまった場合の救済措置
            df = pd.read_csv(file_path, encoding='shift-jis')
        except Exception as csv_err:
            return f"CSV読込エラー: {str(csv_err)}"
        
        # C. データ形式チェック
        if 'term' not in df.columns or 'meaning' not in df.columns:
            return f"データ形式エラー: '{filename}' に必要な列（term, meaning）が含まれていません。\n検出された列: {list(df.columns)}"
            
        return df.to_dict('records')

    except Exception as e:
        return f"予期せぬエラー: {str(e)}"

# --- 3. セッション初期化 ---
if 'initialized' not in st.session_state:
    st.session_state['initialized'] = True
    st.session_state['selected_category'] = None
    st.session_state['score'] = 0
    st.session_state['quiz_finished'] = False
    st.session_state['current_set_data'] = []
    st.session_state['current_q_index'] = 0
    st.session_state['answer_submitted'] = False 
    st.session_state['user_choice'] = None
    st.session_state['current_options'] = []
    st.session_state['correct_answer'] = ""
    st.session_state['error_message'] = None # エラーメッセージ保持用

# --- 4. クイズ開始・リセット関数 ---
def start_quiz(category_key):
    # エラー状態をリセット
    st.session_state['error_message'] = None
    
    # カテゴリをセット
    st.session_state['selected_category'] = category_key
    
    # データをロード
    result = load_data(category_key)
    
    # 結果が文字列ならエラーメッセージ
    if isinstance(result, str):
        st.session_state['error_message'] = result
        st.session_state['current_set_data'] = []
        return
    
    vocab_data = result
    
    if not vocab_data:
        st.session_state['error_message'] = "データファイルの中身が空です。"
        st.session_state['current_set_data'] = []
        return

    # 問題セットを作成
    sample_size = min(QUIZ_LENGTH, len(vocab_data))
    st.session_state['current_set_data'] = random.sample(vocab_data, sample_size)
    
    # 各種変数をリセット
    st.session_state['current_q_index'] = 0
    st.session_state['score'] = 0
    st.session_state['quiz_finished'] = False
    st.session_state['answer_submitted'] = False
    st.session_state['current_options'] = []

def go_home():
    st.session_state['selected_category'] = None
    st.session_state['current_set_data'] = []
    st.session_state['error_message'] = None

# --- 5. 個別問題のセットアップ関数 ---
def setup_question():
    if not st.session_state['current_set_data']:
        return

    idx = st.session_state['current_q_index']
    if idx < len(st.session_state['current_set_data']):
        current_word = st.session_state['current_set_data'][idx]
        correct = current_word['meaning']
        
        if not st.session_state['current_options']:
            cat_key = st.session_state['selected_category']
            result = load_data(cat_key)
            if isinstance(result, list):
                all_meanings = [w['meaning'] for w in result]
                distractors = [m for m in all_meanings if m != correct]
                
                if len(distractors) < 3:
                    wrong = distractors
                else:
                    wrong = random.sample(distractors, 3)
                    
                options = wrong + [correct]
                random.shuffle(options)
                
                st.session_state['current_options'] = options
                st.session_state['correct_answer'] = correct

# 問題セットアップ実行
if st.session_state['selected_category'] and not st.session_state['quiz_finished']:
    setup_question()

# --- 6. メイン画面構築 ---

# サイドバー
with st.sidebar:
    st.header("⚙️ 設定")
    if st.button("🔄 アプリをリセット", help="最初からやり直します"):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()
    
    if st.session_state['selected_category']:
        st.markdown("---")
        if st.button("🏠 メニューに戻る"):
            go_home()
            st.rerun()

# エラーがあれば最優先で表示
if st.session_state.get('error_message'):
    st.error("⚠️ データの読み込みに失敗しました")
    st.code(st.session_state['error_message'], language="text")
    st.button("閉じる", on_click=lambda: st.session_state.update({'error_message': None}))
    st.stop() # 処理をここで止める

# A. メニュー画面（カテゴリ未選択時）
if st.session_state['selected_category'] is None:
    st.title("📊 Accounting English Quiz")
    st.markdown("学習したい分野を選択してください。")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.info(FILES["financial"]["desc"])
        if st.button(FILES["financial"]["name"], use_container_width=True):
            start_quiz("financial")
            st.rerun()
            
    with col2:
        st.success(FILES["managerial"]["desc"])
        if st.button(FILES["managerial"]["name"], use_container_width=True):
            start_quiz("managerial")
            st.rerun()
            
    with col3:
        st.warning(FILES["audit"]["desc"])
        if st.button(FILES["audit"]["name"], use_container_width=True):
            start_quiz("audit")
            st.rerun()

# B. クイズ画面
else:
    cat_key = st.session_state['selected_category']
    cat_name = FILES[cat_key]["name"]
    
    st.title(f"{cat_name}")
    
    # データロード失敗時のガード
    if not st.session_state['current_set_data']:
        st.warning("データセットが空です。メニューに戻ってやり直してください。")
        st.stop()

    if not st.session_state['quiz_finished']:
        quiz_data = st.session_state['current_set_data']
        idx = st.session_state['current_q_index']
        total_q = len(quiz_data)
        
        current_word = quiz_data[idx]
        
        # 進捗
        st.progress((idx) / total_q)
        st.caption(f"Question {idx + 1} / {total_q} | {current_word.get('category', '')}")
        
        st.subheader("What is the meaning of:")
        st.markdown(f"# **{current_word['term']}**")
        
        # 回答フォーム
        if not st.session_state['answer_submitted']:
            with st.form(key='quiz_form'):
                user_choice = st.radio("意味を選択:", st.session_state['current_options'])
                if st.form_submit_button('回答する'):
                    st.session_state['answer_submitted'] = True
                    st.session_state['user_choice'] = user_choice
                    st.rerun()
        # 結果表示
        else:
            correct = st.session_state['correct_answer']
            if st.session_state['user_choice'] == correct:
                st.success("✅ Correct!")
            else:
                st.error(f"❌ Incorrect... 正解: {correct}")
            
            st.markdown("### 📝 Example")
            st.write(f"**EN:** {current_word['example']}")
            if 'example_jp' in current_word and pd.notna(current_word['example_jp']):
                st.write(f"**JP:** {current_word['example_jp']}")
            
            st.write("---")
            col_next, _ = st.columns([1, 2])
            with col_next:
                btn_text = "次の問題へ ➡" if idx + 1 < total_q else "結果を見る 🏆"
                if st.button(btn_text, type="primary"):
                    if st.session_state['user_choice'] == correct:
                         st.session_state['score'] += 1
                    
                    if idx + 1 < total_q:
                        st.session_state['current_q_index'] += 1
                        st.session_state['answer_submitted'] = False
                        st.session_state['current_options'] = []
                    else:
                        st.session_state['quiz_finished'] = True
                    st.rerun()

        if idx > 0:
            st.write("") 
            if st.button("⬅ 前の問題に戻る"):
                st.session_state['current_q_index'] -= 1
                st.session_state['answer_submitted'] = False 
                st.session_state['current_options'] = []
                st.rerun()

    else:
        st.balloons()
        st.header("🏆 Set Completed!")
        st.metric("Your Score", f"{st.session_state['score']} / {len(st.session_state['current_set_data'])}")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🏠 メニューに戻る"):
                go_home()
                st.rerun()
        with col2:
            if st.button("🔄 同じコースで新しい問題"):
                start_quiz(cat_key)
                st.rerun()
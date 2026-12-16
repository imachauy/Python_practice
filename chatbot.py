import os
from dotenv import load_dotenv
import tkinter as tk
import pandas as pd
from openai import OpenAI
import csv
import unicodedata # 半角文字かどうかを判定する

# 同ディレクトリの .env ファイルを読み込む（ファイル名が「env」の場合は load_dotenv("env") に変更）
load_dotenv()

# .envファイルからAPIキーを取得
API_Key = os.getenv("OPENAI_API_KEY")

# (join_nに関連) 半角文字かどうかを判定する
def is_half_width(char):
    """
    半角文字かどうかを判定する。
    半角文字: ASCII文字や半角カタカナなど
    全角文字: 日本語漢字、ひらがな、全角アルファベットなど
    """
    char_width = unicodedata.east_asian_width(char)
    return char_width in ('Na', 'H')  # 'Na'は半角英数字、'H'は半角カタカナなど

# (update_bubble_textに関連) 全角35文字で改行し、ウインドウ内に収まるようにする
def join_n(res):
    '''
    適切に改行できるように、resを１文字ずつcurrent_lineに格納していく。
    '''
    new_res = "" # 出力用のstr
    current_line = "" # 改行までの文字を入れておく
    current_count = 0  # 幅のカウント

    for char in res: # resのそれぞれの文字に対してfor文をまわす
        if char == '\n':  # 改行があれば
            new_res += current_line + '\n' # new_resにcurrent_lineを追加し、改行も追加
            current_line = "" # current_lineをリセット
            current_count = 0 # 幅のカウントを0にする
        else:
            current_line += char 
            # 半角は0.55、全角は1としてカウント
            current_count += 0.55 if is_half_width(char) else 1 # if elseを1行で書く(三項演算子)
            if current_count >= 35:  # 35文字分の幅に達したら改行を追加
                new_res += current_line + '\n' # new_resにcurrent_lineを追加し、改行も追加
                current_line = "" # current_lineをリセット
                current_count = 0 # 幅のカウントを0にする
    if current_line:  # 残った文字があれば
        new_res += current_line # new_resに追加
    return new_res

#テキストの配置と体裁、図形の配置を決める
def update_bubble_text(query, response):
    global y # 吹き出しを描画する位置を決めるための変数
    height = 16 # テキスト1行ぶんの高さを定義
    
    # 質問、回答それぞれに改行を追加
    displayed_query = join_n(query)
    displayed_response = join_n(response)  
    # 質問、回答それぞれの表示行数を得る
    # .split("\n")により回答を分けてリスト化し、そのリストの長さをlenで求めることで表示行数を出す
    text_lines_q = len(displayed_query.split("\n"))
    text_lines_r = len(displayed_response.split("\n"))

    # 質問用の吹き出し（青）を描画する
    canvas.create_polygon(
        10, 20 + y,
        470, 20 + y,
        480, 30 + y,
        480, 30 + text_lines_q*height + y,
        470, 40 + text_lines_q*height + y,
        40, 40 + text_lines_q*height + y,
        30, 30 + text_lines_q*height + y,
        30, 30 + y,
        smooth=False, fill="#f0f8ff", outline="#a0c4ff", width=2
    )
    # tk.Labelで描画するテキストを設定
    new_label = tk.Label(canvas, text=displayed_query, justify="left", bg="#f0f8ff", fg="black")
    # テキストを描画。20+yが吹き出しの一番上を指し、+5することで吹き出しの中にテキストを配置するようにする。tk.NWで左上にテキストを配置するようにする
    canvas.create_window(35, 20 + y + 5, window=new_label, anchor=tk.NW)

    # 回答用の吹き出し（赤）を描画する
    canvas.create_polygon(
        30, 60 + text_lines_q*height + y,
        20, 70 + text_lines_q*height + y,
        20, 70 + text_lines_q*height + text_lines_r*height + y,
        30, 80 + text_lines_q*height + text_lines_r*height + y,
        460, 80 + text_lines_q*height + text_lines_r*height + y,
        470, 70 + text_lines_q*height + text_lines_r*height + y,
        470, 70 + text_lines_q*height + y,
        490, 60 + text_lines_q*height + y,
        smooth=False, fill="#ffcccc", outline="#cc0000", width=2
    )
    # tk.Labelで描画するテキストを設定
    new_label = tk.Label(canvas, text=displayed_response, justify="left", bg="#ffcccc", fg="black")
    # テキストを描画。20+yが吹き出しの一番上を指し、+text_lines_q*heightで質問の下、+5することで吹き出しの中にテキストを配置するようにする。tk.NWで左上にテキストを配置するようにする
    canvas.create_window(35, 60 + text_lines_q*height + y + 5, window=new_label, anchor=tk.NW)

    # スクロールの範囲を更新（"all"で全てのやり取りを参照できるようにする）
    canvas.config(scrollregion=canvas.bbox("all"))

    # yの値を更新
    y += text_lines_q*height + text_lines_r*height + 80

# 過去のログをcsvから抽出してプロンプトを作成し、回答を返す
def get_answer(user_input):
    prompt = "最後のA:に続く答えを返してください。\n"
    discussion = ""
    df_history = pd.read_csv("chat_history.csv")
    df_specifichistory = df_history[df_history["n_thread"]==current_n_thread].reset_index(drop=True)
    for i in range(len(df_specifichistory)):
        discussion += "Q:"+df_specifichistory["query"][i]+"\n"
        discussion += "A:"+df_specifichistory["response"][i]+"\n"
    text_format = """
    Q:{}
    A:
    解答の際は以下に注意してください。
- 出力には「A:」という文字を含めないこと。
- マークダウン表記をしないこと。
- なるべく改行をしないこと。
    """.format(user_input) # 最後に入力されたユーザの質問を{}に含める。注意事項を追加する。strが複数行にわたる場合は"３つでくくる

    # .envから読み込んだAPIキーを使用してクライアントを初期化
    client = OpenAI(api_key=API_Key)
    completion = client.chat.completions.create(
        model="gpt-6-luna",
        messages=[
            {"role": "user", "content": prompt + discussion + text_format}
        ],
    )
    res = completion.choices[0].message.content
    return res

# 指定した番号のボタンを作成する
def produce_button(n):
    button_history = tk.Button(root, text=str(n)) # nと書かれたボタンを作成
    button_history.grid(row=(n-1)%10+1, column=(n-1)//10+1) # 位置をgridで決定
    button_history.bind("<Button-1>", on_history) # ボタンを押した際にon_historyが起動するように設定。<Button-1>はなんでもよい

# 「送信する」ボタンを押したときに起こる挙動を管理する
def on_submit():
    global n_thread
    global current_n_thread
    user_input = text_box.get("1.0", tk.END).strip() # 入力されたテキストを取得
    if user_input: # 質問boxに何かあるとき（無闇に送信ボタンを押しても何も起こらないようにする）
        if y == 0: # 新しい質問をするとき⇒y==0のとき
            n_thread += 1 # 総thread数を+1する
            current_n_thread = n_thread # 最新のthreadに移行
            produce_button(current_n_thread) # 現在threadのボタンを作成し、設置
        response = get_answer(user_input) # APIを用いて回答を得る
        # csvに質問と回答を保存
        with open('chat_history.csv', 'a') as f:
            writer = csv.writer(f)
            writer.writerow([current_n_thread, user_input, response])       
        update_bubble_text(user_input, response) # 最新のやりとりをwindowに反映
        text_box.delete("1.0", tk.END) # 入力ウィンドウの文字を削除

# historyボタンを押したときに、質問の履歴を表示し、続きの質問ができる状態にする
def on_history(event):
    global current_n_thread
    on_initial() # まず初期化する
    button = event.widget # 押されたボタンの内容を取得
    button_num = int(button["text"]) # 押されたボタンの内容のうち、ボタンに書かれている数字をint型で取得
    current_n_thread = button_num # 表示する会話の番号を更新
    df_history = pd.read_csv("chat_history.csv") # 会話の履歴の読み込み
    df_specifichistory = df_history[df_history["n_thread"]==current_n_thread].reset_index(drop=True) # 表示する会話のみ抽出
    for i in range(len(df_specifichistory)):
        update_bubble_text(df_specifichistory["query"][i], df_specifichistory["response"][i]) # 抽出した会話を1行ずつウィンドウに表示する
    # text_box.delete("1.0", tk.END) # コメントを外してもよい。入力ウィンドウを消去する。どのようにユーザが使うかを考える。

# 「新しいチャット」ボタンを押したときに、盤面を初期化する
def on_initial():
    global y
    canvas.delete("all") # canvasを全て消去する
    y = 0 # 吹き出しの開始位置を初期状態に戻す
    # text_box.delete("1.0", tk.END) # コメントを外してもよい。入力ウィンドウを消去する。どのようにユーザが使うかを考える。

# 起動時にいままでの状態を復帰
def settings_at_first():
    global n_thread
    df_history = pd.read_csv("chat_history.csv") # 会話の履歴の読み込み
    max_df_history = 0 if len(df_history) == 0 else max(df_history["n_thread"]) # 今までにいくつの会話が行われたかをn_threadから取得。max関数はデータがないとエラーとなるため、会話がない場合を例外として処理
    n_thread = max_df_history # 会話の個数をn_threadに格納
    for i in range(1, n_thread+1):
        produce_button(i) # 各会話のボタンを作成
    return

# 吹き出しをどこに作るか、座標を参照する
y = 0
#いくつthreadがあるか
n_thread = 0
#今何番目のthreadを編集しているか
current_n_thread = 0

# メインウィンドウの作成
root = tk.Tk()
root.title("MokuniBot")

# ①タイトル
label = tk.Label(root, text="お手伝いできることはありますか？", font=25)
label.grid(row=0, column=0, sticky=tk.W)

# ②チャット表示用キャンバス
# フレームの作成
frame = tk.Frame(root)
frame.grid(row=1, column=0, rowspan=10)

# キャンバスの作成
canvas = tk.Canvas(frame, bg="white", width=500, height=400)
canvas.grid(row=1, column=0, rowspan=10)

# スクロールバーの作成
scrollbar = tk.Scrollbar(frame, orient=tk.VERTICAL, command=canvas.yview)
scrollbar.grid(row=1, column=1, sticky="ns", rowspan=10)

# キャンバスとスクロールバーの連携
canvas.config(yscrollcommand=scrollbar.set)

# キャンバスにスクロール可能な内容を追加
content_frame = tk.Frame(canvas)
canvas.create_window((0, 0), window=content_frame, anchor="nw")

# ③説明
label = tk.Label(root, text="MokuniBotに質問を入力してください:")
label.grid(row=11, column=0, sticky=tk.W)

# ④複数行の入力ボックスの作成
text_box = tk.Text(root, width=80, height=5)  # 幅40文字、高さ5行
text_box.grid(row=12, column=0, rowspan=2)

# ⑤送信ボタンの作成
button_submit = tk.Button(root, text="質問する", command=on_submit)
button_submit.grid(row=12, column=1)

# ⑥初期化ボタンの作成
button_initiate = tk.Button(root, text="新しいチャット", command=on_initial)
button_initiate.grid(row=13, column=1)

# ⑦保存していた盤面を開く
settings_at_first()

# メイン
root.mainloop()
import os
from dotenv import load_dotenv
from openai import OpenAI

# 同ディレクトリの .env ファイルを読み込む
load_dotenv()

# 環境変数からAPIキーを取得してクライアントを初期化
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

response = client.responses.create(
    model="gpt-6-luna", # モデルの指定
    input="バターはバターでも食べられないバターってな〜んだ？" # プロンプトの指定
)

# IDLEで出力を確認
print(response.output_text)
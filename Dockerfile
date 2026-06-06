# Streamlitアプリを動かすための軽量なPythonイメージ
FROM python:3.12-slim

WORKDIR /app

# 先に依存だけインストール(コード変更のたびに入れ直さないための定番)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# アプリ本体をコピー
COPY . .

EXPOSE 8501

# Streamlitを起動。0.0.0.0 にしないとコンテナ外(ブラウザ)から見えない
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501"]

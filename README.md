# Hands on modul 3.1

## Petunjuk setup
### Setup environment variables
Hands on ini memerlukan setup environment variables. Copy file .env.example pada repository ini, lalu namakan sebagai .env. Kemudian isi:
 - `API_KEY_LLM` dengan API key Gemini yang sudah anda dapatkan sebelumnya.
 - `LANGFUSE_SECRET_KEY` secret key yang dibuat dari dashboard langfuse
 - `LANGFUSE_PUBLIC_KEY` public key yang dibuat dari dashboard langfuse
 - `LANGFUSE_BASE_URL` URL langfuse yang dipakai, baik lokal maupun menggunakan layanan mereka

Jika anda menggunakan uv, environment variable dalam .env bisa langsung dimasukkan saat script dijalankan sesuai cara di bawah.

Jika anda menggunakan pip, anda perlu menginstall library tambahan:
```sh
pip install python-dotenv
```

Lalu anda perlu menambahkan ini di awal setiap script:
```py
from dotenv import load_dotenv
load_dotenv()
```

### Rute 1: Menggunakan uv
Pastikan anda sudah menginstall uv. Silahkan ikuti petunjuk instalasinya pada [link ini](https://docs.astral.sh/uv/getting-started/installation/).

Pertama, buat sebuah environment uv dengan perintah
```sh
uv init
```

Kemudian anda bisa langsung install library yang dibutuhkan:
```sh
uv add langchain-google-genai opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp opentelemetry-instrumentation-logging
```

Untuk menjalankan sebuah script:
```sh
uv run --env-file .env /path/ke/script.py
```
### Rute 2: Menggunakan pip
Pertama, buat sebuah virtual environment  dengan perintah
```sh
python -m venv env # akan membuat virtual environment yang disimpan dalam ./env
```

Kemudian anda perlu mengaktifkan virtual environment yang sudah dibuat.
```sh
# macos/linux
./env/scripts/activate
# windows
./env/Scripts/activate.bat
```

Kemudian anda bisa langsung install library yang dibutuhkan:
```sh
pip install openai langchain-openai langchain-google-genai langgraph jinja2 json-repair tavily
```

Untuk menjalankan sebuah script (pastikan sudah mengaktifkan virtual environment):
```
python /path/ke/script.py
```
### Catatan penting

Pastikan anda sudah menjalankan Langfuse secara lokal atau sudah memiliki akses ke layanan Langfuse sebelum menjalankan kode ke-4

## Penjelasan kode yang tersedia
1. [simple_logging.py](handson/simple_logging.py) - Contoh menambahkan log sederhadan ke dalam aplikasi.
2. [structured_logging_simple.py](handson/structured_logging_simple.py) - Contoh menggunakan formatter untuk implementasi structured logging
3. [structured_logging_example_otel.py](handson/structured_logging_example_otel.py) - Contoh membagi sistem menjadi trace dan span secara manual
4. [langfuse_demo.py](handson/langfuse_demo.py) - Demo langfuse

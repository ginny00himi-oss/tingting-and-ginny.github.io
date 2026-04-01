# FontSense

A web-based font decision tool for designers.

Designers often look at a poster, website, or brand visual and immediately ask: *"What font is this?"* But identifying a typeface is only the beginning. They also need to know what the font represents, when it should be used, and what other fonts might fit a new design concept. FontSense helps answer these questions through **font recognition**, **font knowledge**, and **intelligent recommendations** — making type decisions faster and more informed.

## Design Presentation (GitHub Pages)

**[View the Design Presentation Online](https://ginny00himi-oss.github.io/tingting-and-ginny.github.io/)** — Bilingual (中/EN) interactive slideshow covering design philosophy, Swiss International Style, UI/UX decisions, and more. No installation needed.

## Demo Video

[Watch on YouTube](https://youtu.be/o74q-6hb5oU)

## Features

- **Font Identification** — Upload or capture an image and the system identifies the typeface using cloud vision AI, with confidence-ranked candidates.
- **Font Knowledge Library** — 57 curated fonts with designer history, design philosophy, usage guidance, and pairing suggestions.
- **Font Recommendation** — Describe your design intent in natural language and get font suggestions with match scores and reasons. Filter by headline/body, screen/print, and English/Chinese.
- **Bilingual** — Full English/Chinese interface and content switching.

## Getting Started

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Keys

Copy `.env.example` to `.env` and fill in at least one API key:

```bash
cp .env.example .env
```

> **No API keys are included in this repository.** You must obtain your own keys from the services listed below.

### 3. Run the Server

```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

Then open **http://localhost:8000** in your browser.

## API Services Used

This project uses external API services for font recognition and knowledge generation. You need to obtain your own API key from at least one of the following:

| Service | Purpose | Sign Up |
|---------|---------|---------|
| **DashScope (Alibaba Cloud)** | Vision recognition & LLM translation | [https://dashscope.aliyun.com](https://dashscope.aliyun.com) |
| **OpenAI** | GPT-4o-mini vision recognition | [https://platform.openai.com](https://platform.openai.com) |
| **Zhipu AI** | GLM-4V vision recognition | [https://open.bigmodel.cn](https://open.bigmodel.cn) |
| **SiliconFlow** | Vision recognition | [https://siliconflow.cn](https://siliconflow.cn) |

> DashScope is recommended as the primary API — it powers both font recognition and bilingual content translation.

## Optional: Local AI with Ollama

For offline use, install [Ollama](https://ollama.com/download) and pull the required models:

```bash
ollama pull qwen2.5:3b      # Font knowledge generation
ollama pull moondream        # Local image recognition
```

## Project Structure

```
font-tool/
├── app.py                  # FastAPI entry point
├── requirements.txt        # Python dependencies
├── .env.example            # API key template (no keys included)
├── frontend/               # Frontend (HTML/CSS/JS)
│   ├── index.html
│   ├── css/style.css
│   └── js/
├── workstream_a/           # Font recognition module
│   ├── api.py
│   ├── classifier.py
│   └── cloud_vision.py
└── workstream_b/           # Font knowledge & recommendation module
    ├── api.py
    ├── database.py
    ├── recommender.py
    └── data/seed_data.json
```

## Group Members

| Name (English) | Name (Chinese) | Student ID |
|----------------|---------------|------------|
| Zhong Tingting | 钟婷婷 | MC569197 |
| Guo Haimei | 郭海媚 | MC569179 |

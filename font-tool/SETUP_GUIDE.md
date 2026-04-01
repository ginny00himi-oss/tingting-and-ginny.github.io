# FontSense — 本地部署指南

## 项目简介
FontSense 是一个字体识别 + 字体科普 + 字体推荐工具，支持拍照/上传图片识别字体，查看字体背景知识，以及根据设计描述获取字体推荐。

---

## 一、环境要求

| 项目 | 要求 |
|------|------|
| **Python** | 3.10 或更高 |
| **Ollama** | 可选，用于本地 LLM 生成字体知识 |
| **操作系统** | Windows 10/11, macOS, Linux 均可 |

---

## 二、快速开始（3 步启动）

### Step 1: 安装 Python 依赖

在项目根目录（`font-tool/`）打开终端，运行：

```bash
pip install -r requirements.txt
```

### Step 2: 配置 API Key

复制 `.env.example` 为 `.env`，然后填入你拥有的 API Key：

```bash
# Windows PowerShell
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```

然后用编辑器打开 `.env`，填入至少一个 API Key。推荐填写 **DashScope（通义千问）**的 Key，用于字体图片识别和知识翻译：

```
DASHSCOPE_API_KEY=sk-你的key
```

> **没有 API Key 也能用**，但图片识别功能需要 Ollama 本地视觉模型（见下方）。

### Step 3: 启动服务

```bash
python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

然后打开浏览器访问：**http://localhost:8000**

---

## 三、可选：安装 Ollama（本地 AI）

Ollama 提供本地 LLM 能力，用于在没有云端 API 时生成字体知识。

### 3.1 下载安装 Ollama

访问 https://ollama.com/download 下载安装包。

### 3.2 拉取所需模型

```bash
# 用于字体知识生成的轻量 LLM（约 2GB）
ollama pull qwen2.5:3b

# 用于本地图片识别的视觉模型（可选，约 2GB）
ollama pull moondream
```

### 3.3 启动 Ollama

安装后 Ollama 会自动在后台运行（端口 11434）。可以验证：

```bash
ollama list
```

---

## 四、功能说明

| 功能 | 需要什么 | 说明 |
|------|---------|------|
| **字体识别**（拍照/上传） | DashScope API Key **或** Ollama 视觉模型 | 优先用云端 API，准确度更高 |
| **字体知识库**（浏览 56 种字体） | 无需额外配置 | 数据已内置在 seed_data.json |
| **字体科普生成** | DashScope API Key **或** Ollama LLM | 数据库没有的字体会用 AI 实时生成 |
| **字体推荐** | 无需额外配置 | 基于内置规则匹配 |
| **中英文切换** | DashScope API Key（翻译用） | 无 Key 时中文模式仍正常 |

---

## 五、项目结构

```
font-tool/
├── app.py                  # FastAPI 主入口
├── requirements.txt        # Python 依赖
├── .env                    # API Key 配置（不要上传 git）
├── frontend/               # 前端页面
│   ├── index.html
│   ├── css/style.css
│   └── js/
│       ├── app.js
│       ├── i18n.js
│       └── bg-animation.js
├── shared/                 # 共享配置与模型定义
│   ├── config.py
│   ├── models.py
│   └── exceptions.py
├── workstream_a/           # 字体识别模块
│   ├── api.py
│   ├── classifier.py
│   └── cloud_vision.py
└── workstream_b/           # 字体知识与推荐模块
    ├── api.py
    ├── database.py
    ├── knowledge.py
    ├── llm.py
    ├── recommender.py
    └── data/
        ├── seed_data.json  # 内置 56 种字体知识
        └── prompts/
```

---

## 六、常见问题

### Q: 启动报错 `ModuleNotFoundError`
A: 确保在 `font-tool/` 目录下运行了 `pip install -r requirements.txt`

### Q: 打开网页后识别功能显示不可用
A: 需要至少配置一个云端 API Key，或者安装 Ollama 并拉取视觉模型

### Q: 如何更改端口？
A: `python -m uvicorn app:app --host 0.0.0.0 --port 你想要的端口`

### Q: 数据库 fonts.db 在哪？
A: 首次启动时会自动从 `seed_data.json` 生成，位于 `workstream_b/data/fonts.db`

---

## 给 Cursor 的快捷指令

如果你用 Cursor 打开此项目，可以直接在 Cursor 终端里粘贴以下命令一键启动：

```powershell
pip install -r requirements.txt; python -m uvicorn app:app --host 0.0.0.0 --port 8000
```

启动后访问 http://localhost:8000 即可使用。

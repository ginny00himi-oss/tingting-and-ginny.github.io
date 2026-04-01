"""
FontSense 全局配置
"""

import os
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# ── 工作流 A 配置 ──
RECOGNITION_MODEL_PATH = PROJECT_ROOT / "workstream_a" / "models"
RECOGNITION_TOP_K = 5
RECOGNITION_MIN_CONFIDENCE = 0.1

# ── 工作流 B 配置 ──
DATABASE_PATH = PROJECT_ROOT / "workstream_b" / "data" / "fonts.db"
SEED_DATA_PATH = PROJECT_ROOT / "workstream_b" / "data" / "seed_data.json"
PROMPTS_DIR = PROJECT_ROOT / "workstream_b" / "data" / "prompts"

# ── 本地 LLM 配置（Ollama）──
LLM_MODEL_NAME = "qwen2.5:3b"
LLM_BASE_URL = "http://localhost:11434"
LLM_TIMEOUT_SECONDS = 60
LLM_CACHE_ENABLED = True

# ── 云端视觉 API 配置（按优先级排列）──
DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
ZHIPU_API_KEY = os.getenv("ZHIPU_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
SILICONFLOW_API_KEY = os.getenv("SILICONFLOW_API_KEY", "")

# ── 服务配置 ──
API_HOST = "0.0.0.0"
API_PORT = 8000

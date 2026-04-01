"""
工作流 B — 本地 LLM 封装

通过 Ollama 调用本地模型生成自然语言解释。
LLM 是可选的：如果 Ollama 不可用，系统会回退到基于规则的纯模板输出。
"""

import httpx
from pathlib import Path
from shared.config import LLM_BASE_URL, LLM_MODEL_NAME, LLM_TIMEOUT_SECONDS, PROMPTS_DIR


_llm_available: bool | None = None


async def check_available() -> bool:
    """检查 Ollama 服务是否可用"""
    global _llm_available
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{LLM_BASE_URL}/api/tags")
            _llm_available = resp.status_code == 200
            return _llm_available
    except Exception:
        _llm_available = False
        return False


async def generate(prompt: str, system: str = "") -> str:
    """调用本地 Ollama 生成文本"""
    async with httpx.AsyncClient(timeout=LLM_TIMEOUT_SECONDS) as client:
        response = await client.post(
            f"{LLM_BASE_URL}/api/generate",
            json={
                "model": LLM_MODEL_NAME,
                "prompt": prompt,
                "system": system,
                "stream": False,
            },
        )
        response.raise_for_status()
        return response.json()["response"]


def load_prompt_template(name: str) -> str:
    """加载 Prompt 模板"""
    path = PROMPTS_DIR / f"{name}.txt"
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8")


async def generate_font_description(font_data: dict) -> str | None:
    """用 LLM 生成字体描述，失败时返回 None（使用数据库中的静态描述）"""
    if not await check_available():
        return None

    template = load_prompt_template("knowledge")
    if not template:
        return None

    prompt = template.format(
        font_name=font_data.get("font_name", ""),
        designer=font_data.get("designer", "未知"),
        year=font_data.get("year", "未知"),
        classification=font_data.get("classification", ""),
        mood_tags="、".join(font_data.get("mood_tags", [])),
        suitable_for="、".join(font_data.get("suitable_for", [])),
        not_suitable_for="、".join(font_data.get("not_suitable_for", [])),
    )

    try:
        return await generate(prompt)
    except Exception:
        return None


async def generate_recommendation_reason(font_data: dict, brief_desc: str) -> str | None:
    """用 LLM 为推荐生成更丰富的理由，失败时返回 None"""
    if not await check_available():
        return None

    system = "你是一位资深字体设计顾问。请用 1-2 句话解释为什么这个字体适合用户的设计需求。语气专业但亲切。"
    prompt = (
        f"用户的设计需求：{brief_desc}\n"
        f"推荐字体：{font_data.get('font_name', '')}\n"
        f"字体气质：{'、'.join(font_data.get('mood_tags', []))}\n"
        f"适合场景：{'、'.join(font_data.get('suitable_for', []))}\n"
        f"请给出推荐理由："
    )

    try:
        return await generate(prompt, system=system)
    except Exception:
        return None

"""
云端视觉 API 统一接口

支持平台（按优先级）：
  1. 通义千问 qwen-vl-max（阿里云 DashScope）
  2. 智谱 AI glm-4v
  3. OpenAI gpt-4o-mini
  4. 硅基流动 SiliconFlow（OpenAI 兼容格式）
"""

import base64
import httpx
import json
import re
from typing import Optional

from shared.config import (
    DASHSCOPE_API_KEY,
    ZHIPU_API_KEY,
    OPENAI_API_KEY,
    SILICONFLOW_API_KEY,
)
from workstream_a.classifier import FONT_CATALOG, ALL_FONT_NAMES, _fallback_match, _parse_response

_FONT_PROMPT = None


def _build_font_prompt() -> str:
    global _FONT_PROMPT
    if _FONT_PROMPT is not None:
        return _FONT_PROMPT

    cn_fonts = []
    en_fonts = []
    for cat, items in FONT_CATALOG.items():
        for name, fid, desc in items:
            if any("\u4e00" <= c <= "\u9fff" for c in name):
                cn_fonts.append(name)
            else:
                en_fonts.append(name)

    _FONT_PROMPT = f"""You are a professional font identification expert. Carefully observe the text in the image and identify the typeface used.

Tasks:
1. Read all visible text in the image
2. Determine if the text is Chinese, English/Latin, or mixed
3. Analyze visual characteristics (serif/sans-serif, weight, rounded/geometric, decorative, etc.)
4. Select 1-3 most likely matching fonts from the catalog below

English font catalog:
{', '.join(en_fonts)}

Chinese font catalog:
{', '.join(cn_fonts)}

Output strictly in JSON format, nothing else:
{{
  "fonts": [
    {{
      "name": "Font name (must exactly match a name from the catalog above)",
      "confidence": "high/medium/low",
      "classification": "serif/sans-serif/display/handwriting/monospace",
      "reasoning": "One sentence explaining your choice"
    }}
  ],
  "text_detected": "Text content found in the image",
  "overall_style": "One sentence describing the overall typographic style"
}}

Critical rules:
- If the text is English/Latin, prioritize matching from the English font catalog, do NOT suggest Chinese fonts
- If the text is Chinese, prioritize matching from the Chinese font catalog, do NOT suggest English fonts
- For mixed Chinese-English text, list the primary text's font first, then the secondary language font
- The "name" field must be an exact name from the catalog — no suffixes or modifications
- Even if uncertain, suggest the closest match and mark with low confidence
- Sort by match likelihood from high to low"""

    return _FONT_PROMPT


def get_active_provider() -> Optional[dict]:
    """返回当前可用的云端提供商信息，无可用则返回 None"""
    if DASHSCOPE_API_KEY:
        return {"name": "通义千问 qwen-vl-max", "provider": "dashscope"}
    if ZHIPU_API_KEY:
        return {"name": "智谱 GLM-4V", "provider": "zhipu"}
    if OPENAI_API_KEY:
        return {"name": "GPT-4o-mini", "provider": "openai"}
    if SILICONFLOW_API_KEY:
        return {"name": "SiliconFlow", "provider": "siliconflow"}
    return None


async def recognize_with_cloud(image_bytes: bytes) -> Optional[dict]:
    """
    用云端视觉 API 识别字体。
    按优先级依次尝试，返回识别结果 dict 或 None（无可用 API）。
    """
    img_b64 = base64.b64encode(image_bytes).decode("utf-8")
    prompt = _build_font_prompt()

    if DASHSCOPE_API_KEY:
        result = await _call_dashscope(img_b64, prompt)
        if result:
            result["engine"] = "通义千问 qwen-vl-max"
            return result

    if ZHIPU_API_KEY:
        result = await _call_zhipu(img_b64, prompt)
        if result:
            result["engine"] = "智谱 GLM-4V"
            return result

    if OPENAI_API_KEY:
        result = await _call_openai(img_b64, prompt)
        if result:
            result["engine"] = "GPT-4o-mini"
            return result

    if SILICONFLOW_API_KEY:
        result = await _call_siliconflow(img_b64, prompt)
        if result:
            result["engine"] = "SiliconFlow"
            return result

    return None


def _extract_result(raw_text: str) -> dict:
    """从 LLM 回复中提取结构化结果"""
    result = _parse_response(raw_text)
    if result.get("fonts"):
        result["raw_analysis"] = raw_text
        return result

    fallback = _fallback_match(raw_text)
    fallback["raw_analysis"] = raw_text
    return fallback


# ────────────────────────────────────────────────
#  通义千问 DashScope（阿里云）
# ────────────────────────────────────────────────
async def _call_dashscope(img_b64: str, prompt: str) -> Optional[dict]:
    url = "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {DASHSCOPE_API_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "model": "qwen-vl-max",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "temperature": 0.1,
        "max_tokens": 1024,
    }
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"]
            return _extract_result(text)
    except Exception as e:
        print(f"[DashScope error] {e}")
        return None


# ────────────────────────────────────────────────
#  智谱 AI（GLM-4V）
# ────────────────────────────────────────────────
async def _call_zhipu(img_b64: str, prompt: str) -> Optional[dict]:
    url = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
    headers = {
        "Authorization": f"Bearer {ZHIPU_API_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "model": "glm-4v",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "temperature": 0.1,
        "max_tokens": 1024,
    }
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"]
            return _extract_result(text)
    except Exception as e:
        print(f"[Zhipu error] {e}")
        return None


# ────────────────────────────────────────────────
#  OpenAI（GPT-4o-mini）
# ────────────────────────────────────────────────
async def _call_openai(img_b64: str, prompt: str) -> Optional[dict]:
    url = "https://api.openai.com/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {OPENAI_API_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "model": "gpt-4o-mini",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "temperature": 0.1,
        "max_tokens": 1024,
    }
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"]
            return _extract_result(text)
    except Exception as e:
        print(f"[OpenAI error] {e}")
        return None


# ────────────────────────────────────────────────
#  硅基流动 SiliconFlow（OpenAI 兼容格式）
# ────────────────────────────────────────────────
async def _call_siliconflow(img_b64: str, prompt: str) -> Optional[dict]:
    url = "https://api.siliconflow.cn/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {SILICONFLOW_API_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "model": "Qwen/Qwen2.5-VL-72B-Instruct",
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{img_b64}"}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "temperature": 0.1,
        "max_tokens": 1024,
    }
    try:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(url, headers=headers, json=body)
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"]
            return _extract_result(text)
    except Exception as e:
        print(f"[SiliconFlow error] {e}")
        return None

"""
工作流 B — 知识与推荐 API
"""

import json, re
import httpx
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional
from shared.models import (
    FontKnowledge,
    FontCandidate,
    FontClassification,
    DesignBriefRequest,
    FontRecommendationResult,
    ErrorResponse,
)
from shared.exceptions import FontNotFoundError
from shared.config import DASHSCOPE_API_KEY
from workstream_b.knowledge import get_font_knowledge, search_fonts
from workstream_b.recommender import recommend
from workstream_b import llm

router = APIRouter(prefix="/api/v1", tags=["knowledge", "recommend"])


async def _translate_to_english(data: dict, fields: list[str]) -> dict:
    """Translate specified dict fields from Chinese to English via cloud or local LLM."""
    to_translate = {}
    for f in fields:
        val = data.get(f)
        if val:
            to_translate[f] = val
    if not to_translate:
        return data

    sys_msg = (
        "You are a professional translator. Translate the JSON values from Chinese to English. "
        "Keep proper nouns (font names, designer names, brand names, technical terms) unchanged. "
        "For arrays, translate each element. Output valid JSON only, no explanation."
    )
    user_msg = json.dumps(to_translate, ensure_ascii=False)

    if DASHSCOPE_API_KEY:
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
                    headers={"Authorization": f"Bearer {DASHSCOPE_API_KEY}", "Content-Type": "application/json"},
                    json={
                        "model": "qwen-turbo",
                        "messages": [{"role": "system", "content": sys_msg}, {"role": "user", "content": user_msg}],
                    },
                )
                if resp.status_code == 200:
                    raw = resp.json()["choices"][0]["message"]["content"]
                    m = re.search(r'\{[\s\S]*\}', raw)
                    if m:
                        translated = json.loads(m.group())
                        for f in fields:
                            if f in translated:
                                data[f] = translated[f]
                        return data
        except Exception:
            pass

    if await llm.check_available():
        try:
            raw = await llm.generate(user_msg, system=sys_msg)
            m = re.search(r'\{[\s\S]*\}', raw)
            if m:
                translated = json.loads(m.group())
                for f in fields:
                    if f in translated:
                        data[f] = translated[f]
                return data
        except Exception:
            pass

    return data


_TRANSLATABLE_FIELDS = ["description", "spirit", "usage_advice", "mood_tags", "suitable_for", "not_suitable_for", "pairing_suggestions", "license"]


@router.get(
    "/fonts/{font_id}/knowledge",
    responses={404: {"model": ErrorResponse}},
    summary="查询字体背景知识",
)
async def api_get_font_knowledge(font_id: str, language: str = Query("zh")):
    try:
        k = get_font_knowledge(font_id)
        if language == "en":
            d = k.model_dump() if hasattr(k, "model_dump") else k.dict()
            d = await _translate_to_english(d, _TRANSLATABLE_FIELDS)
            return d
        return k
    except FontNotFoundError:
        raise HTTPException(status_code=404, detail=f"Font '{font_id}' not found")


class GenerateRequest(BaseModel):
    font_name: str
    classification: Optional[str] = None
    context: Optional[str] = None
    language: Optional[str] = "zh"


class GenerateResponse(BaseModel):
    font_name: str
    description: str
    spirit: str
    usage_advice: str
    mood_tags: list[str]
    suitable_for: list[str]
    not_suitable_for: list[str]
    from_database: bool
    from_llm: bool


@router.post(
    "/fonts/generate-knowledge",
    response_model=GenerateResponse,
    summary="为任意字体生成知识（数据库 + LLM）",
)
async def api_generate_knowledge(req: GenerateRequest):
    """
    核心科普接口：先查本地数据库，查不到就用 LLM 实时生成。
    这是"识别 → 科普"主流程的关键节点。
    """
    font_id = req.font_name.lower().replace(" ", "-")

    # 先按 font_id 查，再按 font_name 模糊查
    knowledge = None
    try:
        knowledge = get_font_knowledge(font_id)
    except FontNotFoundError:
        from workstream_b.database import search_fonts as db_search
        hits = db_search(req.font_name)
        if hits:
            try:
                knowledge = get_font_knowledge(hits[0]["font_id"])
            except FontNotFoundError:
                pass

    if knowledge:
        resp_data = dict(
            font_name=knowledge.font_name,
            description=knowledge.description,
            spirit=knowledge.spirit,
            usage_advice=knowledge.usage_advice,
            mood_tags=knowledge.mood_tags,
            suitable_for=knowledge.suitable_for,
            not_suitable_for=knowledge.not_suitable_for,
            from_database=True,
            from_llm=False,
        )
        if req.language == "en":
            resp_data = await _translate_to_english(
                resp_data,
                ["description", "spirit", "usage_advice", "mood_tags", "suitable_for", "not_suitable_for"],
            )
        return GenerateResponse(**resp_data)

    if not await llm.check_available():
        if req.language == "en":
            return GenerateResponse(
                font_name=req.font_name,
                description=f"{req.font_name} is a {req.classification or ''} typeface. No detailed info in the local knowledge base and local LLM is offline.",
                spirit="No data available",
                usage_advice="Check Google Fonts or MyFonts for more information.",
                mood_tags=[], suitable_for=[], not_suitable_for=[],
                from_database=False, from_llm=False,
            )
        return GenerateResponse(
            font_name=req.font_name,
            description=f"{req.font_name} 是一款{req.classification or ''}字体。本地知识库暂无此字体的详细信息，且本地 LLM 未启动。",
            spirit="暂无数据",
            usage_advice="建议在 Google Fonts 或 MyFonts 上查询更多信息。",
            mood_tags=[], suitable_for=[], not_suitable_for=[],
            from_database=False, from_llm=False,
        )

    generated = await _generate_with_llm(req.font_name, req.classification, req.context, req.language)
    return GenerateResponse(**generated, from_database=False, from_llm=True)


async def _generate_with_llm(font_name: str, classification: str | None, context: str | None, language: str = "zh") -> dict:
    if language == "en":
        system = (
            "You are a senior font design consultant, expert in Western and Chinese typography. "
            "Answer in English, professional but approachable. "
            "You must strictly output JSON format, nothing else."
        )
        prompt = f"""Generate a designer knowledge card for the typeface "{font_name}".
{f'Classification: {classification}' if classification else ''}
{f'Usage context: {context}' if context else ''}

Output strictly in this JSON format:
{{
  "font_name": "{font_name}",
  "description": "2-3 sentences about the font's history and design features",
  "spirit": "1-2 sentences about the font's spirit and character",
  "usage_advice": "2-3 sentences of usage advice, including suitable and unsuitable scenarios",
  "mood_tags": ["tag1", "tag2", "tag3", "tag4"],
  "suitable_for": ["scenario1", "scenario2", "scenario3"],
  "not_suitable_for": ["scenario1", "scenario2"]
}}"""
    else:
        system = (
            "你是一位资深字体设计顾问，精通西文和中文排版。"
            "请用中文回答，语气专业但亲切，像资深设计前辈在给后辈讲解。"
            "你必须严格按照 JSON 格式输出，不要输出任何其他内容。"
        )
        prompt = f"""请为字体「{font_name}」生成一份设计师科普卡片。
{f'字体分类: {classification}' if classification else ''}
{f'使用场景参考: {context}' if context else ''}

严格输出以下 JSON 格式:
{{
  "font_name": "{font_name}",
  "description": "2-3句话介绍这款字体的历史和设计特点",
  "spirit": "1-2句话描述这款字体代表的精神和气质",
  "usage_advice": "2-3句话的使用建议，包括适合和不适合的场景",
  "mood_tags": ["标签1", "标签2", "标签3", "标签4"],
  "suitable_for": ["场景1", "场景2", "场景3"],
  "not_suitable_for": ["场景1", "场景2"]
}}"""

    try:
        raw = await llm.generate(prompt, system=system)
        json_match = re.search(r'\{[\s\S]*\}', raw)
        if json_match:
            data = json.loads(json_match.group())
            data["font_name"] = font_name
            return data
    except Exception:
        pass

    fallback_desc = f"{font_name} is a typeface. LLM generation failed." if language == "en" else f"{font_name} 是一款字体。LLM 生成解析失败，请稍后重试。"
    return {
        "font_name": font_name,
        "description": fallback_desc,
        "spirit": "", "usage_advice": "",
        "mood_tags": [], "suitable_for": [], "not_suitable_for": [],
    }


@router.post(
    "/recommend",
    response_model=FontRecommendationResult,
    summary="根据设计描述推荐字体",
)
async def api_recommend_fonts(brief: DesignBriefRequest):
    return recommend(brief)


@router.get(
    "/fonts/search",
    response_model=list[FontCandidate],
    summary="模糊搜索字体",
)
async def api_search_fonts(q: str = Query(..., min_length=1, description="搜索关键词")):
    results = search_fonts(q)
    return [
        FontCandidate(
            font_id=r["font_id"],
            font_name=r["font_name"],
            confidence=1.0,
            classification=FontClassification(r["classification"]),
        )
        for r in results
    ]


@router.get("/fonts", summary="获取所有字体列表")
async def api_list_fonts():
    from workstream_b import database
    conn = database.get_connection()
    rows = conn.execute("SELECT font_id, font_name, classification, designer, year FROM fonts ORDER BY font_name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.get("/llm/status", summary="检查 LLM 状态")
async def llm_status():
    available = await llm.check_available()
    return {"available": available}

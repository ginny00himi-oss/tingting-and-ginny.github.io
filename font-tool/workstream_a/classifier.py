"""
工作流 A — 字体识别

两阶段策略：
  1. 视觉模型（moondream 等）读取图片中的文字内容和外观描述
  2. 文本 LLM（qwen2.5 等）根据视觉描述推断最可能的字体名称
"""

import base64
import httpx
import json
import re
from shared.config import LLM_BASE_URL, LLM_MODEL_NAME

VISION_MODEL_BASES = ["moondream", "llava", "llama3.2-vision", "minicpm-v", "qwen2.5vl", "bakllava"]

_available_model: str | None = None


async def find_vision_model() -> str | None:
    """检测本地可用的视觉模型，返回完整模型名（含 tag）"""
    global _available_model
    if _available_model:
        try:
            async with httpx.AsyncClient(timeout=3) as client:
                resp = await client.post(
                    f"{LLM_BASE_URL}/api/show",
                    json={"name": _available_model},
                )
                if resp.status_code == 200:
                    return _available_model
        except Exception:
            pass
        _available_model = None

    try:
        async with httpx.AsyncClient(timeout=5) as client:
            resp = await client.get(f"{LLM_BASE_URL}/api/tags")
            if resp.status_code != 200:
                return None
            for m in resp.json().get("models", []):
                full_name = m["name"]
                base_name = full_name.split(":")[0]
                if base_name in VISION_MODEL_BASES:
                    _available_model = full_name
                    return full_name
    except Exception:
        pass
    return None


async def _vision_describe(img_b64: str, model: str) -> str:
    """阶段 1：让视觉模型描述图片中文字的外观特征"""
    prompt = (
        "Describe this image in detail. "
        "What text do you see? "
        "Describe the style of the text: is it bold or thin? "
        "Does it have serifs or is it sans-serif? "
        "Is it rounded, geometric, handwritten, or decorative? "
        "What color and size is the text?"
    )
    async with httpx.AsyncClient(timeout=90) as client:
        resp = await client.post(
            f"{LLM_BASE_URL}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "images": [img_b64],
                "stream": False,
            },
        )
        resp.raise_for_status()
        return resp.json().get("response", "")


FONT_CATALOG = {
    "sans-serif": [
        ("思源黑体", "noto-sans-sc", "中文无衬线，现代清晰"),
        ("阿里巴巴普惠体", "alibaba-puhuiti", "中文商业无衬线"),
        ("方正黑体", "founder-heiti", "中文传统黑体"),
        ("Akzidenz-Grotesk", "akzidenz-grotesk", "瑞士国际主义先驱无衬线，Helvetica 前身"),
        ("Helvetica", "helvetica", "经典西文无衬线"),
        ("Arial", "arial", "系统默认无衬线"),
        ("Roboto", "roboto", "Google Material 无衬线"),
        ("Inter", "inter", "UI 密度优化无衬线"),
        ("Open Sans", "open-sans", "开放友好无衬线"),
        ("Lato", "lato", "温暖半圆无衬线"),
        ("Montserrat", "montserrat", "几何标题无衬线"),
        ("Poppins", "poppins", "几何国际化无衬线"),
        ("Nunito", "nunito", "圆润友好无衬线"),
        ("Futura", "futura", "包豪斯几何无衬线"),
        ("Avenir", "avenir", "人文几何无衬线"),
        ("Gotham", "gotham", "美式城市无衬线"),
        ("DIN", "din", "德国工业标准无衬线"),
        ("Frutiger", "frutiger", "机场导视无衬线"),
        ("Gill Sans", "gill-sans", "英国人文无衬线"),
        ("Verdana", "verdana", "屏显宽体无衬线"),
        ("Raleway", "raleway", "纤细时尚无衬线"),
        ("PT Sans", "pt-sans", "多语言无衬线"),
        ("Ubuntu", "ubuntu", "Linux 品牌无衬线"),
        ("Oswald", "oswald", "窄体标题无衬线"),
        ("Source Sans 3", "source-sans-3", "Adobe 开源无衬线"),
        ("汉仪旗黑", "hanyi-qhei", "中文现代品牌黑体"),
        ("文泉驿微米黑", "wqy-microhei", "中文开源屏显黑体"),
    ],
    "serif": [
        ("思源宋体", "noto-serif-sc", "中文开源宋体"),
        ("方正书宋", "founder-shusong", "中文传统书宋"),
        ("Times New Roman", "times-new-roman", "经典报纸衬线"),
        ("Georgia", "georgia", "屏显优化衬线"),
        ("Garamond", "garamond", "人文旧衬线经典"),
        ("Bodoni", "bodoni", "高对比时尚衬线"),
        ("Baskerville", "baskerville", "过渡衬线代表"),
        ("Caslon", "caslon", "英国印刷衬线"),
        ("Palatino", "palatino", "书法性温暖衬线"),
        ("Playfair Display", "playfair-display", "高对比展示衬线"),
        ("Merriweather", "merriweather", "屏显阅读衬线"),
        ("Lora", "lora", "当代书法衬线"),
        ("Domine", "domine", "博客稳重衬线"),
        ("Century Schoolbook", "century", "教科书衬线"),
        ("汉仪文宋", "hanyi-wensong", "中文文宋"),
    ],
    "display": [
        ("站酷高端黑", "zcool-gaoduanhei", "中文展示粗黑"),
        ("站酷快乐体", "zcool-kuaileti", "中文圆润活泼展示"),
        ("站酷文艺体", "zcool-wenyi", "中文文艺手写展示"),
        ("庞门正道标题体", "pangmen-title", "中文粗标题"),
        ("优设标题黑", "youshe-title", "中文教程标题"),
        ("Impact", "impact", "极窄极粗展示"),
        ("Bebas Neue", "bebas-neue", "全大写窄展示"),
    ],
    "handwriting": [
        ("霞鹜文楷", "lxgwwenkai", "中文开源楷体"),
        ("方正楷体", "founder-kaiti", "中文规范楷体"),
        ("Dancing Script", "dancing-script", "西文手写连笔"),
        ("Comic Sans MS", "comic-sans-ms", "非正式手写"),
    ],
    "monospace": [
        ("更纱黑体", "sarasa-gothic", "中日英等宽"),
        ("Source Code Pro", "source-code-pro", "Adobe 等宽代码"),
        ("Courier New", "courier-new", "打字机等宽"),
        ("思源等宽（中文线）", "noto-sans-mono-sc", "Noto 等宽"),
    ],
}

ALL_FONT_NAMES = []
for cat_fonts in FONT_CATALOG.values():
    for name, fid, _ in cat_fonts:
        ALL_FONT_NAMES.append(name)


def _fallback_match(visual_description: str) -> dict:
    """当 LLM 不可用时，用关键词规则从字体库中匹配"""
    desc = visual_description.lower()

    has_chinese = any("\u4e00" <= c <= "\u9fff" for c in desc) or any(
        w in desc for w in ["chinese", "cjk", "kanji", "汉字", "中文"]
    )

    if any(w in desc for w in ["monospace", "mono", "code", "terminal", "等宽", "courier"]):
        cat = "monospace"
    elif any(w in desc for w in ["handwrit", "script", "cursive", "calligraph", "手写", "楷", "brush"]):
        cat = "handwriting"
    elif any(w in desc for w in ["bold", "heavy", "thick", "display", "decorat", "粗", "标题", "poster"]):
        cat = "display"
    elif any(w in desc for w in ["serif", "衬线", "宋"]) and not any(w in desc for w in ["sans-serif", "sans serif", "无衬线"]):
        cat = "serif"
    else:
        cat = "sans-serif"

    candidates = FONT_CATALOG[cat]
    if has_chinese:
        cn = [f for f in candidates if any("\u4e00" <= c <= "\u9fff" for c in f[0])]
        if cn:
            candidates = cn + [f for f in candidates if f not in cn]
    else:
        en = [f for f in candidates if not any("\u4e00" <= c <= "\u9fff" for c in f[0])]
        if en:
            candidates = en + [f for f in candidates if f not in en]

    top = candidates[:3]
    fonts = []
    for i, (name, fid, reason) in enumerate(top):
        conf = ["medium", "low", "low"][i]
        fonts.append({
            "name": name,
            "confidence": conf,
            "classification": cat,
            "reasoning": f"根据外观特征匹配：{reason}",
        })

    return {
        "fonts": fonts,
        "text_detected": "",
        "overall_style": f"检测到{cat}类字体特征",
    }


async def _llm_identify_font(visual_description: str) -> dict:
    """阶段 2：让文本 LLM 根据视觉描述，从字体库中选择最匹配的字体"""

    cn_fonts = []
    en_fonts = []
    for cat, items in FONT_CATALOG.items():
        for name, fid, desc in items:
            if any("\u4e00" <= c <= "\u9fff" for c in name):
                cn_fonts.append(name)
            else:
                en_fonts.append(name)

    prompt = f"""你是字体识别专家。根据以下对一张图片中文字的视觉描述，从字体库中选出最可能匹配的 1-3 个字体。

## 视觉描述
{visual_description}

## 英文字体库
{', '.join(en_fonts)}

## 中文字体库
{', '.join(cn_fonts)}

## 输出要求
严格按 JSON 格式输出，不要输出任何其他内容：
{{
  "fonts": [
    {{
      "name": "字体名（必须完全匹配上面列表中的名字）",
      "confidence": "high/medium/low",
      "classification": "serif/sans-serif/display/handwriting/monospace",
      "reasoning": "选择理由（一句话中文）"
    }}
  ],
  "text_detected": "图片中的文字内容",
  "overall_style": "整体排版风格（一句话中文）"
}}

最重要的规则：
- 如果描述中提到的是英文/拉丁字母文字，必须优先从"英文字体库"中匹配，不要给出中文字体
- 如果描述中提到的是中文文字，必须优先从"中文字体库"中匹配，不要给出英文字体
- name 必须是字体库中的原始名字，不要加任何后缀
- 即使不确定也给出最接近的候选，用 low confidence 标注
- 按匹配度从高到低排序"""

    try:
        async with httpx.AsyncClient(timeout=60) as client:
            resp = await client.post(
                f"{LLM_BASE_URL}/api/generate",
                json={
                    "model": LLM_MODEL_NAME,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1},
                },
            )
            resp.raise_for_status()
            raw = resp.json().get("response", "")
            result = _parse_response(raw)
            if not result.get("fonts"):
                result = _fallback_match(visual_description)
                result["raw_analysis"] = raw
            return result
    except Exception:
        return _fallback_match(visual_description)


async def recognize_font_from_image(image_bytes: bytes) -> dict:
    """
    字体识别主入口。策略：
      1. 如果配置了云端 API Key → 调用云端视觉模型（快、准）
      2. 否则 → 本地两阶段（moondream + qwen2.5，慢、准确度一般）
      3. 都失败 → 关键词兜底匹配

    返回:
    {
        "fonts": [...],
        "raw_analysis": "...",
        "model_used": "...",
        "engine": "...",
        "text_detected": "...",
        "overall_style": "..."
    }
    """
    from workstream_a.cloud_vision import recognize_with_cloud, get_active_provider

    provider = get_active_provider()
    if provider:
        try:
            result = await recognize_with_cloud(image_bytes)
            if result and result.get("fonts"):
                result["model_used"] = provider["name"]
                return result
        except Exception as e:
            print(f"[Cloud API failed, falling back to local] {e}")

    model = await find_vision_model()
    if not model:
        return {"error": "no_vision_model", "fonts": [], "raw_analysis": "",
                "engine": "无可用模型"}

    img_b64 = base64.b64encode(image_bytes).decode("utf-8")

    try:
        visual_desc = await _vision_describe(img_b64, model)
        if not visual_desc or len(visual_desc.strip()) < 10:
            fallback = _fallback_match("sans-serif generic text")
            fallback["model_used"] = model
            fallback["engine"] = f"本地 {model}（描述过短，规则匹配）"
            fallback["raw_analysis"] = f"视觉描述过短: {visual_desc or ''}"
            return fallback

        result = await _llm_identify_font(visual_desc)
        if not result.get("fonts"):
            result = _fallback_match(visual_desc)

        result["model_used"] = model
        result["engine"] = f"本地 {model} + {LLM_MODEL_NAME}"
        result["raw_analysis"] = f"[Vision: {model}]\n{visual_desc}\n\n[LLM: {LLM_MODEL_NAME}]\n{json.dumps(result.get('fonts', []), ensure_ascii=False, indent=2)}"
        return result

    except httpx.TimeoutException:
        fallback = _fallback_match("sans-serif generic")
        fallback["model_used"] = model
        fallback["engine"] = f"本地 {model}（超时，规则匹配）"
        fallback["raw_analysis"] = "识别超时"
        return fallback
    except Exception as e:
        fallback = _fallback_match("sans-serif generic")
        fallback["model_used"] = model
        fallback["engine"] = f"本地 {model}（异常，规则匹配）"
        fallback["raw_analysis"] = f"异常: {e}"
        return fallback


def _parse_response(raw: str) -> dict:
    """从 LLM 回复中解析 JSON"""
    json_match = re.search(r'\{[\s\S]*\}', raw)
    if json_match:
        try:
            data = json.loads(json_match.group())
            if "fonts" in data and data["fonts"]:
                return data
        except json.JSONDecodeError:
            pass

    fonts = []
    raw_lower = raw.lower()
    for font_name in ALL_FONT_NAMES:
        if font_name.lower() in raw_lower:
            cat = "sans-serif"
            for c, items in FONT_CATALOG.items():
                if any(n == font_name for n, _, _ in items):
                    cat = c
                    break
            fonts.append({
                "name": font_name,
                "confidence": "medium",
                "classification": cat,
                "reasoning": "从分析文本中提取",
            })

    return {
        "fonts": fonts[:5],
        "raw_analysis": raw,
    }

"""
工作流 A — 字体识别 API
"""

import re
from fastapi import APIRouter, UploadFile, File, HTTPException
from shared.models import (
    FontRecognitionResult,
    FontCandidate,
    FontClassification,
    ImageInfo,
    ErrorResponse,
)
from workstream_a.classifier import recognize_font_from_image, find_vision_model, FONT_CATALOG
from PIL import Image
import io
import time

router = APIRouter(prefix="/api/v1", tags=["recognition"])

CLASSIFICATION_MAP = {
    "serif": FontClassification.SERIF,
    "sans-serif": FontClassification.SANS_SERIF,
    "sans_serif": FontClassification.SANS_SERIF,
    "display": FontClassification.DISPLAY,
    "handwriting": FontClassification.HANDWRITING,
    "monospace": FontClassification.MONOSPACE,
}

_NAME_TO_ID = {}
for _cat, _items in FONT_CATALOG.items():
    for _name, _fid, _ in _items:
        _NAME_TO_ID[_name.lower()] = _fid
        _NAME_TO_ID[_fid] = _fid


def _resolve_font(raw_name: str) -> tuple[str, str]:
    """从 LLM 返回的字体名解析出干净的显示名和数据库 font_id"""
    clean = re.sub(r'\s*\([^)]*\)', '', raw_name)
    clean = re.sub(r'\s*\[[^\]]*\]', '', clean).strip()
    if not clean:
        clean = raw_name.strip()

    lookup = clean.lower()
    if lookup in _NAME_TO_ID:
        return clean, _NAME_TO_ID[lookup]

    lookup2 = raw_name.lower().replace(" ", "-")
    if lookup2 in _NAME_TO_ID:
        return clean, _NAME_TO_ID[lookup2]

    paren = re.search(r'\(([^)]+)\)', raw_name)
    if paren:
        pid = paren.group(1).strip().lower()
        if pid in _NAME_TO_ID:
            return clean, _NAME_TO_ID[pid]

    bracket = re.search(r'\[([^\]]+)\]', raw_name)
    if bracket:
        bid = bracket.group(1).strip().lower()
        if bid in _NAME_TO_ID:
            return clean, _NAME_TO_ID[bid]

    return clean, clean.lower().replace(" ", "-")


@router.post(
    "/recognize",
    response_model=FontRecognitionResult,
    responses={400: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
    summary="识别图片中的字体",
)
async def recognize_font(image: UploadFile = File(...)):
    start = time.perf_counter()

    content_type = image.content_type or ""
    if not content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="请上传图片文件")

    image_bytes = await image.read()
    if len(image_bytes) < 100:
        raise HTTPException(status_code=400, detail="图片文件太小或无效")

    try:
        img = Image.open(io.BytesIO(image_bytes))
        width, height = img.size
        img_format = img.format or "UNKNOWN"
    except Exception:
        raise HTTPException(status_code=400, detail="无法读取图片")

    result = await recognize_font_from_image(image_bytes)

    if result.get("error") == "no_vision_model":
        raise HTTPException(
            status_code=503,
            detail="未检测到视觉模型。请安装 Ollama 并下载视觉模型：ollama pull moondream",
        )

    candidates = []
    conf_map = {"high": 0.92, "medium": 0.70, "low": 0.45}

    for i, font in enumerate(result.get("fonts", [])):
        raw_name = font.get("name", "Unknown")
        display_name, font_id = _resolve_font(raw_name)
        conf_str = font.get("confidence", "medium")
        conf = conf_map.get(conf_str, 0.5)
        cls_str = font.get("classification", "sans-serif")
        classification = CLASSIFICATION_MAP.get(cls_str, FontClassification.SANS_SERIF)

        candidates.append(FontCandidate(
            font_id=font_id,
            font_name=display_name,
            confidence=round(conf - i * 0.05, 2),
            classification=classification,
        ))

    elapsed = int((time.perf_counter() - start) * 1000)

    return FontRecognitionResult(
        candidates=candidates,
        image_info=ImageInfo(
            width=width,
            height=height,
            text_regions_detected=len(candidates),
            format=img_format,
        ),
        processing_time_ms=elapsed,
        raw_analysis=result.get("raw_analysis", ""),
        text_detected=result.get("text_detected", ""),
        overall_style=result.get("overall_style", ""),
        engine=result.get("engine", ""),
    )


@router.get("/recognize/status", summary="检查识别服务状态")
async def recognition_status():
    from workstream_a.cloud_vision import get_active_provider

    cloud = get_active_provider()
    if cloud:
        return {
            "available": True,
            "model": cloud["name"],
            "engine": "cloud",
            "message": f"云端 {cloud['name']} 就绪",
        }

    model = await find_vision_model()
    return {
        "available": model is not None,
        "model": model,
        "engine": "local",
        "message": f"本地 {model} 就绪" if model else "未配置 API Key，且未检测到本地视觉模型",
    }

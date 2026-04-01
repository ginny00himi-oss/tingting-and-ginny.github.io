"""
工作流 B — 知识查询与组装
"""

from typing import Optional

from shared.models import FontKnowledge, FontClassification, FontStroke
from shared.exceptions import FontNotFoundError
from workstream_b import database


def get_font_knowledge(font_id: str) -> FontKnowledge:
    """查询一个字体的完整知识，组装成 FontKnowledge 结构"""
    font = database.get_font(font_id)
    if not font:
        raise FontNotFoundError(font_id)

    stroke = None
    if font.get("stroke"):
        try:
            stroke = FontStroke(font["stroke"])
        except ValueError:
            stroke = None

    lang_support = []
    if font.get("language_support"):
        lang_support = [s.strip() for s in font["language_support"].split(",")]

    return FontKnowledge(
        font_id=font["font_id"],
        font_name=font["font_name"],
        designer=font.get("designer"),
        foundry=font.get("foundry"),
        year=font.get("year"),
        license=font.get("license"),
        classification=FontClassification(font["classification"]),
        stroke=stroke,
        mood_tags=font.get("mood_tags", []),
        suitable_for=font.get("suitable_for", []),
        not_suitable_for=font.get("not_suitable_for", []),
        similar_fonts=font.get("similar_fonts", []),
        pairing_suggestions=font.get("pairing_suggestions", []),
        description=font.get("description", ""),
        spirit=font.get("spirit", ""),
        usage_advice=font.get("usage_advice", ""),
        language_support=lang_support,
        source_url=font.get("source_url"),
    )


def search_fonts(query: str) -> list[dict]:
    return database.search_fonts(query)

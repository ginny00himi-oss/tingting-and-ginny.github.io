"""
FontSense 共享数据模型

两条工作流的桥梁。修改此文件必须双方同步确认。
"""

from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


# ── 字体分类枚举 ──

class FontClassification(str, Enum):
    SERIF = "serif"
    SANS_SERIF = "sans-serif"
    DISPLAY = "display"
    HANDWRITING = "handwriting"
    MONOSPACE = "monospace"


class FontStroke(str, Enum):
    SERIF = "serif"
    SANS_SERIF = "sans_serif"
    SLAB_SERIF = "slab_serif"


class UsageType(str, Enum):
    HEADLINE = "标题"
    BODY = "正文"
    LOGO = "Logo"
    POSTER = "海报"
    UI = "UI界面"
    GENERAL = "通用"


class MediumType(str, Enum):
    SCREEN = "屏幕"
    PRINT = "印刷"
    BOTH = "屏幕+印刷"


class LanguageType(str, Enum):
    CHINESE = "中文"
    ENGLISH = "英文"
    MIXED = "中英混排"


# ── 工作流 A 输出 ──

class FontCandidate(BaseModel):
    """A 产出 / B 消费：识别出的单个候选字体"""
    font_id: str = Field(description="字体唯一标识，如 roboto")
    font_name: str = Field(description="显示名，如 Roboto")
    confidence: float = Field(ge=0.0, le=1.0, description="置信度")
    classification: FontClassification
    sample_text: Optional[str] = Field(
        default=None, description="用该字体渲染的示例文本（前端展示用）"
    )


class ImageInfo(BaseModel):
    width: int
    height: int
    text_regions_detected: int = Field(description="检测到的文字区域数")
    format: str = Field(description="图片格式，如 JPEG, PNG")


class FontRecognitionResult(BaseModel):
    """A 的最终输出：识别结果"""
    candidates: list[FontCandidate] = Field(description="Top-K 候选，按 confidence 降序")
    image_info: ImageInfo
    processing_time_ms: int
    raw_analysis: str = Field(default="", description="视觉模型的原始分析")
    text_detected: str = Field(default="", description="图片中检测到的文字内容")
    overall_style: str = Field(default="", description="整体排版风格描述")
    engine: str = Field(default="", description="使用的识别引擎")


# ── 工作流 B 输出：知识 ──

class FontKnowledge(BaseModel):
    """B 的产出：某个字体的完整知识"""
    font_id: str
    font_name: str
    designer: Optional[str] = None
    foundry: Optional[str] = None
    year: Optional[str] = None
    license: Optional[str] = None
    classification: FontClassification
    stroke: Optional[FontStroke] = None
    mood_tags: list[str] = Field(default_factory=list, description='如 ["现代", "理性", "冷静"]')
    suitable_for: list[str] = Field(default_factory=list, description='如 ["科技品牌", "UI界面"]')
    not_suitable_for: list[str] = Field(default_factory=list, description='如 ["儿童产品"]')
    similar_fonts: list[str] = Field(default_factory=list)
    pairing_suggestions: list[str] = Field(default_factory=list)
    description: str = Field(description="自然语言描述")
    spirit: str = Field(description="字体精神/气质描述")
    usage_advice: str = Field(description="使用建议")
    language_support: list[str] = Field(default_factory=list, description='如 ["latin", "cyrillic"]')
    source_url: Optional[str] = None


# ── 工作流 B 输出：推荐 ──

class DesignBriefRequest(BaseModel):
    """用户输入的设计描述"""
    description: str = Field(description="设计需求描述")
    usage: Optional[UsageType] = None
    medium: Optional[MediumType] = None
    language: Optional[LanguageType] = None
    budget: Optional[str] = Field(default=None, description='"免费" 或 "商用可付费"')


class FontRecommendation(BaseModel):
    """单条推荐"""
    font_id: str
    font_name: str
    match_score: float = Field(ge=0.0, le=1.0, description="匹配度")
    reason: str = Field(description="推荐理由")
    tags_matched: list[str] = Field(default_factory=list, description="命中了哪些标签")


class FontRecommendationResult(BaseModel):
    """B 的产出：推荐结果"""
    recommendations: list[FontRecommendation]
    brief_analysis: str = Field(description="对用户 brief 的解读")
    processing_time_ms: int


# ── 通用 ──

class ErrorResponse(BaseModel):
    """统一错误格式"""
    error: str
    detail: Optional[str] = None
    code: str = Field(description='如 "FONT_NOT_FOUND", "IMAGE_INVALID"')

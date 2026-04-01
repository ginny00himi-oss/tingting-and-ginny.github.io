"""
FontSense 共享异常定义
"""


class FontSenseError(Exception):
    """基础异常"""
    def __init__(self, message: str, code: str):
        self.message = message
        self.code = code
        super().__init__(message)


class FontNotFoundError(FontSenseError):
    def __init__(self, font_id: str):
        super().__init__(
            message=f"字体 '{font_id}' 未找到",
            code="FONT_NOT_FOUND",
        )


class ImageInvalidError(FontSenseError):
    def __init__(self, detail: str = ""):
        super().__init__(
            message=f"图片无效: {detail}" if detail else "图片无效",
            code="IMAGE_INVALID",
        )


class NoTextDetectedError(FontSenseError):
    def __init__(self):
        super().__init__(
            message="图片中未检测到文字区域",
            code="NO_TEXT_DETECTED",
        )


class LLMUnavailableError(FontSenseError):
    def __init__(self):
        super().__init__(
            message="本地 LLM 服务不可用，请确认 Ollama 已启动",
            code="LLM_UNAVAILABLE",
        )

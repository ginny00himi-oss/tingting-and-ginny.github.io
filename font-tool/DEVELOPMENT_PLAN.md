# FontSense — 字体识别与推荐工具 开发计划

## 项目概览

FontSense 是一个本地运行的设计师字体助手，包含三大核心功能：
1. **字体识别**：上传图片 → 识别字体
2. **字体知识**：给出字体的背景信息、设计气质、使用建议
3. **字体推荐**：描述设计需求 → 推荐合适字体

---

## 总体架构

```
┌─────────────────────────────────────────────────────────┐
│                      前端 (Web UI)                       │
│  ┌──────────┐  ┌──────────────┐  ┌───────────────────┐  │
│  │ 图片上传  │  │  字体知识卡片 │  │  设计 Brief 输入  │  │
│  │ 识别结果  │  │  背景/气质/   │  │  推荐结果展示     │  │
│  │ Top-K 展示│  │  使用建议     │  │  搭配建议展示     │  │
│  └─────┬────┘  └──────┬───────┘  └────────┬──────────┘  │
│        │              │                    │             │
└────────┼──────────────┼────────────────────┼─────────────┘
         │              │                    │
    ─────┼──────────────┼────────────────────┼─────────────
         ▼              ▼                    ▼
┌─────────────────────────────────────────────────────────┐
│                   后端 API (FastAPI)                      │
│                                                          │
│  ┌────────────────┐    ┌─────────────────────────────┐  │
│  │  工作流 A       │    │  工作流 B                    │  │
│  │  视觉识别引擎   │    │  知识与推荐引擎              │  │
│  │                │    │                             │  │
│  │ • 图像预处理    │    │ • 字体知识库                 │  │
│  │ • 文字区域检测  │    │ • 知识查询服务               │  │
│  │ • 字体分类模型  │    │ • 设计 Brief 解析            │  │
│  │ • Top-K 输出   │    │ • 推荐排序引擎               │  │
│  │                │    │ • 本地 LLM 解释生成           │  │
│  └───────┬────────┘    └──────────┬──────────────────┘  │
│          │                        │                      │
│          │    ┌──────────────┐    │                      │
│          └───►│   共享接口    │◄───┘                      │
│               │ FontResult   │                           │
│               │ FontQuery    │                           │
│               └──────────────┘                           │
└─────────────────────────────────────────────────────────┘
```

---

## 两条并行工作流

---

## 工作流 A：视觉识别引擎

**负责人**：团队成员 A
**职责**：从图片到字体识别结果

### A-1: 项目基础搭建 [第 1 周]

- 初始化项目结构（见下方目录结构）
- 搭建 FastAPI 框架
- 定义共享接口（与 B 同步完成）
- 搭建基本的前端页面（图片上传区域）

### A-2: 图像预处理管线 [第 2 周]

- 图片读取与格式统一（JPEG/PNG/WebP → 标准化）
- 文字区域检测与裁剪
- 去噪、二值化、对比度增强
- 透视矫正（可选，优先级低）
- 输出：标准化的文字区域图像块

### A-3: 字体识别模型集成 [第 2-3 周]

- 集成 ONNX 字体分类模型（优先 storia/font-classify-onnx）
- 模型加载、预热、推理封装
- 输出 Top-K 候选字体 + 置信度
- 编写单元测试：用已知字体图片验证准确率

### A-4: 识别 API 开发 [第 3 周]

- POST /api/v1/recognize
  - 输入：图片文件
  - 输出：FontRecognitionResult（见接口定义）
- 错误处理：图片太小、无文字区域、格式不支持
- 性能基准测试

### A-5: 前端识别交互 [第 4 周]

- 图片上传 UI
- 识别结果展示（Top-5 候选列表）
- 置信度可视化
- 点击候选字体 → 触发知识查询（调用 B 的接口）

### A-6: 联调与优化 [第 5 周]

- 与工作流 B 联调
- 端到端测试
- 性能优化

---

## 工作流 B：知识与推荐引擎

**负责人**：团队成员 B
**职责**：字体知识库 + 背景解释 + 设计推荐

### B-1: 字体知识库设计与建设 [第 1-2 周]

- 设计数据库 Schema（见下方定义）
- 从 Google Fonts API 批量抓取元数据
- 补充人工标注字段（气质标签、适用场景、精神描述）
- 导入初始数据（优先 500 个常用字体）
- 编写数据校验脚本

### B-2: 知识查询服务 [第 2-3 周]

- GET /api/v1/fonts/{font_id}/knowledge
  - 输入：font_id 或 font_name
  - 输出：FontKnowledge（见接口定义）
- 模糊匹配：输入不精确时也能找到最接近的字体
- 编写单元测试

### B-3: 本地 LLM 集成（解释生成）[第 3 周]

- 集成本地小模型（Qwen2.5-7B-Instruct 或更小的 3B）
- 用 llama.cpp / Ollama 做本地推理
- Prompt 模板设计：把结构化知识 → 设计师可读的自然语言
- 缓存机制：相同字体的解释缓存到本地，避免重复生成

### B-4: 设计 Brief 解析与推荐引擎 [第 3-4 周]

- POST /api/v1/recommend
  - 输入：DesignBriefRequest（见接口定义）
  - 输出：FontRecommendationResult
- Brief 解析：提取场景、气质、用途等标签
- 推荐排序：标签匹配 + 权重评分
- 输出推荐理由

### B-5: 前端知识与推荐交互 [第 4 周]

- 字体知识卡片 UI
- 设计 Brief 输入表单
- 推荐结果展示 UI
- 字体对比视图

### B-6: 联调与优化 [第 5 周]

- 与工作流 A 联调
- 端到端测试
- 推荐质量调优

---

## 共享接口定义（连接点）

这是两条工作流的桥梁。**第 1 周必须双方一起确认。**

### 核心数据模型

```python
# ============================================================
# shared/models.py — 双方共用的数据结构
# ============================================================
from pydantic import BaseModel
from typing import Optional

# ---------- 字体标识 ----------
class FontCandidate(BaseModel):
    """A 产出 / B 消费：识别出的单个候选字体"""
    font_id: str                    # 字体唯一标识，如 "roboto"
    font_name: str                  # 显示名，如 "Roboto"
    confidence: float               # 0.0 ~ 1.0
    classification: str             # serif / sans-serif / display / handwriting / monospace
    sample_text: Optional[str]      # 用该字体渲染的示例（前端展示用）


class FontRecognitionResult(BaseModel):
    """A 的最终输出：识别结果"""
    candidates: list[FontCandidate] # Top-K 候选，按 confidence 降序
    image_info: dict                # 图片元信息（尺寸、检测到的文字区域数）
    processing_time_ms: int         # 处理耗时


# ---------- 字体知识 ----------
class FontKnowledge(BaseModel):
    """B 的产出：某个字体的完整知识"""
    font_id: str
    font_name: str
    designer: Optional[str]
    foundry: Optional[str]
    year: Optional[int]
    license: Optional[str]
    classification: str
    stroke: Optional[str]           # sans_serif / serif / slab_serif
    mood_tags: list[str]            # ["现代", "理性", "冷静", "专业"]
    suitable_for: list[str]         # ["科技品牌", "UI界面", "正文阅读"]
    not_suitable_for: list[str]     # ["儿童产品", "手写风格需求"]
    similar_fonts: list[str]        # ["Helvetica", "Arial"]
    pairing_suggestions: list[str]  # ["搭配 Merriweather 做正文"]
    description: str                # 自然语言描述（可由 LLM 生成）
    spirit: str                     # 字体精神/气质描述
    usage_advice: str               # 使用建议


# ---------- 设计推荐 ----------
class DesignBriefRequest(BaseModel):
    """用户输入的设计描述"""
    description: str                # "我在做一个高端护肤品牌的官网"
    usage: Optional[str]            # "标题" / "正文" / "Logo" / "海报"
    medium: Optional[str]           # "屏幕" / "印刷"
    language: Optional[str]         # "中文" / "英文" / "中英混排"
    budget: Optional[str]           # "免费" / "商用可付费"


class FontRecommendation(BaseModel):
    """单条推荐"""
    font_id: str
    font_name: str
    match_score: float              # 匹配度 0.0 ~ 1.0
    reason: str                     # "Roboto 具有现代、中性的气质，适合科技品牌..."
    tags_matched: list[str]         # 命中了哪些标签


class FontRecommendationResult(BaseModel):
    """B 的产出：推荐结果"""
    recommendations: list[FontRecommendation]
    brief_analysis: str             # 对用户 brief 的解读
    processing_time_ms: int
```

### API 接口契约

```
┌─────────────────────────────────────────────────────────────┐
│                       API 端点总览                           │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  工作流 A 负责：                                             │
│    POST /api/v1/recognize                                   │
│      输入: multipart/form-data (image file)                 │
│      输出: FontRecognitionResult                            │
│                                                             │
│  工作流 B 负责：                                             │
│    GET  /api/v1/fonts/{font_id}/knowledge                   │
│      输入: font_id (path param)                             │
│      输出: FontKnowledge                                    │
│                                                             │
│    POST /api/v1/recommend                                   │
│      输入: DesignBriefRequest (JSON body)                   │
│      输出: FontRecommendationResult                         │
│                                                             │
│    GET  /api/v1/fonts/search?q=roboto                       │
│      输入: query string                                     │
│      输出: list[FontCandidate] (模糊搜索)                    │
│                                                             │
│  前端组合调用流程：                                           │
│    1. 用户上传图片 → 调 A 的 /recognize                      │
│    2. 拿到 candidates → 用 font_id 调 B 的 /knowledge       │
│    3. 用户输入 brief → 调 B 的 /recommend                   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 数据库 Schema

```sql
-- B 负责建设和维护

CREATE TABLE fonts (
    font_id         TEXT PRIMARY KEY,   -- "roboto"
    font_name       TEXT NOT NULL,      -- "Roboto"
    designer        TEXT,               -- "Christian Robertson"
    foundry         TEXT,               -- "Google"
    year            INTEGER,            -- 2011
    license         TEXT,               -- "OFL" / "Apache 2.0" / "Commercial"
    classification  TEXT NOT NULL,      -- "sans-serif"
    stroke          TEXT,               -- "sans_serif" / "serif" / "slab_serif"
    description     TEXT,               -- 官方描述
    spirit          TEXT,               -- 字体精神/气质
    usage_advice    TEXT,               -- 使用建议
    language_support TEXT,              -- "latin,cyrillic,greek"
    source_url      TEXT,               -- "https://fonts.google.com/specimen/Roboto"
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE font_tags (
    font_id     TEXT NOT NULL REFERENCES fonts(font_id),
    tag_type    TEXT NOT NULL,       -- "mood" / "suitable_for" / "not_suitable_for"
    tag_value   TEXT NOT NULL,       -- "现代" / "科技品牌" / "儿童产品"
    weight      REAL DEFAULT 1.0,   -- 标签权重，用于推荐排序
    PRIMARY KEY (font_id, tag_type, tag_value)
);

CREATE TABLE font_pairings (
    font_id_1   TEXT NOT NULL REFERENCES fonts(font_id),
    font_id_2   TEXT NOT NULL REFERENCES fonts(font_id),
    context     TEXT,               -- "标题+正文" / "中英混排"
    note        TEXT,               -- "Roboto 做标题，Merriweather 做正文"
    PRIMARY KEY (font_id_1, font_id_2, context)
);

CREATE TABLE font_similarities (
    font_id     TEXT NOT NULL REFERENCES fonts(font_id),
    similar_id  TEXT NOT NULL REFERENCES fonts(font_id),
    similarity  REAL,               -- 0.0 ~ 1.0
    note        TEXT,               -- "免费替代 Helvetica"
    PRIMARY KEY (font_id, similar_id)
);

-- 用于推荐引擎的索引
CREATE INDEX idx_font_tags_type_value ON font_tags(tag_type, tag_value);
CREATE INDEX idx_font_tags_font_id ON font_tags(font_id);
```

---

## 项目目录结构

```
font-tool/
├── DEVELOPMENT_PLAN.md          # 本文件
├── shared/                      # 共享代码（双方都用）
│   ├── __init__.py
│   ├── models.py                # Pydantic 数据模型（上面定义的接口）
│   ├── config.py                # 配置（模型路径、数据库路径等）
│   └── exceptions.py            # 共享异常定义
│
├── workstream_a/                # 工作流 A：视觉识别
│   ├── __init__.py
│   ├── api.py                   # FastAPI 路由：/recognize
│   ├── preprocessor.py          # 图像预处理
│   ├── detector.py              # 文字区域检测
│   ├── classifier.py            # 字体分类模型封装
│   ├── models/                  # 模型文件（ONNX 等）
│   │   └── .gitkeep
│   └── tests/
│       ├── test_preprocessor.py
│       ├── test_classifier.py
│       └── test_api.py
│
├── workstream_b/                # 工作流 B：知识与推荐
│   ├── __init__.py
│   ├── api.py                   # FastAPI 路由：/fonts, /recommend
│   ├── database.py              # 数据库操作
│   ├── knowledge.py             # 知识查询与组装
│   ├── recommender.py           # 推荐引擎
│   ├── llm.py                   # 本地 LLM 封装
│   ├── data/
│   │   ├── fonts.db             # SQLite 数据库
│   │   ├── seed_data.json       # 初始字体数据
│   │   └── prompts/             # LLM Prompt 模板
│   │       ├── knowledge.txt
│   │       └── recommend.txt
│   └── tests/
│       ├── test_database.py
│       ├── test_knowledge.py
│       ├── test_recommender.py
│       └── test_api.py
│
├── frontend/                    # 前端
│   ├── index.html
│   ├── css/
│   ├── js/
│   └── assets/
│
├── app.py                       # FastAPI 主入口，挂载 A 和 B 的路由
├── requirements.txt
└── README.md
```

---

## 时间线

```
        第1周        第2周        第3周        第4周        第5周
        ┌───────────┬───────────┬───────────┬───────────┬───────────┐
   A    │ 基础搭建   │ 预处理     │ 模型集成   │ 前端交互   │ 联调优化   │
        │ 接口定义   │ 文字检测   │ 识别 API  │           │           │
        ├───────────┼───────────┼───────────┼───────────┼───────────┤
   B    │ 基础搭建   │ 知识库建设 │ LLM 集成  │ 前端交互   │ 联调优化   │
        │ 接口定义   │ 查询服务   │ 推荐引擎  │           │           │
        ├───────────┼───────────┼───────────┼───────────┼───────────┤
  共同   │★接口确认  │           │           │           │★端到端    │
        │★目录结构  │           │           │           │ 联调测试   │
        └───────────┴───────────┴───────────┴───────────┴───────────┘

  ★ = 双方必须同步的节点
```

---

## 各自独立测试方案

### 工作流 A 独立测试（不依赖 B）

A 可以完全独立运行和测试，不需要等 B 的知识库：

```python
# workstream_a/tests/test_api.py

def test_recognize_returns_valid_structure():
    """上传一张已知字体图片，验证返回结构正确"""
    with open("test_data/roboto_sample.png", "rb") as f:
        response = client.post("/api/v1/recognize", files={"image": f})
    result = FontRecognitionResult(**response.json())
    assert len(result.candidates) > 0
    assert result.candidates[0].confidence > 0

def test_recognize_top1_accuracy():
    """用 100 张标注好的测试图，检查 Top-1 准确率"""
    correct = 0
    for img_path, expected_font in TEST_DATASET:
        result = recognize(img_path)
        if result.candidates[0].font_id == expected_font:
            correct += 1
    accuracy = correct / len(TEST_DATASET)
    assert accuracy > 0.7  # Top-1 至少 70%

def test_reject_invalid_image():
    """上传无文字的图片，应返回空候选或错误"""
    ...
```

### 工作流 B 独立测试（不依赖 A）

B 可以直接用 font_id 调用，不需要等 A 的识别模块：

```python
# workstream_b/tests/test_api.py

def test_knowledge_returns_valid_structure():
    """查询已知字体，验证返回结构完整"""
    response = client.get("/api/v1/fonts/roboto/knowledge")
    knowledge = FontKnowledge(**response.json())
    assert knowledge.font_name == "Roboto"
    assert len(knowledge.mood_tags) > 0
    assert knowledge.designer is not None

def test_recommend_returns_results():
    """输入设计 brief，验证返回推荐"""
    brief = DesignBriefRequest(
        description="高端护肤品牌官网，优雅、现代、女性化",
        usage="标题",
        medium="屏幕",
        language="中英混排"
    )
    response = client.post("/api/v1/recommend", json=brief.model_dump())
    result = FontRecommendationResult(**response.json())
    assert len(result.recommendations) >= 3
    assert result.brief_analysis != ""

def test_knowledge_unknown_font():
    """查询不存在的字体，应返回 404"""
    response = client.get("/api/v1/fonts/nonexistent_xyz/knowledge")
    assert response.status_code == 404
```

### 联调测试（第 5 周，双方一起）

```python
# tests/test_integration.py

def test_full_pipeline_recognize_then_knowledge():
    """完整流程：上传图片 → 识别 → 查知识"""
    # Step 1: A 识别
    with open("test_data/roboto_sample.png", "rb") as f:
        recog = client.post("/api/v1/recognize", files={"image": f})
    result = FontRecognitionResult(**recog.json())
    top_font_id = result.candidates[0].font_id

    # Step 2: 用识别结果去 B 查知识
    knowledge = client.get(f"/api/v1/fonts/{top_font_id}/knowledge")
    assert knowledge.status_code == 200
    info = FontKnowledge(**knowledge.json())
    assert info.font_id == top_font_id
    assert info.description != ""

def test_full_pipeline_recommend():
    """完整流程：输入 brief → 推荐 → 每个推荐都能查到知识"""
    brief = DesignBriefRequest(description="科技公司品牌设计")
    rec = client.post("/api/v1/recommend", json=brief.model_dump())
    result = FontRecommendationResult(**rec.json())

    for font_rec in result.recommendations:
        k = client.get(f"/api/v1/fonts/{font_rec.font_id}/knowledge")
        assert k.status_code == 200
```

---

## 两个工作流的连接点总结

```
┌──────────────────────────────────────────────────────────────┐
│                      连接点清单                               │
├──────────┬──────────────────┬────────────────────────────────┤
│  编号     │  连接点           │  说明                          │
├──────────┼──────────────────┼────────────────────────────────┤
│  C-1     │  FontCandidate   │  A 输出的字体候选结构            │
│          │                  │  B 用 font_id 来查知识          │
│          │                  │  font_id 命名规则必须一致        │
├──────────┼──────────────────┼────────────────────────────────┤
│  C-2     │  font_id 命名    │  必须双方统一                    │
│          │                  │  建议用 Google Fonts slug       │
│          │                  │  如 "roboto", "open-sans"       │
├──────────┼──────────────────┼────────────────────────────────┤
│  C-3     │  classification  │  字体分类枚举值必须一致           │
│          │                  │  统一用: serif, sans-serif,     │
│          │                  │  display, handwriting, monospace│
├──────────┼──────────────────┼────────────────────────────────┤
│  C-4     │  前端调用顺序     │  先调 A 的 /recognize           │
│          │                  │  再用结果调 B 的 /knowledge     │
│          │                  │  Brief 推荐直接调 B             │
├──────────┼──────────────────┼────────────────────────────────┤
│  C-5     │  错误处理约定     │  A 识别不到字体: 返回空列表       │
│          │                  │  B 查不到字体: 返回 404          │
│          │                  │  B 推荐无结果: 返回空列表+说明    │
└──────────┴──────────────────┴────────────────────────────────┘
```

---

## 技术栈

| 模块         | 技术选型                                          |
|-------------|--------------------------------------------------|
| 后端框架     | Python + FastAPI                                  |
| 字体识别模型 | ONNX (storia/font-classify-onnx) + onnxruntime   |
| 图像预处理   | OpenCV + Pillow                                   |
| 数据库       | SQLite（本地轻量）                                 |
| 本地 LLM    | Ollama + Qwen2.5-7B-Instruct（或 3B 量级）        |
| 前端         | HTML + CSS + JavaScript（或 Vue/React 按偏好）     |
| 测试         | pytest + httpx（API 测试）                         |

---

## 第 1 周必须完成的共同任务

- [ ] 确认 shared/models.py 中的所有数据结构
- [ ] 确认 font_id 命名规则（建议跟 Google Fonts slug 一致）
- [ ] 确认 classification 枚举值
- [ ] 确认 API 路径和请求/响应格式
- [ ] 搭建项目目录结构
- [ ] 各自能独立启动自己的 API 并返回 mock 数据

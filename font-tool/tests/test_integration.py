"""
联调测试 — 第 5 周双方一起跑

验证 A 和 B 组合使用的端到端流程。
"""

import pytest
from httpx import AsyncClient, ASGITransport
from app import app
from shared.models import FontRecognitionResult, FontKnowledge, FontRecommendationResult


@pytest.mark.anyio
async def test_recognize_then_knowledge():
    """完整流程：上传图片 → 识别 → 查知识"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # A: 识别
        with open("workstream_a/tests/fixtures/sample.png", "rb") as f:
            recog_resp = await client.post(
                "/api/v1/recognize",
                files={"image": ("sample.png", f, "image/png")},
            )
        assert recog_resp.status_code == 200
        result = FontRecognitionResult(**recog_resp.json())
        top_font_id = result.candidates[0].font_id

        # B: 用识别结果查知识
        knowledge_resp = await client.get(f"/api/v1/fonts/{top_font_id}/knowledge")
        assert knowledge_resp.status_code == 200
        knowledge = FontKnowledge(**knowledge_resp.json())
        assert knowledge.font_id == top_font_id
        assert knowledge.description != ""
        assert knowledge.spirit != ""


@pytest.mark.anyio
async def test_recommend_then_knowledge():
    """完整流程：输入 brief → 推荐 → 每个推荐都能查到知识"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        brief = {"description": "科技公司品牌设计，现代、专业、可信赖"}
        rec_resp = await client.post("/api/v1/recommend", json=brief)
        assert rec_resp.status_code == 200
        result = FontRecommendationResult(**rec_resp.json())

        for font_rec in result.recommendations:
            k_resp = await client.get(
                f"/api/v1/fonts/{font_rec.font_id}/knowledge"
            )
            # 联调时所有推荐的字体都应该在知识库中
            assert k_resp.status_code == 200, (
                f"推荐了 {font_rec.font_id} 但知识库中查不到"
            )


@pytest.mark.anyio
async def test_all_endpoints_accessible():
    """基础健康检查：所有端点都能访问"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        health = await client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

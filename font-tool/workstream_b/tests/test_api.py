"""
工作流 B — API 测试

可独立于工作流 A 运行。
"""

import pytest
from httpx import AsyncClient, ASGITransport
from app import app
from shared.models import FontKnowledge, FontRecommendationResult, DesignBriefRequest


@pytest.mark.anyio
async def test_knowledge_returns_valid_structure():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/fonts/roboto/knowledge")
    assert response.status_code == 200
    knowledge = FontKnowledge(**response.json())
    assert knowledge.font_name == "Roboto"
    assert len(knowledge.mood_tags) > 0
    assert knowledge.designer is not None
    assert knowledge.spirit != ""


@pytest.mark.anyio
async def test_knowledge_unknown_font_returns_404():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/v1/fonts/nonexistent_xyz/knowledge")
    assert response.status_code == 404


@pytest.mark.anyio
async def test_recommend_returns_results():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        brief = {
            "description": "高端护肤品牌官网，优雅、现代、女性化",
            "usage": "标题",
            "medium": "屏幕",
            "language": "中英混排",
        }
        response = await client.post("/api/v1/recommend", json=brief)
    assert response.status_code == 200
    result = FontRecommendationResult(**response.json())
    assert len(result.recommendations) >= 1
    assert result.brief_analysis != ""


@pytest.mark.anyio
async def test_recommend_each_has_reason():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        brief = {"description": "科技公司品牌设计"}
        response = await client.post("/api/v1/recommend", json=brief)
    result = FontRecommendationResult(**response.json())
    for rec in result.recommendations:
        assert rec.reason != ""
        assert rec.match_score > 0

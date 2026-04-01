"""
工作流 A — API 测试

可独立于工作流 B 运行。
"""

import pytest
from httpx import AsyncClient, ASGITransport
from app import app
from shared.models import FontRecognitionResult


@pytest.mark.anyio
async def test_recognize_returns_valid_structure():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        with open("workstream_a/tests/fixtures/sample.png", "rb") as f:
            response = await client.post(
                "/api/v1/recognize",
                files={"image": ("sample.png", f, "image/png")},
            )
    assert response.status_code == 200
    result = FontRecognitionResult(**response.json())
    assert len(result.candidates) > 0
    assert result.candidates[0].confidence > 0


@pytest.mark.anyio
async def test_recognize_candidates_sorted_by_confidence():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        with open("workstream_a/tests/fixtures/sample.png", "rb") as f:
            response = await client.post(
                "/api/v1/recognize",
                files={"image": ("sample.png", f, "image/png")},
            )
    result = FontRecognitionResult(**response.json())
    confidences = [c.confidence for c in result.candidates]
    assert confidences == sorted(confidences, reverse=True)

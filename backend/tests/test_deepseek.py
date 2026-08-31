import json

import httpx
import pytest

from app.llm.deepseek import DeepSeekClient, DeepSeekError, build_polish_prompt


def test_deepseek_rejects_malformed_json(monkeypatch):
    response = httpx.Response(
        200,
        json={"choices": [{"message": {"content": "not-json"}}]},
        request=httpx.Request("POST", "https://example.test"),
    )
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: response)

    with pytest.raises(DeepSeekError, match="invalid response"):
        DeepSeekClient(api_key="test-key").polish("原文", [], {})


def test_deepseek_rejects_http_failure(monkeypatch):
    response = httpx.Response(401, request=httpx.Request("POST", "https://example.test"))
    monkeypatch.setattr(httpx, "post", lambda *args, **kwargs: response)

    with pytest.raises(DeepSeekError, match="invalid response"):
        DeepSeekClient(api_key="test-key").polish("原文", [], {})


@pytest.mark.parametrize(
    ("mode", "required_constraint"),
    [
        ("light", "尽量保留原文的段落、句子结构与叙述顺序"),
        ("deep", "必须对措辞、句式、节奏和段落衔接做明显润色"),
        ("rewrite", "以具有鲜明朱自清散文特征的现代白话重写"),
    ],
)
def test_polish_prompt_has_mode_specific_constraints(mode, required_constraint):
    prompt = build_polish_prompt("原文", [], {}, mode=mode)

    assert prompt["rewriteMode"] == mode
    assert required_constraint in "\n".join(prompt["constraints"])


@pytest.mark.parametrize(
    ("text", "expected_guidance"),
    [
        ("我喜欢你", "保持单句或原有段落数"),
        ("春雨落在窗台上，我停下来听了一会儿。" * 3, "通常不超过原文的 1.2 倍"),
        ("长" * 301, "不得通过新增情节或抒情来拉长篇幅"),
    ],
)
def test_polish_prompt_matches_output_scope_to_input_length(text, expected_guidance):
    prompt = build_polish_prompt(text, [], {}, mode="deep")

    assert expected_guidance in "\n".join(prompt["constraints"])


@pytest.mark.parametrize(
    ("mode", "expected_guidance"),
    [
        ("deep", "短文本的“深度”指表达更准确、节奏更妥帖，不指扩写内容"),
        ("rewrite", "不得为了体现风格把它扩展成完整场景、回忆或抒情段落"),
    ],
)
def test_polish_prompt_prevents_short_text_expansion_in_deeper_modes(mode, expected_guidance):
    prompt = build_polish_prompt("我喜欢你", [], {}, mode=mode)

    assert expected_guidance in "\n".join(prompt["constraints"])


def test_polish_prompt_limits_change_notes_to_substantive_edits():
    prompt = build_polish_prompt("原文", [], {}, mode="light")

    constraints = "\n".join(prompt["constraints"])
    assert "仅列 1～3 条真正影响表达的修改" in constraints
    assert "禁止写“保留”“未改动”“未作改动”" in constraints


def test_deepseek_sends_selected_rewrite_mode(monkeypatch):
    response = httpx.Response(
        200,
        json={
            "choices": [
                {
                    "message": {
                        "content": '{"polishedText":"改写后","changeNotes":["调整节奏"]}'
                    }
                }
            ]
        },
        request=httpx.Request("POST", "https://example.test"),
    )
    captured = {}

    def fake_post(*args, **kwargs):
        captured.update(kwargs)
        return response

    monkeypatch.setattr(httpx, "post", fake_post)

    DeepSeekClient(api_key="test-key").polish("原文", [], {}, mode="deep")

    prompt = json.loads(captured["json"]["messages"][1]["content"])
    assert prompt["rewriteMode"] == "deep"

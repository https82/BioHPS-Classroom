"""DeepSeek Chat Completions for student questions and teacher preparation."""
import os
import threading
import time

import requests

DEFAULT_BASE = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"
# Keep older DeepSeek-only deployments working without forwarding obsolete IDs.
_MODEL_IDS = {
    DEFAULT_MODEL: DEFAULT_MODEL,
    "deepseek-v4-pro": "deepseek-v4-pro",
    "deepseek-v4-flash": DEFAULT_MODEL,
    "deepseek-chat": DEFAULT_MODEL,
    "deepseek-reasoner": DEFAULT_MODEL,
}
_ENDPOINTS = {
    base + suffix: base + "/chat/completions"
    for base in (DEFAULT_BASE, DEFAULT_BASE + "/v1")
    for suffix in ("", "/chat/completions")
}
_IN_FLIGHT = threading.BoundedSemaphore(1)


def provider_name():
    return "DeepSeek"


def read_config(key, default=""):
    try:
        import streamlit as st
        return st.secrets.get(key, os.getenv(key, default))
    except Exception:
        return os.getenv(key, default)


def _configured_value(value):
    value = str(value or "").strip()
    return bool(value) and not any(mark in value.lower() for mark in (
        "请填写", "请填入", "your_api_key", "example_api_key", "placeholder"))


def _settings():
    # Reject stale provider settings before attempting any network request.
    base = str(read_config("BIOHPS_API_BASE", DEFAULT_BASE) or "").strip().rstrip("/")
    name = str(read_config("BIOHPS_MODEL", DEFAULT_MODEL) or "").strip().lower()
    key = str(read_config("BIOHPS_API_KEY", "") or "").strip()
    endpoint = _ENDPOINTS.get(base)
    model = _MODEL_IDS.get(name)
    issues = []
    if not endpoint:
        issues.append("API地址")
    if not model:
        issues.append("模型名称")
    if not _configured_value(key):
        issues.append("API密钥")
    return endpoint, model, key, issues


def config_status():
    _, model, _, issues = _settings()
    return {"ready": not issues, "missing_labels": issues, "model": model}


def _failure(message, model=None, tokens=None):
    return {"ok": False, "error": message, "model": model, "text": "", "tokens": tokens}


def call_ai(messages, requester=None, *, json_output=False, max_tokens=2200):
    endpoint, model, key, issues = _settings()
    if issues:
        return _failure("请检查 DeepSeek 配置中的" + "、".join(issues))
    payload = {
        "model": model, "messages": messages, "max_tokens": max_tokens,
        "stream": False, "thinking": {"type": "disabled"},
    }
    if json_output:
        # mentor_agent supplies the JSON example and validates the returned lesson locally.
        payload["response_format"] = {"type": "json_object"}
    post = requester or requests.post
    try:
        with _IN_FLIGHT:
            for attempt in range(2):
                response = post(
                    endpoint, headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
                    json=payload, timeout=85, allow_redirects=False,
                )
                status = getattr(response, "status_code", 200 if response.ok else 500)
                if status not in (429, 503) or attempt:
                    break
                time.sleep(1.2)
        if not 200 <= status < 300:
            hints = {400: "请求参数不兼容", 401: "API密钥无效", 402: "余额不足",
                     403: "调用权限不足", 404: "模型不可用", 429: "触发额度或频率限制",
                     503: "服务暂时不可用"}
            return _failure(f"DeepSeek HTTP {status} · " + hints.get(status, "服务请求失败"), model)
        data = response.json()
        choice = data["choices"][0]
        tokens = data.get("usage")
        if choice.get("finish_reason") not in (None, "stop"):
            return _failure("DeepSeek 回答未完成，请缩短问题或减少学情记录后重试。", model, tokens)
        # Only the final answer may reach the UI. Never expose reasoning_content or raw errors.
        content = choice["message"].get("content")
        if not isinstance(content, str) or not content.strip():
            return _failure("DeepSeek 返回空文本，请缩短问题后重试。", model, tokens)
        return {"ok": True, "error": "", "model": data.get("model") or model,
                "text": content.strip(), "tokens": tokens, "provider": provider_name(),
                "response_id": data.get("id") or ""}
    except requests.Timeout:
        return _failure("DeepSeek 请求超时，请稍后重试。", model)
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError, AttributeError):
        return _failure("DeepSeek 响应异常，请稍后重试。", model)

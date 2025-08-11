from __future__ import annotations

import os
import json
from typing import List, Dict, Any, Optional

import requests
from openai import OpenAI


SYSTEM_SUMMARY = """
You are an assistant that reviews competitor product updates scraped from the web and produces a crisp executive summary. Focus on: new features, pricing/packaging changes, partnerships, markets, and positioning. Keep it under 200 words.
""".strip()

SYSTEM_SWOT = """
You are an assistant that writes a concise SWOT (Strengths, Weaknesses, Opportunities, Threats) from an executive summary of competitor activity.
Return JSON with keys: strengths, weaknesses, opportunities, threats. Each value should be an array of 3-6 short bullets (max 20 words each).
""".strip()


# Provider keys: 'heuristic', 'openai', 'groq', 'ollama'
DEFAULT_OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
DEFAULT_GROQ_MODEL = os.getenv("GROQ_MODEL", "llama3-8b-8192")
DEFAULT_OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
DEFAULT_OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")


def _heuristic_summary(pages: List[Dict[str, Any]]) -> str:
    topics = list({h for p in pages for h in p.get("headings", [])[:2]})
    if not topics:
        topics = ["general product updates"]
    return (
        "Heuristic summary: competitors are publishing updates. Notable topics include: "
        + ", ".join(topics)
        + "."
    )


def _heuristic_swot() -> Dict[str, List[str]]:
    return {
        "strengths": ["Strong product velocity", "Clear messaging"],
        "weaknesses": ["Potential feature gaps", "Limited enterprise proof points"],
        "opportunities": ["Upsell AI add-ons", "Expand into adjacent verticals"],
        "threats": ["Price competition", "Platform consolidation by hyperscalers"],
    }


def _client_openai() -> Optional[OpenAI]:
    try:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return None
        return OpenAI(api_key=api_key)
    except Exception:
        return None


def _chat_openai(messages: List[Dict[str, str]], model: Optional[str]) -> Optional[str]:
    client = _client_openai()
    if client is None:
        return None
    try:
        resp = client.chat.completions.create(
            model=model or DEFAULT_OPENAI_MODEL,
            messages=messages,
            temperature=0.3,
            max_tokens=600,
        )
        return (resp.choices[0].message.content or "").strip()
    except Exception:
        return None


def _chat_groq(messages: List[Dict[str, str]], model: Optional[str], json_mode: bool = False) -> Optional[str]:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        return None
    try:
        url = "https://api.groq.com/openai/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model or DEFAULT_GROQ_MODEL,
            "messages": messages,
            "temperature": 0.2 if json_mode else 0.3,
            "max_tokens": 600,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        return (data["choices"][0]["message"]["content"] or "").strip()
    except Exception:
        return None


def _chat_ollama(messages: List[Dict[str, str]], model: Optional[str], host: Optional[str], json_mode: bool = False) -> Optional[str]:
    try:
        url = (host or DEFAULT_OLLAMA_HOST).rstrip("/") + "/api/chat"
        payload = {
            "model": model or DEFAULT_OLLAMA_MODEL,
            "messages": messages,
            "stream": False,
            # Provide a system prompt for JSON if requested
            "options": {"temperature": 0.2 if json_mode else 0.3},
        }
        if json_mode:
            messages = messages + [{"role": "system", "content": "Return only valid minified JSON."}]
            payload["messages"] = messages
        resp = requests.post(url, json=payload, timeout=60)
        resp.raise_for_status()
        data = resp.json()
        # Newer Ollama returns {'message': {'content': '...'}}
        if isinstance(data, dict):
            if "message" in data and isinstance(data["message"], dict):
                return (data["message"].get("content") or "").strip()
            # Fallback older format
            if "response" in data:
                return (data.get("response") or "").strip()
        return None
    except Exception:
        return None


def summarize_activity(
    pages: List[Dict[str, Any]],
    use_ai: bool = True,
    provider: str = "heuristic",
    model: Optional[str] = None,
    ollama_host: Optional[str] = None,
) -> str:
    if not pages:
        return "No pages analyzed."

    compact = []
    for p in pages[:5]:
        compact.append(f"TITLE: {p.get('title','')}\nTOP HEADINGS: {', '.join(p.get('headings', [])[:6])}")
    context = "\n\n".join(compact)

    if not use_ai or provider == "heuristic":
        return _heuristic_summary(pages)

    messages = [
        {"role": "system", "content": SYSTEM_SUMMARY},
        {"role": "user", "content": context},
    ]

    content: Optional[str] = None
    if provider == "openai":
        content = _chat_openai(messages, model)
    elif provider == "groq":
        content = _chat_groq(messages, model, json_mode=False)
    elif provider == "ollama":
        content = _chat_ollama(messages, model, host=ollama_host, json_mode=False)

    return content or _heuristic_summary(pages)


def generate_swot(
    summary: str,
    use_ai: bool = True,
    provider: str = "heuristic",
    model: Optional[str] = None,
    ollama_host: Optional[str] = None,
) -> Dict[str, List[str]]:
    if not summary:
        return {"strengths": [], "weaknesses": [], "opportunities": [], "threats": []}

    if not use_ai or provider == "heuristic":
        return _heuristic_swot()

    user_content = (
        f"Executive summary:\n{summary}\n\n"
        "Return JSON with strengths, weaknesses, opportunities, threats as arrays."
    )
    messages = [
        {"role": "system", "content": SYSTEM_SWOT},
        {"role": "user", "content": user_content},
    ]

    content: Optional[str] = None
    if provider == "openai":
        # OpenAI JSON mode
        client = _client_openai()
        if client is not None:
            try:
                resp = client.chat.completions.create(
                    model=model or DEFAULT_OPENAI_MODEL,
                    messages=messages,
                    temperature=0.2,
                    max_tokens=600,
                    response_format={"type": "json_object"},
                )
                content = (resp.choices[0].message.content or "").strip()
            except Exception:
                content = None
    elif provider == "groq":
        content = _chat_groq(messages, model, json_mode=True)
    elif provider == "ollama":
        content = _chat_ollama(messages, model, host=ollama_host, json_mode=True)

    try:
        if content:
            data = json.loads(content)
            return {
                "strengths": data.get("strengths", []),
                "weaknesses": data.get("weaknesses", []),
                "opportunities": data.get("opportunities", []),
                "threats": data.get("threats", []),
            }
    except Exception:
        pass

    return _heuristic_swot() 
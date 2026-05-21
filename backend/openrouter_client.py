import os
from typing import Dict, List, Optional

from dotenv import load_dotenv
from openai import AsyncOpenAI


load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), ".env"))

MODEL_ALIASES: Dict[str, str] = {
    "gpt": "openai/gpt-4o-mini",
    "claude": "anthropic/claude-3.5-sonnet",
    "deepseek": "deepseek/deepseek-chat",
    "llama": "meta-llama/llama-3.1-70b-instruct",
}


def resolve_model(model: Optional[str] = None) -> str:
    selected = model or os.getenv("OPENROUTER_MODEL", "openai/gpt-4o-mini")
    return MODEL_ALIASES.get(selected.lower(), selected)


def get_openrouter_client() -> AsyncOpenAI:
    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise EnvironmentError("Set OPENROUTER_API_KEY in backend/.env or your shell environment.")

    return AsyncOpenAI(
        api_key=api_key,
        base_url=os.getenv("OPENROUTER_API_BASE", "https://openrouter.ai/api/v1"),
        default_headers={
            "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL", "http://localhost:8000"),
            "X-Title": os.getenv("OPENROUTER_APP_NAME", "AI Banking Engagement Bot with RAG"),
        },
    )


async def generate_banking_response(
    messages: List[Dict[str, str]],
    model: Optional[str] = None,
    temperature: float = 0.45,
) -> str:
    client = get_openrouter_client()
    response = await client.chat.completions.create(
        model=resolve_model(model),
        messages=messages,
        temperature=temperature,
    )
    return response.choices[0].message.content or ""

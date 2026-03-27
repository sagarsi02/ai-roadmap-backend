import os
from openai import AsyncOpenAI

from src.config.settings import DEFAULT_CHAT_APP_MODELS



client = AsyncOpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
)

async def get_answer_by_llm(
    llm_messages: list[dict[str, str]],
    llm_model: str = DEFAULT_CHAT_APP_MODELS,
) -> str:
    response = await client.chat.completions.create(
        model=llm_model,
        messages=llm_messages,
    )
    return response.choices[0].message.content or ""

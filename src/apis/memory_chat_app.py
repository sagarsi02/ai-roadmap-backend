from typing import Annotated
from openai import OpenAIError
from fastapi import APIRouter, HTTPException, Query

from src.components.openai import get_answer_by_llm
from src.config.context import memory_aware_chat_app_system_prompt_rule
from src.models.models import MemoryAwareChatApp, MemoryAwareChatAppResponse

memory_chat_app = APIRouter()


MEMORY_CONTEXT = [
    {"role": "system", "content": memory_aware_chat_app_system_prompt_rule}
]

@memory_chat_app.get(
    "/memmory-chat-api",
    summary="Memory-aware chat with shared in-process memory",
    description="Memory chat. Requires `questions`. Uses shared in-process memory for follow-up chats. Resets on restart and is not per-user.",
    tags=["Memory Aware Chat Api"],
    status_code=200,
    response_model=MemoryAwareChatAppResponse,
    responses={
        200: {"description": "Assistant response using the current shared in-memory conversation context."},
        422: {"description": "Validation error. The required `questions` query parameter is missing or empty."},
        502: {"description": "Upstream OpenAI request failed."},
    },
)
async def chat_app_api(query_params: Annotated[MemoryAwareChatApp, Query()]):
    questions = query_params.questions
    MEMORY_CONTEXT.append({"role": "user", "content": questions})
    try:
        answer = await get_answer_by_llm(llm_messages=MEMORY_CONTEXT)
        MEMORY_CONTEXT.append({"role": "assistant", "content": answer})
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail=f"OpenAI request failed: {exc}") from exc

    return MemoryAwareChatAppResponse(
        your_questions=questions,
        your_question_answer=answer,
    )

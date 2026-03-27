from typing import Annotated
from openai import OpenAIError
from fastapi import APIRouter, HTTPException, Query

from src.config.context import chat_app_system_prompt_rule
from src.components.openai import get_answer_by_llm
from src.models.models import ChatApp, ChatAppResponse



chat_app = APIRouter()

@chat_app.get(
    "/chat-api",
    summary="General chat without memory",
    description="Single-turn chat. Requires `questions`. General discussion only, no code. No memory is stored.",
    status_code=200,
    tags=["Chat Api"],
    response_model=ChatAppResponse,
    responses={
        200: {"description": "Assistant response for a single-turn chat request."},
        422: {"description": "Validation error. The required `questions` query parameter is missing or empty."},
        502: {"description": "Upstream OpenAI request failed."},
    },
)
async def chat_api(query_params: Annotated[ChatApp, Query()]):
    questions = query_params.questions
    llm_messages = [
        {"role": "system", "content": chat_app_system_prompt_rule},
        {"role": "user", "content": questions},
    ]
    try:
        answer = await get_answer_by_llm(llm_messages=llm_messages)
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail=f"OpenAI request failed: {exc}") from exc

    return ChatAppResponse(
        your_questions=questions,
        your_question_answer=answer,
    )

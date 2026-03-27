from pydantic import BaseModel, Field


class ChatApp(BaseModel):
    questions: str = Field(
        ...,
        min_length=1,
        description="Required question. General chat only, no code requests.",
        examples=["What is an LLM?"],
    )


class ChatAppResponse(BaseModel):
    your_questions: str = Field(
        ...,
        description="User question.",
    )
    your_question_answer: str = Field(
        ...,
        description="Assistant answer.",
    )


class MemoryAwareChatApp(BaseModel):
    questions: str = Field(
        ...,
        min_length=1,
        description="Required question. Uses current in-memory chat context.",
        examples=["My name is Sagar, remember it."],
    )


class MemoryAwareChatAppResponse(BaseModel):
    your_questions: str = Field(
        ...,
        description="User question.",
    )
    your_question_answer: str = Field(
        ...,
        description="Assistant answer using current memory.",
    )


class DocumentUploadResponse(BaseModel):
    file_name: str = Field(
        ...,
        description="Uploaded file name.",
    )
    file_type: str = Field(
        ...,
        description="Detected file content type.",
    )
    character_count: int = Field(
        ...,
        description="Total extracted character count.",
    )


class PdfChatApp(BaseModel):
    questions: str = Field(
        ...,
        min_length=1,
        description="Required question. Uses current in-memory chat context.",
        examples=["My name is Sagar, remember it."],
    )

class PdfChatAppResponse(BaseModel):
    your_questions: str = Field(
        ...,
        description="User question.",
    )
    your_question_answer: str = Field(
        ...,
        description="Assistant answer using current memory.",
    )
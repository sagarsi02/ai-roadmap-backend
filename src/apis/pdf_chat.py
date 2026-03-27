from io import BytesIO
from pathlib import Path
from pypdf import PdfReader
from typing import Annotated
from openai import OpenAIError
from pypdf.errors import PdfReadError
from fastapi import (
    File,
    Query,
    APIRouter,
    UploadFile,
    HTTPException,
)

from src.config import settings
from src.components.openai import get_answer_by_llm
from src.config.context import pdf_chat_system_prompt_rule
from src.models.models import PdfChatApp
from src.models.models import DocumentUploadResponse, PdfChatAppResponse
from src.components.langchains import (
    pdf_data_chunking,
    user_query_embedding,
    search_similar_chunks,
    reset_vectorstore,
    content_chunks_to_embedding,
    store_embedding_in_vectorstore,
)

pdf_router = APIRouter()


pdf_chunk=None
embeddings=None
documents=None

def _is_pdf_file(file_name: str, content_type: str | None, file_bytes: bytes) -> bool:
    extension = Path(file_name).suffix.lower()
    return (
        extension == ".pdf"
        or content_type == "application/pdf"
        or file_bytes.startswith(b"%PDF")
    )


def _extract_pdf_text(file_bytes: bytes) -> str:
    reader = PdfReader(BytesIO(file_bytes))
    pages: list[str] = []

    for index, page in enumerate(reader.pages, start=1):
        page_text = (page.extract_text() or "").strip()
        if page_text:
            pages.append(f"[Page {index}]\n{page_text}")

    return "\n\n".join(pages).strip()
def _read_uploaded_document(
    file_name: str,
    content_type: str | None,
    file_bytes: bytes,
) -> tuple[str, str]:
    if _is_pdf_file(file_name=file_name, content_type=content_type, file_bytes=file_bytes):
        return _extract_pdf_text(file_bytes), "application/pdf"

    raise ValueError("Unsupported file type. Only PDF files are allowed.")

@pdf_router.post(
    "/documents-upload",
    summary="Upload a document and read its content",
    description="Accepts direct PDF uploads, extracts readable content, and returns the text.",
    tags=["Document Upload"],
    response_model=DocumentUploadResponse,
    responses={
        200: {"description": "Document content extracted successfully."},
        400: {"description": "Invalid upload request or unreadable file."},
        413: {"description": "Uploaded file is too large."},
        415: {"description": "Unsupported file type. Only PDF is accepted."},
        422: {"description": "Readable text could not be extracted from the file."},
        500: {"description": "Unexpected error while processing the document."},
    },
)
async def documents_uploader(file: UploadFile = File(...)):
    global pdf_chunk, embeddings, documents

    if not file.filename or not file.filename.strip():
        raise HTTPException(status_code=400, detail="File name is required.")

    file_bytes = await file.read()
    await file.close()

    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    if len(file_bytes) > settings.MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 10 MB upload limit.",
        )

    try:
        content, detected_type = _read_uploaded_document(
            file_name=file.filename,
            content_type=file.content_type,
            file_bytes=file_bytes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except PdfReadError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid PDF file: {exc}") from exc
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to read uploaded document: {exc}",
        ) from exc

    if not content:
        raise HTTPException(
            status_code=422,
            detail="Document was read successfully but no text content was found.",
        )
    # Text Chunking
    pdf_chunk = pdf_data_chunking(content)
    # Chunking Convert in embedding
    embeddings = await content_chunks_to_embedding(pdf_chunk)

    reset_vectorstore()
    
    # Map Chunks and embedding in one dict
    documents = [
        {
            "id": i,
            "text": chunk,
            "embedding": embedding,
            "metadata": {
                "source": file.filename,
                "chunk_index": i
            }
        }
        for i, (chunk, embedding) in enumerate(zip(pdf_chunk, embeddings))
    ]
    store_embedding_in_vectorstore(documents)
    
    return DocumentUploadResponse(
        file_name=file.filename,
        file_type=detected_type,
        character_count=len(content),
    )

@pdf_router.post(
    "/chat-with-docs",
    summary="Ask your query with the Uploaded document",
    tags=["Document Upload"],
    status_code=200,
    response_model=PdfChatAppResponse,
)
async def chat_with_docs(query_params: Annotated[PdfChatApp, Query()]):
    global pdf_chunk, embeddings, documents

    if not documents:
        raise HTTPException(
            status_code=400,
            detail="No document has been uploaded yet.",
        )

    questions = query_params.questions

    try:
        embedded_query = await user_query_embedding(questions)
        similar_chunks = search_similar_chunks(embedded_query)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail=f"OpenAI request failed: {exc}") from exc

    if not similar_chunks:
        raise HTTPException(
            status_code=404,
            detail="No relevant document chunks were found for this question.",
        )

    context = "\n\n".join(
        f"Chunk {chunk['metadata'].get('chunk_index', index)}:\n{chunk['text']}"
        for index, chunk in enumerate(similar_chunks, start=1)
    )
    print("context :: %s", context)

    llm_messages = [
        {"role": "system", "content": pdf_chat_system_prompt_rule},
        {
            "role": "user",
            "content": (
                f"Question: {questions}\n\n"
                f"Document context:\n{context}"
            ),
        },
    ]

    try:
        answer = await get_answer_by_llm(llm_messages=llm_messages)
    except OpenAIError as exc:
        raise HTTPException(status_code=502, detail=f"OpenAI request failed: {exc}") from exc

    return PdfChatAppResponse(
        your_questions=questions,
        your_question_answer=answer,
    )

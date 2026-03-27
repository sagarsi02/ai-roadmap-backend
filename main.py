from fastapi import FastAPI
from src.apis.chat_app import chat_app
from src.apis.pdf_chat import pdf_router
from src.apis.memory_chat_app import memory_chat_app

app = FastAPI()


@app.get("/", tags=["Landing Page"])
async def welcome_users():
    """Welcome Api

    Returns:
        Greeting Messages
    """
    return {"message": "Hi, Welcome to AI Roadmap projects"}


app.include_router(chat_app)
app.include_router(pdf_router)
app.include_router(memory_chat_app)
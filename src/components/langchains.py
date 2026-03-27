import os
import faiss
import numpy as np
from openai import AsyncOpenAI
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config.settings import CHUNK_EMBEDDING_MODELS

client = AsyncOpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
)

def pdf_data_chunking(contents: str):
    pdf_splitter = RecursiveCharacterTextSplitter(
        chunk_size=250,
        chunk_overlap=30,
    )
    chunks = pdf_splitter.split_text(contents)
    return chunks

async def content_chunks_to_embedding(pdf_chunks):
    response = await client.embeddings.create(
        model=CHUNK_EMBEDDING_MODELS,
        input=pdf_chunks
    )
    embedding = [item.embedding for item in response.data]
    return embedding

async def user_query_embedding(user_query):
    response = await client.embeddings.create(
        model=CHUNK_EMBEDDING_MODELS,
        input=user_query
    )

    embedding = response.data[0].embedding

    return embedding

# Global store (simple approach)
faiss_index = None
chunk_store = []

def reset_vectorstore():
    global faiss_index, chunk_store
    faiss_index = None
    chunk_store = []

def store_embedding_in_vectorstore(documents):
    global faiss_index, chunk_store

    if not documents:
        raise ValueError("No documents to store")

    embeddings = [doc["embedding"] for doc in documents]
    vectors = np.array(embeddings).astype("float32")

    # Create index first time
    if faiss_index is None:
        dimension = vectors.shape[1]
        faiss_index = faiss.IndexFlatL2(dimension)

    start_idx = len(chunk_store)

    # Add vectors
    faiss_index.add(vectors)

    # Store chunks with mapping
    for i, doc in enumerate(documents):
        chunk_store.append({
            "id": start_idx + i,
            "text": doc["text"],
            "metadata": doc.get("metadata", {})
        })

    print(f"Stored {len(documents)} documents")
    print("FAISS total:", faiss_index.ntotal)
    print("Chunk store:", len(chunk_store))

def search_similar_chunks(query_embedding, k=5):
    global faiss_index, chunk_store

    if faiss_index is None:
        raise ValueError("FAISS index is empty")

    # 👉 Step 1: Query ko सही shape me convert karo
    query_vector = np.array([query_embedding]).astype("float32")

    # 👉 Step 2: FAISS search
    distances, indices = faiss_index.search(query_vector, k)

    # 👉 Step 3: Relevant chunks uthao
    results = []

    for idx in indices[0]:
        if idx < len(chunk_store):  # safety check
            results.append(chunk_store[idx])

    return results

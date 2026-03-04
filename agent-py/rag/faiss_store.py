import os
from typing import List
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings

def load_or_create_vectorstore(index_path: str, docs: List[str]) -> FAISS:
    """Loads FAISS index from disk if present, else creates it from docs and saves."""
    embeddings = OpenAIEmbeddings(model="text-embedding-3-small")

    if os.path.exists(index_path):
        return FAISS.load_local(index_path, embeddings, allow_dangerous_deserialization=True)

    # Create from scratch (docs are plain strings)
    vs = FAISS.from_texts(texts=docs, embedding=embeddings)
    os.makedirs(os.path.dirname(index_path), exist_ok=True)
    vs.save_local(index_path)
    return vs

from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

load_dotenv(override=True)

DB_PATH = Path(__file__).resolve().parent / "vector_db_Fady"
EMBEDDING_MODEL = "text-embedding-3-small"
DEFAULT_K = 6


@lru_cache(maxsize=1)
def _get_vectorstore(db_path: str = str(DB_PATH)) -> Chroma:
    """Load and cache the Chroma vector store."""
    if not Path(db_path).exists():
        raise FileNotFoundError(
            f"Vector database directory not found at '{db_path}'. "
            "Make sure 'vector_db_Fady' exists next to retriever.py."
        )
    embeddings = OpenAIEmbeddings(model=EMBEDDING_MODEL)
    return Chroma(persist_directory=db_path, embedding_function=embeddings)


def fetch_context(question: str, k: int = DEFAULT_K) -> str:
    """Retrieve relevant background context about Fady Saleem for a visitor's question.

    Args:
        question: The visitor's question or search query about Fady's career,
            skills, certifications, or experience.
        k: Number of relevant chunks to retrieve (defaults to 6).

    Returns:
        A formatted string of relevant context chunks with source labels,
        ready to be returned from a tool call or injected into a system prompt.
    """
    if not question or not question.strip():
        return ""

    retriever = _get_vectorstore().as_retriever(search_kwargs={"k": k})
    docs = retriever.invoke(question)

    if not docs:
        return "No relevant context found."

    sections: list[str] = []
    for doc in docs:
        source_label = (
            doc.metadata.get("doc_type")
            or Path(doc.metadata.get("source", "Document")).stem
        )
        content = doc.page_content.strip()
        sections.append(f"[{source_label}]\n{content}")

    return "\n\n".join(sections)

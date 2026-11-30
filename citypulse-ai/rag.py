"""
RAG pipeline: load curated municipal policy documents, chunk them, embed
them, and expose a retriever. Kept deliberately simple -- FAISS is built
once in memory at startup rather than persisted to disk, since the policy
doc set is small and static for this MVP.

Embeddings run locally via sentence-transformers rather than a hosted API.
This is a deliberate pairing with Groq: Groq is an LLM-inference API only
and does not offer an embeddings endpoint, so embeddings need a separate
source. Running them locally means no second API key, no per-call cost,
and no network dependency for this part of the pipeline.
"""

from pathlib import Path

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

POLICY_DOCS_DIR = Path(__file__).parent / "data" / "policies"

# Small (~80MB), fast, good-enough quality for a curated doc set this
# size. Downloaded once from Hugging Face and cached locally on first run.
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"


def build_policy_retriever():
    """Loads every .md file in data/policies, splits it into chunks, and
    returns a retriever backed by an in-memory FAISS index."""
    loader = DirectoryLoader(
        str(POLICY_DOCS_DIR),
        glob="*.md",
        loader_cls=TextLoader,
    )
    documents = loader.load()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=75,
    )
    chunks = splitter.split_documents(documents)

    embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
    vector_store = FAISS.from_documents(chunks, embeddings)

    return vector_store.as_retriever(search_kwargs={"k": 4})

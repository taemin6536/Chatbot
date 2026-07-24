from langchain_core.documents import Document
from src.ingest import chunk_documents


def test_chunk_documents_splits_long_text():
    text = "가나다라마바사 " * 400  # 충분히 긴 텍스트
    docs = [Document(page_content=text, metadata={"source": "croms.docx"})]
    chunks = chunk_documents(docs, chunk_size=200, chunk_overlap=20)
    assert len(chunks) > 1
    assert all(c.page_content.strip() for c in chunks)


def test_chunk_documents_preserves_source_metadata():
    docs = [Document(page_content="짧은 문서", metadata={"source": "vda5050.docx"})]
    chunks = chunk_documents(docs, chunk_size=1000, chunk_overlap=100)
    assert len(chunks) >= 1
    assert all(c.metadata["source"] == "vda5050.docx" for c in chunks)

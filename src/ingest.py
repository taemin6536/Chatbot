from pathlib import Path

from langchain_community.document_loaders import Docx2txtLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter


def load_documents(docs_dir: str):
    """docs_dir 안의 모든 .docx를 로드하고 source=파일명 메타데이터를 붙인다."""
    documents = []
    for path in sorted(Path(docs_dir).glob("*.docx")):
        loaded = Docx2txtLoader(str(path)).load()
        for doc in loaded:
            doc.metadata["source"] = path.name
        documents.extend(loaded)
    return documents


def chunk_documents(documents, chunk_size: int, chunk_overlap: int):
    """LangChain Document 리스트를 청크로 분할한다(메타데이터 유지)."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "。", " ", ""],
    )
    return splitter.split_documents(documents)

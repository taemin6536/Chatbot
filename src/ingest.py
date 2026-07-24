from pathlib import Path

from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.config import load_config
from src.retriever import get_embeddings, get_vectorstore

DOCS_DIR = "data/docs"

# 확장자(소문자) → LangChain 로더 클래스
_LOADERS = {
    ".docx": Docx2txtLoader,
    ".pdf": PyPDFLoader,
    ".md": TextLoader,
    ".txt": TextLoader,
}


def _loader_class(suffix: str):
    """확장자(대소문자 무시)에 해당하는 로더 클래스 또는 None."""
    return _LOADERS.get(suffix.lower())


def load_documents(docs_dir: str):
    """docs_dir 안의 지원 포맷(.docx/.pdf/.md/.txt) 문서를 로드하고
    source=파일명 메타데이터를 붙인다. 지원하지 않는 파일은 건너뛴다."""
    documents = []
    for path in sorted(Path(docs_dir).iterdir()):
        if not path.is_file():
            continue
        loader_cls = _loader_class(path.suffix)
        if loader_cls is None:
            continue
        loader = (
            loader_cls(str(path), encoding="utf-8")
            if loader_cls is TextLoader
            else loader_cls(str(path))
        )
        loaded = loader.load()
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


def ingest(config, docs_dir: str = DOCS_DIR):
    documents = load_documents(docs_dir)
    if not documents:
        raise SystemExit(
            f"'{docs_dir}' 에 지원 문서(.docx/.pdf/.md/.txt)가 없습니다. 문서를 넣고 다시 실행하세요."
        )
    chunks = chunk_documents(documents, config.chunk_size, config.chunk_overlap)

    embeddings = get_embeddings(config)
    vectorstore = get_vectorstore(config, embeddings)
    # 재적재: 기존 컬렉션을 비워 중복/구버전 잔존을 방지
    try:
        vectorstore.delete_collection()
    except Exception:  # noqa: BLE001
        pass
    vectorstore = get_vectorstore(config, embeddings)
    vectorstore.add_documents(chunks)

    print(f"적재 완료: 문서 {len(documents)}개 → 청크 {len(chunks)}개")
    return len(chunks)


if __name__ == "__main__":
    ingest(load_config())

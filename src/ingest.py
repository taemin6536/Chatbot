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


def classify_doc_type(filename: str) -> str:
    """파일명으로 문서 종류를 분류한다.

    VDA5050 공개 표준 문서(VDA5050_EN.md 등)는 'standard', 그 외 CROMS 내부 문서는 'croms'.
    (CROMS_VDA5050_연동규격서... 처럼 'CROMS'로 시작하는 내부 문서는 croms로 분류됨)
    """
    return "standard" if filename.lower().startswith("vda5050") else "croms"


def load_documents(docs_dir: str):
    """docs_dir 안의 지원 포맷(.docx/.pdf/.md/.txt) 문서를 로드하고
    source=파일명 메타데이터를 붙인다. 지원하지 않는 파일은 건너뛴다.

    폴더가 없으면 빈 리스트를 반환하고, 개별 파일 로드에 실패하면(인코딩/손상 등)
    경고만 남기고 그 파일만 건너뛰어 나머지 문서 적재를 이어간다."""
    docs_path = Path(docs_dir)
    if not docs_path.is_dir():
        return []
    documents = []
    for path in sorted(docs_path.iterdir()):
        if not path.is_file():
            continue
        loader_cls = _loader_class(path.suffix)
        if loader_cls is None:
            continue
        loader = (
            loader_cls(str(path), encoding="utf-8-sig")  # BOM 자동 제거 + UTF-8
            if loader_cls is TextLoader
            else loader_cls(str(path))
        )
        try:
            loaded = loader.load()
        except Exception as exc:  # noqa: BLE001
            print(f"경고: '{path.name}' 로드 실패, 건너뜁니다 ({exc})")
            continue
        doc_type = classify_doc_type(path.name)
        for doc in loaded:
            doc.metadata["source"] = path.name
            doc.metadata["doc_type"] = doc_type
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

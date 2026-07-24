import docx  # python-docx (dev 의존성)
from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)

from src.ingest import load_documents, _loader_class


def test_load_documents_reads_docx_with_source(tmp_path):
    d = docx.Document()
    d.add_paragraph("CROMS는 로봇 관제 시스템입니다.")
    fp = tmp_path / "croms_guide.docx"
    d.save(str(fp))

    docs = load_documents(str(tmp_path))

    assert len(docs) == 1
    assert "CROMS" in docs[0].page_content
    assert docs[0].metadata["source"] == "croms_guide.docx"


def test_load_documents_reads_md_with_source(tmp_path):
    (tmp_path / "note.md").write_text(
        "# 제목\nVDA5050 상태 메시지 설명.", encoding="utf-8"
    )
    docs = load_documents(str(tmp_path))
    assert len(docs) == 1
    assert "VDA5050" in docs[0].page_content
    assert docs[0].metadata["source"] == "note.md"


def test_load_documents_skips_unsupported_files(tmp_path):
    (tmp_path / ".gitkeep").write_text("", encoding="utf-8")
    (tmp_path / "data.csv").write_text("a,b", encoding="utf-8")
    assert load_documents(str(tmp_path)) == []


def test_load_documents_empty_dir_returns_empty(tmp_path):
    assert load_documents(str(tmp_path)) == []


def test_loader_class_dispatch():
    assert _loader_class(".docx") is Docx2txtLoader
    assert _loader_class(".PDF") is PyPDFLoader  # 대소문자 무시
    assert _loader_class(".md") is TextLoader
    assert _loader_class(".txt") is TextLoader
    assert _loader_class(".gitkeep") is None
    assert _loader_class(".csv") is None

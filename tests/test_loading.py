import docx  # python-docx (dev 의존성)
from langchain_community.document_loaders import (
    Docx2txtLoader,
    PyPDFLoader,
    TextLoader,
)

from src.ingest import load_documents, _loader_class, classify_doc_type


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


def test_load_documents_skips_unreadable_but_keeps_rest(tmp_path):
    # 인코딩 문제로 로드 실패하는 파일이 있어도 정상 문서는 살아남아야 함
    (tmp_path / "ok.md").write_text("좋은 문서 VDA5050", encoding="utf-8")
    (tmp_path / "bad.txt").write_bytes("한글".encode("cp949"))  # utf-8-sig로 디코드 실패
    docs = load_documents(str(tmp_path))
    assert len(docs) == 1
    assert docs[0].metadata["source"] == "ok.md"


def test_load_documents_empty_dir_returns_empty(tmp_path):
    assert load_documents(str(tmp_path)) == []


def test_load_documents_missing_dir_returns_empty(tmp_path):
    assert load_documents(str(tmp_path / "does_not_exist")) == []


def test_classify_doc_type():
    assert classify_doc_type("VDA5050_EN.md") == "standard"
    assert classify_doc_type("vda5050_en.md") == "standard"
    assert classify_doc_type("CROMS_VDA5050_연동규격서_v1.docx") == "croms"
    assert classify_doc_type("CROMS_매뉴얼_20260510.pdf") == "croms"


def test_load_documents_sets_doc_type(tmp_path):
    (tmp_path / "VDA5050_EN.md").write_text("표준 내용", encoding="utf-8")
    (tmp_path / "CROMS_note.md").write_text("크롬스 내용", encoding="utf-8")
    docs = load_documents(str(tmp_path))
    by = {d.metadata["source"]: d.metadata["doc_type"] for d in docs}
    assert by["VDA5050_EN.md"] == "standard"
    assert by["CROMS_note.md"] == "croms"


def test_loader_class_dispatch():
    assert _loader_class(".docx") is Docx2txtLoader
    assert _loader_class(".PDF") is PyPDFLoader  # 대소문자 무시
    assert _loader_class(".md") is TextLoader
    assert _loader_class(".txt") is TextLoader
    assert _loader_class("") is None  # 확장자 없는 파일(.gitkeep 등)
    assert _loader_class(".csv") is None

import docx  # python-docx (dev 의존성)
from src.ingest import load_documents


def test_load_documents_reads_docx_with_source(tmp_path):
    d = docx.Document()
    d.add_paragraph("CROMS는 로봇 관제 시스템입니다.")
    fp = tmp_path / "croms_guide.docx"
    d.save(str(fp))

    docs = load_documents(str(tmp_path))

    assert len(docs) == 1
    assert "CROMS" in docs[0].page_content
    assert docs[0].metadata["source"] == "croms_guide.docx"


def test_load_documents_empty_dir_returns_empty(tmp_path):
    assert load_documents(str(tmp_path)) == []

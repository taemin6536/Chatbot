from dataclasses import replace

import pytest
from langchain_core.documents import Document

from src.config import load_config
from src.retriever import get_embeddings, get_vectorstore


@pytest.mark.integration
def test_vectorstore_roundtrip():
    """임베딩→저장→검색이 실제 서비스로 왕복되는지 확인 (Ollama+DB 필요)."""
    # 프로덕션 컬렉션(croms_docs) 오염 방지: 전용 테스트 컬렉션을 쓰고 끝나면 정리
    config = replace(load_config(), collection_name="croms_docs_test")
    embeddings = get_embeddings(config)
    vs = get_vectorstore(config, embeddings)
    try:
        vs.add_documents(
            [Document(page_content="CROMS 테스트 문장", metadata={"source": "t.docx"})]
        )
        results = vs.similarity_search("CROMS", k=1)
        assert len(results) >= 1
    finally:
        vs.delete_collection()

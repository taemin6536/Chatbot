"""retrieve()의 계층 검색 로직 단위 테스트 (가짜 벡터스토어 — 서비스 불필요)."""
from types import SimpleNamespace

from langchain_core.documents import Document

from src.retriever import retrieve


class _FakeEmbeddings:
    def __init__(self):
        self.calls = 0

    def embed_query(self, query):
        self.calls += 1
        return [0.1, 0.2, 0.3]


class _FakeVectorStore:
    def __init__(self):
        self.embeddings = _FakeEmbeddings()
        self.searches = []

    def similarity_search_by_vector(self, embedding, k, filter):
        doc_type = filter["doc_type"]["$eq"]
        self.searches.append((doc_type, k))
        return [
            Document(page_content=f"{doc_type}-{i}", metadata={"doc_type": doc_type})
            for i in range(k)
        ]


def test_retrieve_croms_first_and_single_embed():
    cfg = SimpleNamespace(top_k_croms=2, top_k_standard=1)
    vs = _FakeVectorStore()

    docs = retrieve(cfg, "질문", vectorstore=vs)

    # 쿼리는 정확히 한 번만 임베딩되어야 함(이중 임베딩 방지)
    assert vs.embeddings.calls == 1
    # CROMS가 앞, 개수 정확
    assert [d.metadata["doc_type"] for d in docs] == ["croms", "croms", "standard"]
    assert vs.searches == [("croms", 2), ("standard", 1)]


def test_retrieve_skips_zero_k_stratum():
    cfg = SimpleNamespace(top_k_croms=3, top_k_standard=0)
    vs = _FakeVectorStore()

    docs = retrieve(cfg, "질문", vectorstore=vs)

    assert vs.searches == [("croms", 3)]  # standard 스트라텀은 건너뜀
    assert all(d.metadata["doc_type"] == "croms" for d in docs)

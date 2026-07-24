from langchain_ollama import OllamaEmbeddings
from langchain_postgres import PGVector


def get_embeddings(config):
    return OllamaEmbeddings(model=config.embed_model, base_url=config.ollama_base_url)


def get_vectorstore(config, embeddings=None):
    embeddings = embeddings or get_embeddings(config)
    return PGVector(
        embeddings=embeddings,
        collection_name=config.collection_name,
        connection=config.postgres_url,
        use_jsonb=True,
    )


def get_retriever(config, vectorstore=None):
    vs = vectorstore or get_vectorstore(config)
    return vs.as_retriever(search_kwargs={"k": config.top_k})


def _search_by_type(vectorstore, query, doc_type, k):
    """doc_type으로 필터링해 top-k 청크를 가져온다(해당 종류가 없으면 빈 리스트)."""
    if k <= 0:
        return []
    return vectorstore.similarity_search(
        query, k=k, filter={"doc_type": {"$eq": doc_type}}
    )


def retrieve(config, query, vectorstore=None):
    """CROMS 내부문서를 우선(더 많은 슬롯) 확보하고 VDA5050 표준도 함께 가져와 합친다.

    출처별 계층 검색으로, 표준 청크가 CROMS 청크를 검색에서 밀어내는 문제를 방지하고
    비교 답변에 필요한 양쪽 문서를 항상 컨텍스트에 포함한다. CROMS 청크를 앞에 둔다.
    """
    vs = vectorstore or get_vectorstore(config)
    croms = _search_by_type(vs, query, "croms", config.top_k_croms)
    standard = _search_by_type(vs, query, "standard", config.top_k_standard)
    return croms + standard

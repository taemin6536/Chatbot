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


def _search_by_type(vectorstore, embedding, doc_type, k):
    """미리 계산한 임베딩으로 doc_type 필터 top-k 검색(해당 종류가 없으면 빈 리스트)."""
    if k <= 0:
        return []
    return vectorstore.similarity_search_by_vector(
        embedding, k=k, filter={"doc_type": {"$eq": doc_type}}
    )


def retrieve(config, query, vectorstore=None):
    """CROMS 내부문서를 우선(더 많은 슬롯) 확보하고 VDA5050 표준도 함께 가져와 합친다.

    출처별 계층 검색으로, 표준 청크가 CROMS 청크를 검색에서 밀어내는 문제를 방지하고
    비교 답변에 필요한 양쪽 문서를 항상 컨텍스트에 포함한다. CROMS 청크를 앞에 둔다.
    쿼리는 한 번만 임베딩해 두 번의 필터 검색에 재사용한다(임베딩 호출 절감).
    """
    vs = vectorstore or get_vectorstore(config)
    embedding = vs.embeddings.embed_query(query)
    croms = _search_by_type(vs, embedding, "croms", config.top_k_croms)
    standard = _search_by_type(vs, embedding, "standard", config.top_k_standard)
    return croms + standard

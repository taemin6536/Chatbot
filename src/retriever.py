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

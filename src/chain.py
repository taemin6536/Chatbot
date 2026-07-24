from langchain_core.output_parsers import StrOutputParser
from langchain_ollama import ChatOllama

from src.prompts import RAG_PROMPT


def get_llm(config):
    return ChatOllama(
        model=config.llm_model,
        base_url=config.ollama_base_url,
        temperature=0.1,
    )


def build_answer_chain(config, llm=None):
    """{"context","question"}를 받아 답변 문자열을 (스트리밍 가능하게) 내는 체인."""
    llm = llm or get_llm(config)
    return RAG_PROMPT | llm | StrOutputParser()

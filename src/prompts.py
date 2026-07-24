from langchain_core.prompts import ChatPromptTemplate

SYSTEM_PROMPT = """당신은 CROMS 사용설명 가이드와 VDA5050 연동규격서 내용을 안내하는 도우미입니다.
아래 <문서> 태그 안의 발췌 내용만을 근거로 한국어로 답하세요.

규칙:
- 문서에 근거가 없으면 반드시 "문서에서 찾을 수 없습니다."라고만 답하고 추측하지 마세요.
- 문서 내용에 충실하게, 간결하고 정확하게 작성하세요.
- 답변 마지막 줄에 "출처: <문서명>" 형식으로 근거 문서를 표기하세요.
"""

RAG_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", "<문서>\n{context}\n</문서>\n\n질문: {question}"),
    ]
)


def format_docs(docs) -> str:
    """검색된 청크들을 번호+출처와 함께 하나의 문자열로 합친다."""
    blocks = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source", "알 수 없음")
        blocks.append(f"[{i}] (출처: {source})\n{doc.page_content}")
    return "\n\n".join(blocks)

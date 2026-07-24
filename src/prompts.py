from langchain_core.prompts import ChatPromptTemplate

SYSTEM_PROMPT = """당신은 CROMS 로봇 연동 문서와 VDA5050 표준 문서를 안내하는 도우미입니다.
아래 <문서> 안의 발췌만 근거로 한국어로 답하세요. 발췌에 없는 내용은 절대 지어내지 마세요.
각 발췌 앞에는 [CROMS 내부문서] 또는 [VDA5050 표준] 표시가 있습니다.

답변 규칙:
1. CROMS 내부문서를 우선 기준으로 삼으세요. CROMS가 실제 구현 규격이고, VDA5050은 참고 표준입니다.
2. 두 종류 문서에 관련 내용이 모두 있으면, CROMS 기준으로 설명한 뒤 VDA5050 표준과의 차이점을 비교해 짚어주세요.
3. 관련 발췌가 하나라도 있으면 그것으로 답하세요. 관련 내용이 전혀 없을 때만 정확히 "문서에서 찾을 수 없습니다." 한 줄로만 답하세요. 답변과 이 문구를 절대 함께 쓰지 마세요.
4. 답변 마지막 줄에 실제로 사용한 출처만 "출처: <문서명>" 형식으로 표기하세요.
"""

RAG_PROMPT = ChatPromptTemplate.from_messages(
    [
        ("system", SYSTEM_PROMPT),
        ("human", "<문서>\n{context}\n</문서>\n\n질문: {question}"),
    ]
)

_DOC_TYPE_LABEL = {"croms": "CROMS 내부문서", "standard": "VDA5050 표준"}


def format_docs(docs) -> str:
    """검색된 청크들을 번호+문서종류+출처와 함께 하나의 문자열로 합친다."""
    blocks = []
    for i, doc in enumerate(docs, 1):
        source = doc.metadata.get("source", "알 수 없음")
        label = _DOC_TYPE_LABEL.get(doc.metadata.get("doc_type"), "문서")
        blocks.append(f"[{i}] [{label}] (출처: {source})\n{doc.page_content}")
    return "\n\n".join(blocks)

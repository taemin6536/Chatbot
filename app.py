import streamlit as st

from src.config import load_config
from src.retriever import get_vectorstore, retrieve
from src.chain import build_answer_chain
from src.prompts import format_docs
from src.health import check_ollama, check_db, missing_models

st.set_page_config(page_title="CROMS RAG 챗봇", page_icon="🤖")
st.title("CROMS / VDA5050 문서 챗봇")

config = load_config()


@st.cache_resource
def _vectorstore():
    return get_vectorstore(config)


@st.cache_resource
def _chain():
    return build_answer_chain(config)


# --- 상태 점검 ---
ok_db, db_err = check_db(config)
ok_ollama, ollama_info = check_ollama(config)
if not ok_db:
    st.error(f"DB에 연결할 수 없습니다. 먼저 `docker compose up -d` 를 실행하세요.\n\n{db_err}")
    st.stop()
if not ok_ollama:
    st.error(f"Ollama에 연결할 수 없습니다. Ollama를 실행하세요.\n\n{ollama_info}")
    st.stop()
# 태그를 명시한 모델은 정확히, 생략한 모델은 :latest까지 허용해서 설치 여부 판정
missing = missing_models([config.llm_model, config.embed_model], ollama_info)
if missing:
    st.warning(
        f"필요한 모델이 안 보입니다: {missing}. "
        f"`ollama pull {config.llm_model}` / `ollama pull {config.embed_model}` 를 실행하세요. "
        f"(설치됨: {ollama_info})"
    )

# --- 대화 히스토리 ---
if "messages" not in st.session_state:
    st.session_state.messages = []
for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

# --- 입력 처리 ---
if prompt := st.chat_input("문서에 대해 질문하세요"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        docs = retrieve(config, prompt, _vectorstore())
        if not docs:
            answer = "문서에서 찾을 수 없습니다. (적재된 문서가 없다면 `python -m src.ingest` 를 먼저 실행하세요.)"
            st.markdown(answer)
        else:
            context = format_docs(docs)
            answer = st.write_stream(
                _chain().stream({"context": context, "question": prompt})
            )
            labels = {"croms": "CROMS 내부문서", "standard": "VDA5050 표준"}
            with st.expander("참고한 문서"):
                for i, d in enumerate(docs, 1):
                    tag = labels.get(d.metadata.get("doc_type"), "문서")
                    st.markdown(f"**[{i}] [{tag}] {d.metadata.get('source', '?')}**")
                    st.caption(d.page_content[:500])
    st.session_state.messages.append({"role": "assistant", "content": answer})

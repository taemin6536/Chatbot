# CROMS RAG 챗봇 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.
> 관련 스킬: @superpowers:test-driven-development (순수 로직 태스크), @superpowers:systematic-debugging (연동 오류 발생 시).

**Goal:** CROMS 가이드·VDA5050 규격서(.docx)에 대해 문서 근거 기반으로 답하는 완전 로컬/오프라인 RAG 챗봇을 만든다.

**Architecture:** Streamlit UI → (질문 임베딩 → pgvector 유사검색 top-k → 프롬프트 + Qwen2.5) → 스트리밍 답변 + 출처. 적재는 별도 배치(`python -m src.ingest`)로 docx→청킹→bge-m3 임베딩→pgvector 저장. 순수 로직(config/청킹/프롬프트)은 TDD, 외부 연동(임베딩/DB/LLM/UI)은 스모크·수동 검증.

**Tech Stack:** Python, LangChain 0.3.x(`langchain-ollama`, `langchain-postgres`, `langchain-community`, `langchain-text-splitters`), Ollama(Qwen2.5 7B + bge-m3), PostgreSQL+pgvector(Docker), Streamlit, pytest.

**참조 스펙:** `docs/superpowers/specs/2026-07-23-croms-rag-chatbot-design.md`

---

## 파일 구조 (File Structure)

| 파일 | 책임 | 테스트 방식 |
|---|---|---|
| `docker-compose.yml` | pgvector Postgres 정의 | 수동(기동 확인) |
| `requirements.txt` | 의존성 고정 | — |
| `.env.example` / `.env` | 설정 템플릿 / 실제값 | — |
| `pytest.ini` | 테스트 마커·기본옵션 | — |
| `src/config.py` | 환경변수 → `Config` 로딩 | 단위(TDD) |
| `src/ingest.py` | `load_documents`, `chunk_documents`, `ingest` | 단위(순수 로직) + 통합(적재) |
| `src/prompts.py` | 시스템/RAG 프롬프트, `format_docs` | 단위(TDD) |
| `src/health.py` | `to_psycopg_dsn`, `check_ollama`, `check_db` | 단위(dsn) + 수동 |
| `src/retriever.py` | 임베딩/벡터스토어/retriever 생성 | 통합(스모크) |
| `src/chain.py` | `get_llm`, `build_answer_chain` | 통합(스모크) |
| `app.py` | Streamlit 채팅 UI(진입점) | 수동(체크리스트) |
| `README.md` | 설치·실행 순서 | — |
| `tests/*` | 위 단위/통합 테스트 | — |

**원칙:** 파일당 책임 하나. 외부 서비스에 의존하지 않는 순수 함수(설정 파싱, 청킹, 프롬프트 포매팅, DSN 변환)를 분리해 단위 테스트로 덮고, 서비스 의존 코드는 얇게 유지한다.

---

## Task 1: 프로젝트 스캐폴딩 & 인프라

목표: 폴더/의존성/설정 파일을 만들고 Docker Postgres + Ollama 모델을 준비한다. (설정 태스크라 TDD 아님)

> 참고: 이 저장소는 이미 `git init` 완료 상태이며 `.gitignore`와 `data/docs/`(+ `.gitkeep`)도 존재한다. 아래 커밋 스텝들이 그대로 동작한다. (처음부터 새로 시작하는 경우엔 `git init` → `.gitignore` 생성 → `data/docs/` 폴더 생성을 먼저 하면 된다.)

**Files:**
- Create: `docker-compose.yml`, `requirements.txt`, `.env.example`, `pytest.ini`
- Create: `src/__init__.py`, `tests/__init__.py`

- [ ] **Step 1: `docker-compose.yml` 작성**

```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    container_name: croms-pgvector
    environment:
      POSTGRES_USER: croms
      POSTGRES_PASSWORD: croms
      POSTGRES_DB: croms
    ports:
      - "5432:5432"
    volumes:
      - pgdata:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U croms"]
      interval: 5s
      timeout: 5s
      retries: 5

volumes:
  pgdata:
```

- [ ] **Step 2: `requirements.txt` 작성**

```
langchain>=0.3,<0.4
langchain-community>=0.3,<0.4
langchain-ollama>=0.2,<0.4
langchain-postgres>=0.0.12
langchain-text-splitters>=0.3,<0.4
psycopg[binary]>=3.1
docx2txt>=0.8
streamlit>=1.30
python-dotenv>=1.0
# --- dev ---
pytest>=8.0
python-docx>=1.1
```

> 참고: `python-docx`는 테스트에서 임시 .docx 픽스처를 만들기 위한 개발 의존성이다(런타임 로딩은 `docx2txt` 사용).

- [ ] **Step 3: `.env.example` 작성**

```
POSTGRES_URL=postgresql+psycopg://croms:croms@localhost:5432/croms
OLLAMA_BASE_URL=http://localhost:11434
LLM_MODEL=qwen2.5:7b
EMBED_MODEL=bge-m3
COLLECTION_NAME=croms_docs
CHUNK_SIZE=1000
CHUNK_OVERLAP=150
TOP_K=5
```

- [ ] **Step 4: `pytest.ini` 작성 (통합 테스트는 기본 제외)**

```ini
[pytest]
markers =
    integration: Postgres+Ollama 실행 필요 (기본 제외)
addopts = -m "not integration"
testpaths = tests
```

- [ ] **Step 5: 빈 패키지 파일 생성**

`src/__init__.py`, `tests/__init__.py` 를 빈 파일로 생성.

- [ ] **Step 6: Python 가상환경 + 의존성 설치**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Expected: 오류 없이 설치 완료.

- [ ] **Step 7: `.env` 생성 (`.env.example` 복사)**

```powershell
Copy-Item .env.example .env
```

- [ ] **Step 8: Docker Postgres 기동**

```powershell
docker compose up -d
docker compose ps
```
Expected: `croms-pgvector` 컨테이너가 `healthy` 상태.

- [ ] **Step 9: Ollama 모델 준비 (네이티브 설치 전제)**

```powershell
ollama pull qwen2.5:7b
ollama pull bge-m3
ollama list
```
Expected: `qwen2.5:7b`, `bge-m3` 두 모델이 목록에 보임.
> 주의(스펙 §3): 여기서 받은 태그와 `.env`의 `LLM_MODEL`이 **정확히 동일**해야 오프라인에서 동작한다.

- [ ] **Step 10: 커밋**

```bash
git add docker-compose.yml requirements.txt .env.example pytest.ini src/__init__.py tests/__init__.py
git commit -m "chore: scaffold project, infra, and deps"
```

---

## Task 2: `src/config.py` — 설정 로딩 (TDD)

**Files:**
- Create: `src/config.py`
- Test: `tests/test_config.py`

- [ ] **Step 1: 실패하는 테스트 작성** — `tests/test_config.py`

```python
from src.config import load_config

ENV_KEYS = [
    "POSTGRES_URL", "OLLAMA_BASE_URL", "LLM_MODEL", "EMBED_MODEL",
    "COLLECTION_NAME", "CHUNK_SIZE", "CHUNK_OVERLAP", "TOP_K",
]


def test_load_config_defaults(monkeypatch):
    for k in ENV_KEYS:
        monkeypatch.delenv(k, raising=False)
    cfg = load_config(load_env=False)
    assert cfg.llm_model == "qwen2.5:7b"
    assert cfg.embed_model == "bge-m3"
    assert cfg.chunk_size == 1000
    assert cfg.chunk_overlap == 150
    assert cfg.top_k == 5


def test_load_config_env_override(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "qwen2.5:3b")
    monkeypatch.setenv("TOP_K", "8")
    cfg = load_config(load_env=False)
    assert cfg.llm_model == "qwen2.5:3b"
    assert cfg.top_k == 8  # 문자열이 int로 파싱되어야 함
```

- [ ] **Step 2: 실패 확인**

Run: `pytest tests/test_config.py -v`
Expected: FAIL (`ModuleNotFoundError: src.config` 또는 `load_config` 없음)

- [ ] **Step 3: 최소 구현** — `src/config.py`

```python
import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Config:
    postgres_url: str
    ollama_base_url: str
    llm_model: str
    embed_model: str
    collection_name: str
    chunk_size: int
    chunk_overlap: int
    top_k: int


def load_config(load_env: bool = True) -> Config:
    """환경변수에서 설정을 로딩한다. 테스트에서는 load_env=False로 .env 무시."""
    if load_env:
        load_dotenv(override=False)
    return Config(
        postgres_url=os.getenv(
            "POSTGRES_URL",
            "postgresql+psycopg://croms:croms@localhost:5432/croms",
        ),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"),
        llm_model=os.getenv("LLM_MODEL", "qwen2.5:7b"),
        embed_model=os.getenv("EMBED_MODEL", "bge-m3"),
        collection_name=os.getenv("COLLECTION_NAME", "croms_docs"),
        chunk_size=int(os.getenv("CHUNK_SIZE", "1000")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "150")),
        top_k=int(os.getenv("TOP_K", "5")),
    )
```

- [ ] **Step 4: 통과 확인**

Run: `pytest tests/test_config.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: 커밋**

```bash
git add src/config.py tests/test_config.py
git commit -m "feat: add config loader"
```

---

## Task 3: `src/ingest.py` — 청킹 (TDD)

`chunk_documents`는 외부 서비스 없이 동작하는 순수 함수라 TDD로 덮는다.

**Files:**
- Create: `src/ingest.py` (이 태스크에선 `chunk_documents`만)
- Test: `tests/test_chunking.py`

- [ ] **Step 1: 실패하는 테스트 작성** — `tests/test_chunking.py`

```python
from langchain_core.documents import Document
from src.ingest import chunk_documents


def test_chunk_documents_splits_long_text():
    text = "가나다라마바사 " * 400  # 충분히 긴 텍스트
    docs = [Document(page_content=text, metadata={"source": "croms.docx"})]
    chunks = chunk_documents(docs, chunk_size=200, chunk_overlap=20)
    assert len(chunks) > 1
    assert all(c.page_content.strip() for c in chunks)


def test_chunk_documents_preserves_source_metadata():
    docs = [Document(page_content="짧은 문서", metadata={"source": "vda5050.docx"})]
    chunks = chunk_documents(docs, chunk_size=1000, chunk_overlap=100)
    assert len(chunks) >= 1
    assert all(c.metadata["source"] == "vda5050.docx" for c in chunks)
```

- [ ] **Step 2: 실패 확인**

Run: `pytest tests/test_chunking.py -v`
Expected: FAIL (`chunk_documents` 없음)

- [ ] **Step 3: 최소 구현** — `src/ingest.py`

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_documents(documents, chunk_size, chunk_overlap):
    """LangChain Document 리스트를 청크로 분할한다(메타데이터 유지)."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "。", " ", ""],
    )
    return splitter.split_documents(documents)
```

- [ ] **Step 4: 통과 확인**

Run: `pytest tests/test_chunking.py -v`
Expected: PASS

- [ ] **Step 5: 커밋**

```bash
git add src/ingest.py tests/test_chunking.py
git commit -m "feat: add document chunking"
```

---

## Task 4: `src/ingest.py` — 문서 로딩 (TDD)

`.docx`를 읽어 `source` 메타데이터를 붙이는 `load_documents`. 임시 .docx 픽스처로 테스트.

**Files:**
- Modify: `src/ingest.py` (`load_documents` 추가)
- Test: `tests/test_loading.py`

- [ ] **Step 1: 실패하는 테스트 작성** — `tests/test_loading.py`

```python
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
```

- [ ] **Step 2: 실패 확인**

Run: `pytest tests/test_loading.py -v`
Expected: FAIL (`load_documents` 없음)

- [ ] **Step 3: 최소 구현** — `src/ingest.py`에 추가

```python
from pathlib import Path
from langchain_community.document_loaders import Docx2txtLoader


def load_documents(docs_dir):
    """docs_dir 안의 모든 .docx를 로드하고 source=파일명 메타데이터를 붙인다."""
    documents = []
    for path in sorted(Path(docs_dir).glob("*.docx")):
        loaded = Docx2txtLoader(str(path)).load()
        for doc in loaded:
            doc.metadata["source"] = path.name
        documents.extend(loaded)
    return documents
```

- [ ] **Step 4: 통과 확인**

Run: `pytest tests/test_loading.py -v`
Expected: PASS

- [ ] **Step 5: 커밋**

```bash
git add src/ingest.py tests/test_loading.py
git commit -m "feat: add docx loading with source metadata"
```

---

## Task 5: `src/prompts.py` — 프롬프트 & format_docs (TDD)

**Files:**
- Create: `src/prompts.py`
- Test: `tests/test_prompts.py`

- [ ] **Step 1: 실패하는 테스트 작성** — `tests/test_prompts.py`

```python
from langchain_core.documents import Document
from src.prompts import format_docs, RAG_PROMPT, SYSTEM_PROMPT


def test_format_docs_includes_source_and_content():
    docs = [Document(page_content="본문A", metadata={"source": "croms.docx"})]
    out = format_docs(docs)
    assert "croms.docx" in out
    assert "본문A" in out


def test_format_docs_handles_missing_source():
    docs = [Document(page_content="본문B", metadata={})]
    out = format_docs(docs)
    assert "알 수 없음" in out


def test_system_prompt_enforces_grounding():
    # 환각 방지 문구가 시스템 프롬프트에 반드시 포함
    assert "찾을 수 없습니다" in SYSTEM_PROMPT


def test_rag_prompt_has_required_variables():
    assert set(RAG_PROMPT.input_variables) == {"context", "question"}
```

- [ ] **Step 2: 실패 확인**

Run: `pytest tests/test_prompts.py -v`
Expected: FAIL (`src.prompts` 없음)

- [ ] **Step 3: 최소 구현** — `src/prompts.py`

```python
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
```

- [ ] **Step 4: 통과 확인**

Run: `pytest tests/test_prompts.py -v`
Expected: PASS (4 passed)

- [ ] **Step 5: 커밋**

```bash
git add src/prompts.py tests/test_prompts.py
git commit -m "feat: add RAG prompt and doc formatting"
```

---

## Task 6: `src/health.py` — 상태 점검 (DSN 변환 TDD + 연동 점검)

**Files:**
- Create: `src/health.py`
- Test: `tests/test_health.py`

- [ ] **Step 1: 실패하는 테스트 작성** — `tests/test_health.py`

```python
from src.health import to_psycopg_dsn


def test_to_psycopg_dsn_strips_sqlalchemy_driver():
    url = "postgresql+psycopg://croms:croms@localhost:5432/croms"
    assert to_psycopg_dsn(url) == "postgresql://croms:croms@localhost:5432/croms"


def test_to_psycopg_dsn_passthrough_when_plain():
    url = "postgresql://u:p@host:5432/db"
    assert to_psycopg_dsn(url) == url
```

- [ ] **Step 2: 실패 확인**

Run: `pytest tests/test_health.py -v`
Expected: FAIL (`src.health` 없음)

- [ ] **Step 3: 최소 구현** — `src/health.py`

```python
import json
import urllib.request

import psycopg


def to_psycopg_dsn(postgres_url: str) -> str:
    """SQLAlchemy식 URL(postgresql+psycopg://)을 psycopg가 받는 형식으로 변환."""
    return postgres_url.replace("+psycopg", "", 1)


def check_ollama(config):
    """(ok, 설치된 모델명 리스트 또는 에러메시지) 반환."""
    try:
        with urllib.request.urlopen(
            f"{config.ollama_base_url}/api/tags", timeout=3
        ) as resp:
            data = json.loads(resp.read())
        names = [m.get("name", "") for m in data.get("models", [])]
        return True, names
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


def check_db(config):
    """(ok, None 또는 에러메시지) 반환."""
    try:
        with psycopg.connect(to_psycopg_dsn(config.postgres_url), connect_timeout=3):
            return True, None
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)
```

- [ ] **Step 4: 통과 확인**

Run: `pytest tests/test_health.py -v`
Expected: PASS (2 passed)

- [ ] **Step 5: 커밋**

```bash
git add src/health.py tests/test_health.py
git commit -m "feat: add health checks and dsn conversion"
```

---

## Task 7: `src/retriever.py` — 임베딩/벡터스토어/retriever (통합 스모크)

외부 서비스(Ollama+DB) 필요. 통합 테스트는 `integration` 마커로 표시(기본 제외).

**Files:**
- Create: `src/retriever.py`
- Test: `tests/test_retriever_integration.py`

- [ ] **Step 1: 구현** — `src/retriever.py`

```python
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
```

- [ ] **Step 2: 통합 스모크 테스트 작성** — `tests/test_retriever_integration.py`

```python
import pytest
from langchain_core.documents import Document

from src.config import load_config
from src.retriever import get_embeddings, get_vectorstore


@pytest.mark.integration
def test_vectorstore_roundtrip():
    """임베딩→저장→검색이 실제 서비스로 왕복되는지 확인 (Ollama+DB 필요)."""
    config = load_config()
    embeddings = get_embeddings(config)
    vs = get_vectorstore(config, embeddings)
    vs.add_documents(
        [Document(page_content="CROMS 테스트 문장", metadata={"source": "t.docx"})]
    )
    results = vs.similarity_search("CROMS", k=1)
    assert len(results) >= 1
```

- [ ] **Step 3: (서비스 실행 상태에서) 통합 테스트 실행**

Run: `pytest tests/test_retriever_integration.py -m integration -v`
Expected: PASS (Docker Postgres + Ollama가 떠 있어야 함)
> 서비스가 없으면 이 단계는 건너뛰고, Ollama/DB 기동 후 재실행.

- [ ] **Step 4: 커밋**

```bash
git add src/retriever.py tests/test_retriever_integration.py
git commit -m "feat: add embeddings, vectorstore, retriever"
```

---

## Task 8: `src/ingest.py` — 적재 오케스트레이션 (통합)

로드→청킹→임베딩→저장 파이프라인 완성. 재적재 시 기존 컬렉션을 비운다.

**Files:**
- Modify: `src/ingest.py` (`ingest` + `__main__` 추가)

- [ ] **Step 1: 구현** — `src/ingest.py`에 추가

```python
from src.config import load_config
from src.retriever import get_embeddings, get_vectorstore

DOCS_DIR = "data/docs"


def ingest(config, docs_dir: str = DOCS_DIR):
    documents = load_documents(docs_dir)
    if not documents:
        raise SystemExit(f"'{docs_dir}' 에 .docx 파일이 없습니다. 문서를 넣고 다시 실행하세요.")
    chunks = chunk_documents(documents, config.chunk_size, config.chunk_overlap)

    embeddings = get_embeddings(config)
    vectorstore = get_vectorstore(config, embeddings)
    # 재적재: 기존 컬렉션을 비워 중복/구버전 잔존을 방지
    try:
        vectorstore.delete_collection()
    except Exception:  # noqa: BLE001
        pass
    vectorstore = get_vectorstore(config, embeddings)
    vectorstore.add_documents(chunks)

    print(f"적재 완료: 문서 {len(documents)}개 → 청크 {len(chunks)}개")
    return len(chunks)


if __name__ == "__main__":
    ingest(load_config())
```

> 파일 상단 import는 Task 3/4에서 추가한 것과 합쳐 정리한다(중복 import 없게).

- [ ] **Step 2: 실제 문서로 적재 실행**

`data/docs/`에 CROMS·VDA5050 `.docx`를 넣고:
```powershell
python -m src.ingest
```
Expected: `적재 완료: 문서 2개 → 청크 N개` 출력.

- [ ] **Step 3: 저장 검증 (벡터 개수 확인)**

```powershell
docker exec -it croms-pgvector psql -U croms -d croms -c "SELECT count(*) FROM langchain_pg_embedding;"
```
Expected: count가 청크 수 N과 일치.

- [ ] **Step 4: 커밋**

```bash
git add src/ingest.py
git commit -m "feat: complete ingestion pipeline"
```

---

## Task 9: `src/chain.py` — RAG 답변 체인 (통합 스모크)

**Files:**
- Create: `src/chain.py`
- Test: `tests/test_chain_integration.py`

- [ ] **Step 1: 구현** — `src/chain.py`

```python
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
```

> 검색(retriever)과 답변(chain)을 분리한 이유: UI에서 검색된 청크를 **출처 표시**에 재사용하기 위함. app.py가 retriever로 청크를 얻어 `format_docs`로 context를 만들고, 그 context를 이 체인에 넘긴다.

- [ ] **Step 2: 통합 스모크 테스트 작성** — `tests/test_chain_integration.py`

```python
import pytest
from src.config import load_config
from src.chain import build_answer_chain


@pytest.mark.integration
def test_answer_chain_runs():
    """LLM이 실제로 답변 문자열을 반환하는지 (Ollama 필요)."""
    config = load_config()
    chain = build_answer_chain(config)
    out = chain.invoke(
        {"context": "[1] (출처: t.docx)\nCROMS는 로봇 관제 시스템이다.", "question": "CROMS가 뭐야?"}
    )
    assert isinstance(out, str) and len(out) > 0
```

- [ ] **Step 3: (Ollama 실행 상태에서) 통합 테스트 실행**

Run: `pytest tests/test_chain_integration.py -m integration -v`
Expected: PASS

- [ ] **Step 4: 커밋**

```bash
git add src/chain.py tests/test_chain_integration.py
git commit -m "feat: add RAG answer chain"
```

---

## Task 10: `app.py` — Streamlit 채팅 UI (수동 검증)

**Files:**
- Create: `app.py`

- [ ] **Step 1: 구현** — `app.py`

```python
import streamlit as st

from src.config import load_config
from src.retriever import get_retriever
from src.chain import build_answer_chain
from src.prompts import format_docs
from src.health import check_ollama, check_db

st.set_page_config(page_title="CROMS RAG 챗봇", page_icon="🤖")
st.title("CROMS / VDA5050 문서 챗봇")

config = load_config()


@st.cache_resource
def _retriever():
    return get_retriever(config)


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
# Ollama는 태그를 붙여 보고하므로(bge-m3 → bge-m3:latest) 태그 앞부분으로 비교
installed = {name.split(":")[0] for name in ollama_info}
missing = {config.llm_model.split(":")[0], config.embed_model.split(":")[0]} - installed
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
        docs = _retriever().invoke(prompt)
        if not docs:
            answer = "문서에서 찾을 수 없습니다. (적재된 문서가 없다면 `python -m src.ingest` 를 먼저 실행하세요.)"
            st.markdown(answer)
        else:
            context = format_docs(docs)
            answer = st.write_stream(
                _chain().stream({"context": context, "question": prompt})
            )
            with st.expander("참고한 문서"):
                for i, d in enumerate(docs, 1):
                    st.markdown(f"**[{i}] {d.metadata.get('source', '?')}**")
                    st.caption(d.page_content[:500])
    st.session_state.messages.append({"role": "assistant", "content": answer})
```

- [ ] **Step 2: 실행**

```powershell
streamlit run app.py
```
Expected: 브라우저에 채팅 화면이 열림.

- [ ] **Step 3: 수동 검증 체크리스트**

- [ ] DB/Ollama가 꺼져 있으면 친절한 에러가 뜨는가
- [ ] 문서에 있는 내용 질문 → 근거 기반 답변 + "참고한 문서" 출처가 뜨는가
- [ ] 답변이 **스트리밍**으로 한 글자씩 나오는가
- [ ] 문서와 무관한 질문 → "문서에서 찾을 수 없습니다" 류로 답하는가(환각 억제)
- [ ] 이어서 다른 질문을 해도 히스토리가 유지되는가

- [ ] **Step 4: 커밋**

```bash
git add app.py
git commit -m "feat: add streamlit chat UI"
```

---

## Task 11: README & 최종 정리

**Files:**
- Create: `README.md`

- [ ] **Step 1: `README.md` 작성** — 설치·실행 순서를 담는다

````markdown
# CROMS RAG 챗봇

CROMS 가이드 / VDA5050 규격서(.docx)에 대해 문서 근거로 답하는 로컬 RAG 챗봇.

## 사전 준비
- Python 3.10+
- Docker Desktop
- [Ollama](https://ollama.com) (네이티브 설치, NVIDIA GPU 권장)

## 설치
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env

docker compose up -d          # Postgres + pgvector
ollama pull qwen2.5:7b
ollama pull bge-m3
```

## 문서 적재
`data/docs/` 에 .docx 파일을 넣고:
```powershell
python -m src.ingest
```

## 실행
```powershell
streamlit run app.py
```

## 테스트
```powershell
pytest                          # 단위 테스트
pytest -m integration           # 통합(서비스 필요)
```
````

- [ ] **Step 2: 전체 단위 테스트 최종 확인**

Run: `pytest`
Expected: 모든 단위 테스트 PASS.

- [ ] **Step 3: 커밋**

```bash
git add README.md
git commit -m "docs: add README with setup and run instructions"
```

---

## 완료 기준 (Definition of Done)

- [ ] `pytest` (단위) 전부 통과
- [ ] `docker compose up -d` 로 Postgres 기동, `python -m src.ingest` 로 실제 문서 적재 성공(벡터 수 확인)
- [ ] `streamlit run app.py` 에서 문서 기반 답변 + 출처 표시 + 스트리밍 동작
- [ ] 문서에 없는 질문에 "찾을 수 없습니다"로 답(환각 억제) 확인
- [ ] README대로 처음부터 재현 가능

## 튜닝 여지 (구현 후)

- `CHUNK_SIZE`/`CHUNK_OVERLAP`/`TOP_K`를 실제 문서로 조정
- 표가 중요하면 `Docx2txtLoader` → `UnstructuredWordDocumentLoader` 교체
- 답변 품질 부족 시 `qwen2.5:7b` → 더 큰 모델, 또는 프롬프트 보강
- (후속) 후속질문 맥락 반영 retriever, 유사도 임계값 필터

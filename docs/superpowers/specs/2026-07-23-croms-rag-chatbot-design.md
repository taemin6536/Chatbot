# CROMS RAG 챗봇 — 설계 문서

- **작성일:** 2026-07-23
- **작성자:** kai2@clobot.co.kr
- **상태:** 설계 승인 완료 (구현 계획 대기)

## 1. 목적 (Purpose)

CROMS 사용설명 가이드와 VDA5050 연동규격서(둘 다 `.docx`) 내용에 대해
자연어로 질문하면, 문서 근거에 기반해 답변하는 **로컬 완전 오프라인 RAG 챗봇**을 만든다.

핵심 요구사항:
- **완전 로컬/오프라인** — 내부 규격서가 외부(클라우드 API)로 전송되지 않아야 함 (보안)
- **무료** — 유료 API 없이 오픈소스/로컬 모델만 사용
- **환각(hallucination) 억제** — 문서에 없는 내용은 지어내지 말고 "찾을 수 없음"이라고 답할 것
- 학습 목적 겸용 — RAG 파이프라인과 LangChain을 정석대로 이해하며 구축

## 2. 기술 스택 (Tech Stack)

| 구성요소 | 선택 | 비고 |
|---|---|---|
| 언어 | Python | |
| 프레임워크 | **LangChain 0.3.x** | 최신 분할 패키지 구조로 통일 |
| 답변 생성 LLM | **Ollama + Qwen2.5 7B** | NVIDIA GPU 활용, 한국어 품질 양호 |
| 임베딩 | **bge-m3** (Ollama 경유) | 로컬, 한/영 모두 강함 (1024 차원) |
| 벡터 DB | **PostgreSQL + pgvector** | Docker (`pgvector/pgvector:pg16`) |
| 문서 형식 | **Word (.docx)** 2종 | CROMS 가이드, VDA5050 규격서 |
| UI | **Streamlit** 채팅 화면 | 스트리밍 출력 |

의존 패키지: `langchain`, `langchain-community`, `langchain-ollama`,
`langchain-postgres`, `langchain-text-splitters`, `docx2txt`, `psycopg`, `streamlit`, `python-dotenv`

## 3. 인프라 구성 (Infrastructure)

전부 로컬 Windows PC에서 동작:

```
┌─────────────────────────────────────────────────┐
│  Windows PC (전부 로컬 / 오프라인)                 │
│                                                   │
│  [Streamlit 채팅 UI]  ←사용자                      │
│         │                                         │
│         ▼                                         │
│  [LangChain RAG 체인]                             │
│      │            │                               │
│      ▼            ▼                               │
│  [Ollama]     [PostgreSQL + pgvector]             │
│  (네이티브)     (Docker)                           │
│  Qwen2.5 7B                                        │
│  bge-m3                                            │
└─────────────────────────────────────────────────┘
```

- **PostgreSQL + pgvector: Docker로 실행** (`pgvector/pgvector:pg16` 이미지 → DB + 벡터 확장 한 번에).
  `docker-compose.yml`로 관리.
- **Ollama: Windows 네이티브 설치** — Docker로 GPU를 물리려면 WSL2 + nvidia-container-toolkit 세팅이
  번거로우므로, GPU를 자동으로 잡는 네이티브 설치를 사용한다. 모델은 `ollama pull qwen2.5:7b`,
  `ollama pull bge-m3`로 받는다.
  (주의: pull 태그와 `LLM_MODEL` 설정값은 **정확히 동일한 태그**여야 한다. `qwen2.5`(=`:latest`)와
  `qwen2.5:7b`는 Ollama에서 별개 태그이며, 오프라인 환경에서 미설치 태그를 요청하면 네트워크 pull을 시도해 실패한다.)

## 4. 폴더 구조 (Project Structure)

```
croms-chatbot/
├── docker-compose.yml       # pgvector Postgres 정의
├── .env                     # 실제 설정 (git 제외)
├── .env.example             # 설정 템플릿 (커밋됨)
├── .gitignore
├── requirements.txt
├── README.md                # 설치/실행 순서 안내
├── data/
│   └── docs/                # 원본 .docx 2개를 넣는 위치
├── src/
    ├── __init__.py
    ├── config.py            # 설정 로딩 (환경변수 → 상수)
    ├── ingest.py            # 적재 파이프라인 (docx→청킹→임베딩→저장)
    ├── retriever.py         # pgvector 유사도 검색 (벡터스토어 구성)
    ├── prompts.py           # 한국어 시스템/RAG 프롬프트 정의
    └── chain.py             # RAG 체인 조립 (retriever + prompt + LLM)
└── app.py                   # Streamlit 채팅 UI (진입점)
```

## 5. 데이터 흐름 (Data Flow)

### 5.1 적재(Ingestion) — `python -m src.ingest`

문서가 추가/변경될 때만 수동 실행하는 오프라인 배치.

```
.docx 파일들
   │  Docx2txtLoader (문서별 로드)
   ▼
문서 텍스트 (+ source 메타데이터: "CROMS 가이드" / "VDA5050 규격서")
   │  RecursiveCharacterTextSplitter (chunk_size≈1000, overlap≈150)
   ▼
청크 목록 (각 청크에 출처 메타데이터 유지)
   │  OllamaEmbeddings(model="bge-m3")
   ▼
청크 임베딩 벡터
   │  PGVector.add_documents(...)
   ▼
PostgreSQL + pgvector (컬렉션에 저장)
```

재적재 정책: 재실행 시 기존 컬렉션을 초기화(drop) 후 새로 적재하여
문서 변경분이 깔끔하게 반영되도록 한다(중복 방지). 초기 버전은 단순함 우선.

### 5.2 질의(Query) — Streamlit 실행 중 매 질문마다

```
사용자 질문
   │  OllamaEmbeddings(bge-m3)로 임베딩
   ▼
pgvector 유사도 검색 (top-k = 5)
   ▼
관련 청크 5개 (+ 출처)
   │  프롬프트에 {context}=청크들, {question}=질문 주입
   ▼
ChatOllama(model="qwen2.5:7b")  →  스트리밍 답변
   ▼
Streamlit: 답변 실시간 렌더링 + 출처(접이식) 표시
```

## 6. 청킹 전략 (Chunking)

- `RecursiveCharacterTextSplitter`, **chunk_size ≈ 1000자 / overlap ≈ 150자**로 시작
  (한국어 문자 기준; 문단→문장 경계 우선 분할).
- 각 청크에 **출처 메타데이터**(문서명) 부착 → 답변에서 근거 표시에 사용.
- 초기에는 `Docx2txtLoader`(단순 텍스트)로 시작.
  **표(table) 구조가 중요**하면(특히 VDA5050) 후속으로 `UnstructuredWordDocumentLoader`로 업그레이드 가능하도록 로더를 한 곳(설정/함수)에서 교체 가능하게 둔다.
- chunk_size/overlap/top-k는 `.env`에서 조정 가능 → 실제 문서로 튜닝.

## 7. 프롬프트 전략 (Prompt) — 환각 억제 핵심

한국어 시스템 프롬프트로 다음 규칙을 강제한다:

- 제공된 문서 발췌(context)**만** 근거로 답한다.
- 문서에 근거가 없으면 **"문서에서 찾을 수 없습니다"** 라고 답하고 추측하지 않는다.
- 답변 끝에 **출처**(어느 문서인지)를 밝힌다.
- 한국어로 답한다.

RAG 프롬프트 템플릿에 `{context}`(검색된 청크 결합)와 `{question}`을 주입한다.

## 8. UX 디테일 (User Experience)

- **스트리밍 출력** (`st.write_stream`): 로컬 LLM이 느려도 토큰이 실시간 출력되어 체감 속도 향상.
- **채팅 히스토리**: `st.session_state`에 유지하여 대화 형태 표시.
- **출처 표시**: 답변 하단에 참고한 청크 출처를 접이식(`st.expander`)으로 노출.
- **후속질문 맥락 반영**(history-aware retriever)은 **MVP에서 제외**(YAGNI).
  초기에는 질문 단건 RAG로 단순하게 구현하고, 필요 시 후속 단계에서 추가한다.

## 9. 설정 (Configuration — `.env`)

`.env.example`에 다음 키를 정의하고 `config.py`에서 로딩:

| 키 | 예시 값 | 설명 |
|---|---|---|
| `POSTGRES_URL` | `postgresql+psycopg://user:pass@localhost:5432/croms` | DB 접속 |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama 주소 |
| `LLM_MODEL` | `qwen2.5:7b` | 답변 생성 모델 |
| `EMBED_MODEL` | `bge-m3` | 임베딩 모델 |
| `COLLECTION_NAME` | `croms_docs` | pgvector 컬렉션명 |
| `CHUNK_SIZE` | `1000` | 청크 크기(자) |
| `CHUNK_OVERLAP` | `150` | 청크 겹침(자) |
| `TOP_K` | `5` | 검색 청크 수 |

## 10. 에러 처리 (Error Handling)

| 상황 | 처리 |
|---|---|
| Ollama 서버 꺼짐 | 친절한 안내 메시지 + 실행 방법("Ollama를 켜주세요") |
| Postgres 연결 실패 | "먼저 `docker compose up -d` 실행하세요" 안내 |
| 벡터 테이블 비어있음(적재 전) | "먼저 `python -m src.ingest` 실행하세요" 안내 |
| 모델 미설치 | `ollama pull qwen2.5:7b` / `ollama pull bge-m3` 안내 |
| 검색 결과 관련성 낮음 | **프롬프트 기반 거절** — top-k=5는 항상 5개 청크를 반환하므로 별도 유사도 임계값 게이트는 두지 않는다. §7 프롬프트가 근거 부족 시 "문서에서 찾을 수 없습니다"로 답하도록 위임한다. (유사도 점수 임계값 필터는 옵션, §12 참고) |
| 벡터 스토어 자체가 빔 | 위 "벡터 테이블 비어있음" 행과 동일하게 적재 안내 |

## 11. 테스트 전략 (Testing)

학습/소규모 프로젝트에 맞춰 가볍게:

- **단위 테스트**: 설정 로딩(`config.py`), 청킹 함수(입력 텍스트 → 예상 청크 수/메타데이터).
- **적재 검증 스크립트**: ingest 후 pgvector에 저장된 벡터 개수 확인.
- **retriever 스모크 테스트**: 알려진 질문 → 관련 청크가 상위에 나오는지 확인.
- (수동) 질의 스모크: 대표 질문 몇 개로 답변/출처 확인.

## 12. 범위 밖 (Out of Scope — YAGNI)

- 후속질문 대화 맥락 반영(history-aware retrieval) — 후속 단계로 미룸
- 문서 자동 감시/재적재, 증분 적재 — 초기엔 수동 재적재
- 사용자 인증, 멀티유저, 배포/호스팅 — 로컬 단일 사용자 전제
- 표/이미지 고급 파싱 — 필요 시 로더 교체로 대응
- 검색 유사도 점수 임계값(threshold) 필터 — MVP는 프롬프트 기반 거절로 대체, 필요 시 후속 추가

## 13. 구축 순서 개요 (High-level Build Order)

1. Docker Compose로 pgvector Postgres 기동 + Ollama 네이티브 설치/모델 pull
2. 프로젝트 스캐폴딩(폴더, `requirements.txt`, `.env.example`, `config.py`)
3. 적재 파이프라인(`ingest.py`) — 로드→청킹→임베딩→저장
4. retriever + RAG 체인(`retriever.py`, `prompts.py`, `chain.py`)
5. Streamlit UI(`app.py`) — 스트리밍 + 출처 표시
6. 테스트 + README + 실제 문서로 청킹/top-k 튜닝

(상세 단계는 이후 구현 계획 문서에서 확정)

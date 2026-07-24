# CROMS RAG 챗봇

CROMS 매뉴얼·연동규격서와 VDA5050 규격서(.docx / .pdf / .md)에 대해 문서 근거로 답하는 로컬 RAG 챗봇.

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
지원 포맷: **.docx / .pdf / .md / .txt**. `data/docs/` 에 문서를 넣습니다.

VDA5050 공식 규격서(공개 문서)는 자동으로 내려받을 수 있습니다:
```powershell
python -m src.fetch_public_docs      # data/docs/VDA5050_EN.md (release/2.1.0) 로 저장
```

문서를 넣은 뒤 적재:
```powershell
python -m src.ingest
```
> **기존 사용자(업데이트 시) 반드시 재적재:** 이 버전은 `doc_type` 메타데이터와 청크 크기를 바꿉니다. 이전에 적재한 컬렉션은 재적재하지 않으면 검색 필터가 아무것도 못 찾아 **모든 질문에 "문서에서 찾을 수 없습니다"**가 나옵니다. `python -m src.ingest`를 다시 실행하세요.
> 내부 문서(매뉴얼·연동규격서)는 로컬에만 두면 되고, 공개 규격서만 위 명령으로 1회 다운로드합니다. 질의는 여전히 오프라인입니다.
> 재적재는 기존 컬렉션을 비우고 다시 넣습니다. 앱이 실행 중일 때 재적재했다면, 앱을 재시작(또는 캐시 초기화)해야 최신 내용이 반영됩니다.
> **GPU 메모리 주의:** 적재는 임베딩(bge-m3)만 사용합니다. GPU가 작아 LLM(qwen)과 동시에 못 올리는 경우, **앱(Streamlit)을 끈 상태에서 적재**하세요. 동시에 실행하면 임베딩 러너가 메모리 경합으로 실패할 수 있습니다.

## 검색 방식 (CROMS 우선 + 표준 비교)
질의 시 **CROMS 내부문서에서 우선적으로 여러 청크**(`TOP_K_CROMS`, 기본 8) + **VDA5050 표준에서 일부**(`TOP_K_STANDARD`, 기본 3)를 각각 확보해 합칩니다. 덕분에 표준(영문) 청크가 CROMS(국문) 청크를 검색에서 밀어내지 않고, 답변은 CROMS를 우선 기준으로 삼아 표준과 차이를 비교합니다. 비율/청크 크기는 `.env`에서 조정할 수 있습니다.

## 실행
```powershell
streamlit run app.py
```

## 테스트
```powershell
pytest                          # 단위 테스트
pytest -m integration           # 통합(서비스 필요)
```

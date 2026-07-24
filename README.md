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
> 재적재는 기존 컬렉션을 비우고 다시 넣습니다. 앱이 실행 중일 때 재적재했다면, 앱을 재시작(또는 캐시 초기화)해야 최신 내용이 반영됩니다.

## 실행
```powershell
streamlit run app.py
```

## 테스트
```powershell
pytest                          # 단위 테스트
pytest -m integration           # 통합(서비스 필요)
```

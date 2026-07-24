"""공개 규격서(VDA5050 공식 문서)를 data/docs/ 로 1회 내려받는 유틸.

내부 문서(CROMS 매뉴얼/연동규격서)는 로컬에만 두고, 공개 문서인 VDA5050 규격서만
GitHub에서 내려받는다. 버전은 URL에 고정(release/2.1.0)되어 있다.

실행: python -m src.fetch_public_docs
"""
import urllib.request
from pathlib import Path

VDA5050_BLOB_URL = "https://github.com/VDA5050/VDA5050/blob/release/2.1.0/VDA5050_EN.md"


def blob_to_raw_url(blob_url: str) -> str:
    """GitHub blob(HTML 뷰) URL을 raw(원문) URL로 변환한다.

    예: https://github.com/O/R/blob/ref/path.md
     -> https://raw.githubusercontent.com/O/R/ref/path.md
    """
    return blob_url.replace(
        "https://github.com/", "https://raw.githubusercontent.com/", 1
    ).replace("/blob/", "/", 1)


def download_vda5050(dest_dir: str = "data/docs", filename: str = "VDA5050_EN.md") -> str:
    """VDA5050 공식 규격서 마크다운을 dest_dir/filename 으로 내려받고 경로를 반환한다."""
    raw_url = blob_to_raw_url(VDA5050_BLOB_URL)
    dest = Path(dest_dir) / filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(raw_url, dest)
    print(f"다운로드 완료: {raw_url}\n           → {dest}")
    return str(dest)


if __name__ == "__main__":
    download_vda5050()

import pytest

from src.fetch_public_docs import blob_to_raw_url, VDA5050_BLOB_URL


def test_blob_to_raw_url():
    assert (
        blob_to_raw_url(VDA5050_BLOB_URL)
        == "https://raw.githubusercontent.com/VDA5050/VDA5050/release/2.1.0/VDA5050_EN.md"
    )


def test_blob_to_raw_url_generic():
    blob = "https://github.com/Owner/Repo/blob/main/docs/spec.md"
    assert (
        blob_to_raw_url(blob)
        == "https://raw.githubusercontent.com/Owner/Repo/main/docs/spec.md"
    )


def test_blob_to_raw_url_rejects_non_blob():
    with pytest.raises(ValueError):
        blob_to_raw_url("https://example.com/some/file.md")
    with pytest.raises(ValueError):
        blob_to_raw_url("https://github.com/Owner/Repo/raw/main/spec.md")  # /blob/ 없음

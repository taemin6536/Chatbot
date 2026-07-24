from langchain_text_splitters import RecursiveCharacterTextSplitter


def chunk_documents(documents, chunk_size, chunk_overlap):
    """LangChain Document 리스트를 청크로 분할한다(메타데이터 유지)."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", "。", " ", ""],
    )
    return splitter.split_documents(documents)

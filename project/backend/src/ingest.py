import re
from typing import Iterable, List, Dict

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS

from . import config


def load_text_lines() -> List[str]:
    with open(config.TEXT_PATH, "r", encoding="utf-8") as file:
        text = file.read()
    return text.splitlines()


def parse_chapters(lines: Iterable[str]) -> List[Dict[str, str]]:
    structured_content = []
    header_pattern = re.compile(r"^(.+?)\)\((.+)\)$")

    current_chapter = None
    current_text: List[str] = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        header_match = header_pattern.match(stripped)
        if header_match:
            if current_chapter is not None:
                current_chapter["text"] = "\n\n".join(current_text).strip()
                structured_content.append(current_chapter)

            ch_num, ch_name = header_match.groups()
            current_chapter = {
                "chapter_num": ch_num,
                "chapter_name": ch_name,
            }
            current_text = []
            continue

        if current_chapter is not None:
            current_text.append(stripped)

    if current_chapter is not None:
        current_chapter["text"] = "\n\n".join(current_text).strip()
        structured_content.append(current_chapter)

    return structured_content


def build_documents(chapters: Iterable[Dict[str, str]]) -> List[Document]:
    docs = []
    for chapter in chapters:
        doc = Document(
            page_content=chapter["text"],
            metadata={
                "chapter_num": chapter["chapter_num"],
                "chapter_name": chapter["chapter_name"],
            },
        )
        docs.append(doc)
    return docs


def split_documents(docs: List[Document]) -> List[Document]:
    splitter = RecursiveCharacterTextSplitter(
        separators=["\n\n", "\n", ".", " "],
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
    )
    return splitter.split_documents(docs)


def build_embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(
        model_name=config.EMBEDDING_MODEL_NAME,
        encode_kwargs={"normalize_embeddings": True},
    )


def build_vectorstore(chunks: List[Document]) -> FAISS:
    embeddings = build_embeddings()
    return FAISS.from_documents(documents=chunks, embedding=embeddings)


def index_book() -> None:
    lines = load_text_lines()
    chapters = parse_chapters(lines)
    docs = build_documents(chapters)
    chunks = split_documents(docs)
    vectorstore = build_vectorstore(chunks)
    vectorstore.save_local(str(config.INDEX_DIR))


if __name__ == "__main__":
    index_book()

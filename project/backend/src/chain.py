import gc
import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from . import config
from .retriever import build_retriever


def build_llm() -> ChatGroq:
    load_dotenv()
    return ChatGroq(
        model=config.GROQ_MODEL_NAME,
        api_key=os.environ["GROQ_API_KEY"],
        temperature=0.7,
    )

def format_docs(docs):
    return "\n\n".join([
        f"[Chapter {d.metadata['chapter_num']}: {d.metadata['chapter_name']}]\n{d.page_content}"
        for d in docs
    ])

def build_chain():
    prompt = ChatPromptTemplate.from_template(config.PROMPT_TEMPLATE)
    return prompt | build_llm() | StrOutputParser()



def clear_gpu_memory() -> None:
    try:
        import torch
    except Exception:
        return

    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        torch.cuda.ipc_collect()
    gc.collect()


def answer_question(question: str, chat_history: str = "") -> str:
    clear_gpu_memory()
    retriever = build_retriever()
    context_docs = retriever.invoke(question)
    context = format_docs(context_docs)
    chain = build_chain()
    return chain.invoke(
        {"context": context, "question": question, "chat_history": chat_history}
    )

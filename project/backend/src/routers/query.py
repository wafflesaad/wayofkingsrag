from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import config
from ..auth import get_current_user, get_current_user_optional
from ..chain import answer_question, build_llm
from ..db import get_db
from ..models import ChatMessage, ConversationSession, User

router = APIRouter(tags=["query"])


class QueryRequest(BaseModel):
    question: str
    session_id: int | None = None


class QueryResponse(BaseModel):
    answer: str
    session_id: int | None = None
    session_title: str | None = None
    history_saved: bool
    notice: str | None = None


class SessionResponse(BaseModel):
    id: int
    title: str
    updated_at: datetime


class MessageResponse(BaseModel):
    id: int
    question: str
    answer: str
    created_at: datetime


class SessionDetailResponse(BaseModel):
    id: int
    title: str
    updated_at: datetime
    messages: list[MessageResponse]


def build_memory(
    session: ConversationSession,
    messages: list[ChatMessage],
) -> str:
    lines: list[str] = []
    if session.summary:
        lines.append(f"Summary: {session.summary}")

    for message in messages:
        lines.append(f"User: {message.question}")
        lines.append(f"Assistant: {message.answer}")

    return "\n".join(lines)


def update_summary(
    llm, existing_summary: str | None, question: str, answer: str
) -> str:
    summary = existing_summary or ""
    prompt = (
        "You are summarizing a conversation to preserve important details.\n"
        "Existing summary:\n"
        f"{summary or 'None'}\n\n"
        "New conversation turns:\n"
        f"User: {question}\n"
        f"Assistant: {answer}\n\n"
        "Updated summary (concise, factual, 3-6 sentences):"
    )
    response = llm.invoke(prompt)
    content = getattr(response, "content", None)
    return content.strip() if isinstance(content, str) else str(response).strip()


@router.post("/query", response_model=QueryResponse)
def query_rag(
    request: QueryRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_current_user_optional),
) -> QueryResponse:
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    if user:
        session = None
        if request.session_id is not None:
            session = (
                db.query(ConversationSession)
                .filter(
                    ConversationSession.id == request.session_id,
                    ConversationSession.user_id == user.id,
                )
                .first()
            )
            if not session:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Session not found.",
                )

        if session is None:
            title = question[: config.SESSION_TITLE_MAX].strip()
            session = ConversationSession(user_id=user.id, title=title)
            db.add(session)
            db.commit()
            db.refresh(session)

        messages = (
            db.query(ChatMessage)
            .filter(
                ChatMessage.session_id == session.id,
                ChatMessage.user_id == user.id,
            )
            .order_by(ChatMessage.created_at.asc())
            .all()
        )

        if config.HISTORY_MESSAGE_LIMIT > 0:
            messages = messages[-config.HISTORY_MESSAGE_LIMIT :]

        chat_history = build_memory(session, messages)

        try:
            answer = answer_question(question, chat_history=chat_history)
        except KeyError as exc:
            raise HTTPException(
                status_code=500,
                detail="Missing GROQ_API_KEY in environment.",
            ) from exc
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

        llm = build_llm()
        session.summary = update_summary(llm, session.summary, question, answer)

        db.add(
            ChatMessage(
                user_id=user.id,
                session_id=session.id,
                question=question,
                answer=answer,
            )
        )
        db.commit()

        return QueryResponse(
            answer=answer,
            session_id=session.id,
            session_title=session.title,
            history_saved=True,
        )

    try:
        answer = answer_question(question)
    except KeyError as exc:
        raise HTTPException(
            status_code=500,
            detail="Missing GROQ_API_KEY in environment.",
        ) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return QueryResponse(
        answer=answer,
        history_saved=False,
        notice="Free mode: chat history is not saved.",
    )


@router.get("/sessions", response_model=list[SessionResponse])
def list_sessions(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[SessionResponse]:
    sessions = (
        db.query(ConversationSession)
        .filter(ConversationSession.user_id == user.id)
        .order_by(ConversationSession.updated_at.desc())
        .all()
    )
    return [
        SessionResponse(
            id=session.id,
            title=session.title,
            updated_at=session.updated_at,
        )
        for session in sessions
    ]


@router.get("/sessions/{session_id}", response_model=SessionDetailResponse)
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> SessionDetailResponse:
    session = (
        db.query(ConversationSession)
        .filter(
            ConversationSession.id == session_id,
            ConversationSession.user_id == user.id,
        )
        .first()
    )
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found.",
        )

    messages = (
        db.query(ChatMessage)
        .filter(
            ChatMessage.session_id == session.id,
            ChatMessage.user_id == user.id,
        )
        .order_by(ChatMessage.created_at.asc())
        .all()
    )

    return SessionDetailResponse(
        id=session.id,
        title=session.title,
        updated_at=session.updated_at,
        messages=[
            MessageResponse(
                id=message.id,
                question=message.question,
                answer=message.answer,
                created_at=message.created_at,
            )
            for message in messages
        ],
    )

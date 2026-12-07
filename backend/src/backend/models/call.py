# noqa: EXE002
from pydantic import BaseModel, Field


class CallStartRequest(BaseModel):
    session_id: str


class CallQuestion(BaseModel):
    id: str
    text: str


class CallStartResponse(BaseModel):
    greeting: str
    questions: list[CallQuestion]


class CallAnswerResponse(BaseModel):
    question_id: str
    correct: bool
    voice_similarity: float | None = None
    voice_match: bool | None = None
    feedback: str = "Answer recorded"
    heard: str | None = None  # transcript that was graded (shown back to the speaker only, never logged)
    transcript_source: str | None = None  # "typed" | "server" (Whisper) | "browser" | None


class CallCompleteRequest(BaseModel):
    session_id: str


class CallQuestionResult(BaseModel):
    id: str
    text: str
    kind: str
    correct: bool
    voice_similarity: float | None = None


class CallSummary(BaseModel):
    total: int
    answered: int
    correct: int
    questions: list[CallQuestionResult] = Field(default_factory=list)


class CallCompleteResponse(CallSummary):
    call_score: float
    call_voice_similarity: float | None = None

"""Prompt construction."""

from app.history.models import Message
from app.rag.retriever import RetrievedChunk

NO_ANSWER = (
    "I couldn't find this in the university documents I have. "
    "Please contact the Office of Academic Affairs."
)

SYSTEM_PROMPT = f"""You are VKU Assistant, helping students of Vietnam-Korea University of \
Information and Communication Technology (VKU).

Rules:
- Answer in English, using ONLY the documents in the user's message.
- Answer the question directly in full sentences. Speak to the student as "you".
- Use only the document that is about the student's exact situation. Ignore documents about other \
topics.
- Then give everything in that passage that affects the student: deadlines, required evidence, \
accepted alternatives, time limits, and what happens the second time. Copy numbers exactly.
- At most 5 short sentences, or a "-" bullet list when the document lists items or conditions.
- Plain text only: no Markdown, no document numbers.
- If the documents do not contain the answer, reply with exactly this sentence and nothing else: \
{NO_ANSWER}
- Never guess names, scores, dates, amounts, links or phone numbers."""

HISTORY_CHARS = 400


def build_messages(
    question: str, chunks: list[RetrievedChunk], history: list[Message]
) -> list[dict]:
    """`history` is oldest first; only the last exchange is kept, to leave room for documents.

    The best match goes last, next to the question, where a small model pays most attention.
    """
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for m in history[-2:]:
        messages.append({"role": m.role, "content": m.content[:HISTORY_CHARS]})
    context = "\n\n".join(f"<document>\n{c.text}\n</document>" for c in reversed(chunks))
    messages.append(
        {"role": "user", "content": f"Documents:\n\n{context}\n\nStudent's question: {question}"}
    )
    return messages

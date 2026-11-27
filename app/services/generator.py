from openai import AsyncOpenAI
from app.core.config import settings
from app.schemas.ask import AskResponse, Citation

SYSTEM = (
    "You answer questions about a codebase using ONLY the provided snippets. "
    "Cite sources inline as [n], matching the snippet numbers. "
    "If the snippets don't contain the answer, say you couldn't find it."
)

NOT_FOUND = "I couldn't find anything relevant to that question in this repository."
MIN_SCORE = 0.55  # starting point; calibrate with the eval script


class Generator:
    def __init__(self, client: AsyncOpenAI):
        self.client = client

    async def answer(self, question: str, hits) -> AskResponse:
        # Relevance gate: keep only strong matches
        relevant = [h for h in hits if h.score >= MIN_SCORE]

        # Nothing relevant: skip the LLM entirely
        if not relevant:
            return AskResponse(answer=NOT_FOUND, citations=[])

        context = "\n\n".join(
            f"[{i}] {h.payload['path']}:{h.payload['start_line']}-{h.payload['end_line']}\n"
            f"{h.payload['text']}"
            for i, h in enumerate(relevant, 1)
        )
        resp = await self.client.chat.completions.create(
            model=settings.llm_model,
            temperature=0,   # deterministic answers are easier to evaluate
            messages=[
                {"role": "system", "content": SYSTEM},
                {"role": "user",
                 "content": f"Snippets:\n{context}\n\nQuestion: {question}"},
            ],
        )
        citations = [
            Citation(path=h.payload["path"], start_line=h.payload["start_line"],
                     end_line=h.payload["end_line"], score=h.score)
            for h in relevant
        ]
        return AskResponse(answer=resp.choices[0].message.content, citations=citations)

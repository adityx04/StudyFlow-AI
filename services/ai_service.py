import json, os, re
from pathlib import Path
from typing import Any
from dotenv import load_dotenv
from google import genai
from .ai_prompts import analysis_prompt, questions_prompt, tutor_prompt

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class AIService:
    def __init__(self):
        self.key = os.getenv("GEMINI_API_KEY")
        self.model = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
        # Keep a strong reference for the whole AIService lifetime. Creating a
        # one-off client inside _ask() allows its HTTP transport to be closed
        # while a request is still being processed.
        self._client: Any | None = genai.Client(api_key=self.key) if self.ready else None

    @property
    def ready(self) -> bool:
        return bool(self.key and self.key != "your_api_key_here")

    def _ask(self, prompt: str) -> str:
        if self._client is None:
            raise RuntimeError("Gemini is not configured. Add GEMINI_API_KEY to your .env file.")
        try:
            # This is the synchronous google-genai API. The client is owned by
            # this service and is intentionally not closed after each request.
            response = self._client.models.generate_content(
                model=self.model,
                contents=prompt,
            )
            if not response.text:
                raise ValueError("Gemini returned an empty response.")
            return response.text
        except Exception as e: raise RuntimeError(f"Gemini could not respond: {e}") from e
    @staticmethod
    def _json(raw: str):
        raw=re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.I)
        start=min([p for p in (raw.find("["),raw.find("{")) if p>=0], default=0)
        return json.loads(raw[start:])
    def analyze(self, text: str) -> dict: return self._json(self._ask(analysis_prompt(text)))
    def generate_questions(self, text: str, topic: str, difficulty: str, kind: str, count: int) -> list[dict]:
        data=self._json(self._ask(questions_prompt(text,topic,difficulty,kind,count)))
        if not isinstance(data,list): raise ValueError("AI returned an invalid question list.")
        required={"topic","type","difficulty","question","answer","explanation"}
        if not all(required <= set(q) for q in data): raise ValueError("AI returned incomplete questions. Please try again.")
        return data
    def tutor(self, text: str, history: list[dict], question: str) -> str: return self._ask(tutor_prompt(text,history,question))

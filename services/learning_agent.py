"""LangGraph orchestration for StudyFlow's existing learning services.

This module does not replace Gemini or the existing service functions.  It
selects the correct existing capability for a learning action and keeps the
workflow state explicit, making the application genuinely agent-orchestrated.
"""

from typing import Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph

from .ai_service import AIService
from .performance_analyzer import summary
from .study_planner import next_session, plan


AgentAction = Literal[
    "analyze_material",
    "answer_tutor",
    "generate_questions",
    "analyze_performance",
    "create_study_plan",
]


class LearningState(TypedDict, total=False):
    """Data carried between the graph router and a specialised agent node."""

    action: AgentAction
    material: str
    history: list[dict[str, str]]
    question: str
    topic: str
    difficulty: str
    kind: str
    count: int
    attempts: list[dict[str, Any]]
    topic_scores: list[dict[str, Any]]
    analysis: dict[str, Any]
    answer: str
    questions: list[dict[str, Any]]
    performance: dict[str, Any]
    study_plan: list[dict[str, Any]]
    recommendation: str


class LearningAgent:
    """Routes StudyFlow learning tasks to existing specialised services."""

    def __init__(self) -> None:
        self.ai = AIService()
        self._graph = self._build_graph()

    @property
    def ready(self) -> bool:
        """Whether the existing server-side Gemini configuration is usable."""
        return self.ai.ready

    def _build_graph(self):
        workflow = StateGraph(LearningState)
        workflow.add_node("analyze_material", self._analyze_material)
        workflow.add_node("answer_tutor", self._answer_tutor)
        workflow.add_node("generate_questions", self._generate_questions)
        workflow.add_node("analyze_performance", self._analyze_performance)
        workflow.add_node("create_study_plan", self._create_study_plan)

        workflow.add_conditional_edges(
            START,
            self._route,
            {
                "analyze_material": "analyze_material",
                "answer_tutor": "answer_tutor",
                "generate_questions": "generate_questions",
                "analyze_performance": "analyze_performance",
                "create_study_plan": "create_study_plan",
            },
        )

        for node in (
            "analyze_material",
            "answer_tutor",
            "generate_questions",
            "analyze_performance",
            "create_study_plan",
        ):
            workflow.add_edge(node, END)

        return workflow.compile()

    @staticmethod
    def _route(state: LearningState) -> AgentAction:
        return state["action"]

    def _analyze_material(self, state: LearningState) -> dict[str, Any]:
        return {"analysis": self.ai.analyze(state["material"])}

    def _answer_tutor(self, state: LearningState) -> dict[str, Any]:
        return {
            "answer": self.ai.tutor(
                state["material"],
                state.get("history", []),
                state["question"],
            )
        }

    def _generate_questions(self, state: LearningState) -> dict[str, Any]:
        return {
            "questions": self.ai.generate_questions(
                state["material"],
                state["topic"],
                state["difficulty"],
                state["kind"],
                state["count"],
            )
        }

    @staticmethod
    def _analyze_performance(state: LearningState) -> dict[str, Any]:
        return {
            "performance": summary(
                state.get("attempts", []),
                state.get("topic_scores", []),
            )
        }

    @staticmethod
    def _create_study_plan(state: LearningState) -> dict[str, Any]:
        scores = state.get("topic_scores", [])
        return {"study_plan": plan(scores), "recommendation": next_session(scores)}

    def analyze_material(self, material: str) -> dict[str, Any]:
        return self._graph.invoke(
            {"action": "analyze_material", "material": material}
        )["analysis"]

    def answer_tutor(
        self, material: str, history: list[dict[str, str]], question: str
    ) -> str:
        return self._graph.invoke(
            {
                "action": "answer_tutor",
                "material": material,
                "history": history,
                "question": question,
            }
        )["answer"]

    def generate_questions(
        self,
        material: str,
        topic: str,
        difficulty: str,
        kind: str,
        count: int,
    ) -> list[dict[str, Any]]:
        return self._graph.invoke(
            {
                "action": "generate_questions",
                "material": material,
                "topic": topic,
                "difficulty": difficulty,
                "kind": kind,
                "count": count,
            }
        )["questions"]

    def analyze_performance(
        self, attempts: list[dict[str, Any]], topic_scores: list[dict[str, Any]]
    ) -> dict[str, Any]:
        return self._graph.invoke(
            {
                "action": "analyze_performance",
                "attempts": attempts,
                "topic_scores": topic_scores,
            }
        )["performance"]

    def create_study_plan(
        self, topic_scores: list[dict[str, Any]]
    ) -> tuple[list[dict[str, Any]], str]:
        result = self._graph.invoke(
            {"action": "create_study_plan", "topic_scores": topic_scores}
        )
        return result["study_plan"], result["recommendation"]

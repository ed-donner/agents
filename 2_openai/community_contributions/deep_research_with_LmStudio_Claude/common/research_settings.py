"""Opciones validadas por Python para una única investigación."""
from dataclasses import dataclass

MIN_SEARCHES = 3
MAX_SEARCHES = 10
MIN_WORDS = 300
MAX_WORDS = 2000
DEFAULT_SEARCHES = 3
DEFAULT_WORDS = 700


def clamp(value: int, minimum: int, maximum: int) -> int:
    return max(minimum, min(maximum, int(value)))


@dataclass(frozen=True)
class ResearchSettings:
    searches: int = DEFAULT_SEARCHES
    target_words: int = DEFAULT_WORDS
    use_refiner: bool = True

    def __post_init__(self) -> None:
        object.__setattr__(self, "searches", clamp(self.searches, MIN_SEARCHES, MAX_SEARCHES))
        object.__setattr__(self, "target_words", clamp(self.target_words, MIN_WORDS, MAX_WORDS))

    @property
    def planner_max_tokens(self) -> int:
        return max(1200, 600 + 350 * self.searches)

    @property
    def writer_max_tokens(self) -> int:
        # Presupuesto aproximado: palabras + razonamiento + estructura JSON.
        # No amplía el contexto cargado y no garantiza la longitud exacta.
        return min(8000, max(4500, 1500 + 3 * self.target_words))


@dataclass(frozen=True)
class PreparedResearch:
    query: str
    settings: ResearchSettings
    clarification_question: str = ""

    def resolved_query(self, answer: str = "") -> str:
        if self.clarification_question and answer.strip():
            return (f"{self.query}\n\nAclaración del usuario: {answer.strip()}")
        return self.query

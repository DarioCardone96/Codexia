"""Chain of Responsibility: the validation pipeline.

Each check is a link of the chain. A link inspects the candidate: if it finds a
problem the chain stops there and the candidate is rejected; otherwise the
candidate is handed to the next link. Only content that walks through the whole
chain is accepted.

Order used by Codexia:  schema -> curriculum/topic -> safety -> pedagogy -> (for exercises) objective verification
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Verdict:
    accepted: bool
    failed_check: str | None = None
    reasons: list[str] = field(default_factory=list)


class Check(ABC):
    name: str = "check"

    def __init__(self) -> None:
        self._next: Check | None = None

    def then(self, next_check: "Check") -> "Check":
        """Attach the next link and return it, so calls can be written as a.then(b).then(c)."""
        self._next = next_check
        return next_check

    def handle(self, candidate) -> Verdict:
        reasons = self.inspect(candidate)
        if reasons:
            return Verdict(accepted=False, failed_check=self.name, reasons=reasons)
        if self._next is not None:
            return self._next.handle(candidate)
        return Verdict(accepted=True)

    @abstractmethod
    def inspect(self, candidate) -> list[str]:
        """Return the list of problems found. An empty list means: pass to the next check."""


def build_chain(*checks: Check) -> Check:
    """Link the checks in the given order and return the first one."""
    for current, following in zip(checks, checks[1:]):
        current.then(following)
    return checks[0]

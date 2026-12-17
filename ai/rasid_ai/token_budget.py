"""Account for one scan's shared LLM token budget without content."""

from threading import Lock


class TokenBudgetExceeded(Exception):
    """Signal exhaustion internally; public behavior remains pending OQ-30."""

    def __init__(self):
        super().__init__("Scan token budget exhausted.")


class TokenAccountingError(ValueError):
    """Indicate invalid usage accounting without request/provider details."""

    def __init__(self):
        super().__init__("Invalid token accounting.")


class ScanTokenBudget:
    """Reserve total input/output capacity across a scan's LLM calls.

    Reservations contain counts only. Unknown usage keeps the full reservation
    charged. Real token estimation and provider output-limit enforcement must
    be verified when implementing the selected provider adapter.
    """

    def __init__(self, total_tokens: int):
        if type(total_tokens) is not int or total_tokens <= 0:
            raise TokenAccountingError()
        self._total = total_tokens
        self._charged = 0
        self._reservations = {}
        self._lock = Lock()

    @property
    def remaining(self) -> int:
        with self._lock:
            return max(0, self._total - self._charged)

    @property
    def charged(self) -> int:
        """Include known usage and outstanding/unknown-usage reservations."""
        with self._lock:
            return self._charged

    def reserve(self, maximum_tokens: int) -> object:
        """Reserve capacity before a call, including its input and output."""
        if type(maximum_tokens) is not int or maximum_tokens <= 0:
            raise TokenAccountingError()

        with self._lock:
            if maximum_tokens > self._total - self._charged:
                raise TokenBudgetExceeded()
            ticket = object()
            self._reservations[ticket] = maximum_tokens
            self._charged += maximum_tokens
            return ticket

    def settle(self, ticket: object, *, used_tokens: int | None) -> None:
        """Finalize one reservation; None means usage cannot be confirmed.

        An overrun is charged in full and raises an accounting error. It is
        never hidden by clamping the recorded usage to the budget.
        """
        if (
            type(ticket) is not object
            or (
                used_tokens is not None
                and (type(used_tokens) is not int or used_tokens < 0)
            )
        ):
            raise TokenAccountingError()

        overrun = False
        with self._lock:
            if ticket not in self._reservations:
                raise TokenAccountingError()
            reserved = self._reservations.pop(ticket)
            if used_tokens is not None:
                self._charged += used_tokens - reserved
                overrun = used_tokens > reserved

        if overrun:
            raise TokenAccountingError()

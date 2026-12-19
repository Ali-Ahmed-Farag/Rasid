"""Require exactly the four established agents in their final states."""

AGENT_NAMES = frozenset({
    "messageAnalyzer", "linkChecker", "factResearcher", "verdictWriter",
})
FINAL_STATES = frozenset({"Succeeded", "Failed", "Skipped"})


def validate_final_agents(value: object) -> None:
    """Validate the internal value before constructing or returning a response."""
    if type(value) is not dict or set(value) != AGENT_NAMES:
        raise ValueError("Invalid final agent fields.")
    if any(
        type(state) is not str or state not in FINAL_STATES
        for state in value.values()
    ):
        raise ValueError("Invalid final agent state.")

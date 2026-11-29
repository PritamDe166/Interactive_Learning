class BudgetExceeded(Exception):
    pass

class CostRouter:
    """Send easy questions to a small model, hard ones to a large one; fall back when a call fails;
    stop when the day's budget would be exceeded. Prices are per call, in dollars."""

    def __init__(self, small, large, fallback, prices: dict, daily_budget: float, is_hard=None):
        self.models = {"small": small, "large": large, "fallback": fallback}
        self.prices, self.budget, self.spent, self.log = prices, daily_budget, 0.0, []
        self.is_hard = is_hard or (lambda q: len(q.split()) > 25 or any(w in q.lower() for w in ("why", "compare", "plan")))

    def _call(self, name: str, question: str) -> str:
        if self.spent + self.prices[name] > self.budget:
            raise BudgetExceeded(f"budget {self.budget:.2f} would be exceeded")
        reply = self.models[name].invoke(question).content
        self.spent += self.prices[name]
        self.log.append(name)
        return reply

    def ask(self, question: str) -> str:
        first = "large" if self.is_hard(question) else "small"
        try:
            return self._call(first, question)
        except BudgetExceeded:
            raise
        except Exception:
            return self._call("fallback", question)

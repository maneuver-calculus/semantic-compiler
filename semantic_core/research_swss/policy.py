"""Explicit, bounded authorization for one private integration run."""
from dataclasses import dataclass, field


class BudgetExceeded(ValueError):
    pass


@dataclass(frozen=True)
class RunAuthorization:
    authorization_id: str
    assertion_ids: list[str]
    max_calls: int = 3
    max_tokens: int = 32000
    max_seconds: int = 300
    max_input_bytes: int = 25 * 1024 * 1024
    max_candidates: int = 20
    principal: str = 'owner'
    provider: str = 'installed-codex'

    def __post_init__(self):
        if not self.authorization_id or not self.assertion_ids or any(
            type(n) is not int or n <= 0 for n in (self.max_calls, self.max_tokens,
            self.max_seconds, self.max_input_bytes, self.max_candidates)):
            raise ValueError('explicit scope and positive budgets are required')
        if self.max_calls > 3 or self.max_tokens > 32000 or self.max_seconds > 300:
            raise ValueError('budget exceeds the authorized M1 demonstration')

    def permits(self, assertion_ids):
        if not set(assertion_ids) <= set(self.assertion_ids):
            raise PermissionError('input is outside this run authorization')
        if len(assertion_ids) > self.max_candidates:
            raise BudgetExceeded('candidate budget exhausted')

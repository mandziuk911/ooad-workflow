"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Try the most notes first, then fewer if the rest of the chain fails.
        Raise CannotDispenseError if the chain cannot make the amount.
        """
        maximum = min(self.count, amount // self.denomination)
        for count in range(maximum, -1, -1):
            remaining = amount - count * self.denomination
            if remaining == 0:
                return {self.denomination: count} if count else {}
            if self.next is None:
                break  # Fewer notes here would only increase the remainder.
            try:
                rest = self.next.plan(remaining)
            except CannotDispenseError:
                continue
            return {self.denomination: count, **rest} if count else rest
        raise CannotDispenseError(f"Cannot dispense {amount} with the available notes")


class ATM:
    """Builds a largest-first chain of trays and dispenses only complete withdrawals."""

    def __init__(self, cash: dict[int, int]):
        self._trays: dict[int, Tray] = {}
        previous = None
        for denomination in sorted(cash, reverse=True):
            tray = Tray(denomination, cash[denomination])
            self._trays[denomination] = tray
            if previous is not None:
                previous.set_next(tray)
            previous = tray

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays.values())

    def notes(self) -> dict[int, int]:
        return {denomination: tray.count for denomination, tray in self._trays.items()}

    def withdraw(self, amount: int) -> dict[int, int]:
        if amount <= 0:
            raise ValueError("withdrawal amount must be positive")
        first = next(iter(self._trays.values()), None)
        if first is None or amount > self.balance:
            raise InsufficientFundsError(f"Insufficient funds to withdraw {amount}")

        plan = first.plan(amount)
        for denomination, count in plan.items():
            self._trays[denomination].count -= count
        return plan

# app/modules/orders/state_machine.py

from app.core.constants import OrderStatus

# Defines which states a given status can transition TO
VALID_TRANSITIONS: dict[str, set[str]] = {
    OrderStatus.DRAFT:      {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED:  {OrderStatus.PREPARING, OrderStatus.CANCELLED},
    OrderStatus.PREPARING:  {OrderStatus.READY,     OrderStatus.CANCELLED},
    OrderStatus.READY:      {OrderStatus.SERVED,    OrderStatus.CANCELLED},
    OrderStatus.SERVED:     {OrderStatus.BILLED,    OrderStatus.CANCELLED},
    OrderStatus.BILLED:     {OrderStatus.PAID},
    OrderStatus.PAID:       set(),   # terminal
    OrderStatus.CANCELLED:  set(),   # terminal
}

# States where order items can still be modified
MUTABLE_STATES: set[str] = {OrderStatus.DRAFT, OrderStatus.CONFIRMED}

# States that are terminal — no further transitions
TERMINAL_STATES: set[str] = {OrderStatus.PAID, OrderStatus.CANCELLED}


class InvalidTransitionError(Exception):
    """Raised when a state transition is not permitted."""
    pass


class OrderStateMachine:

    def __init__(self, current_status: str):
        self.current_status = current_status

    def transition_to(self, new_status: str) -> str:
        """
        Validates and returns the new status if transition is allowed.

        Raises:
            InvalidTransitionError: if the transition is not permitted
        """
        allowed = VALID_TRANSITIONS.get(self.current_status, set())

        if new_status not in allowed:
            raise InvalidTransitionError(
                f"Cannot transition order from '{self.current_status}' "
                f"to '{new_status}'. "
                f"Allowed transitions: {allowed or 'none (terminal state)'}"
            )
        return new_status

    def can_modify_items(self) -> bool:
        """Returns True if items can be added/removed in current state."""
        return self.current_status in MUTABLE_STATES

    def assert_modifiable(self) -> None:
        """Raises if items cannot be modified in current state."""
        if not self.can_modify_items():
            raise InvalidTransitionError(
                f"Order items cannot be modified in '{self.current_status}' state. "
                f"Modifications allowed only in: {MUTABLE_STATES}"
            )

    def is_terminal(self) -> bool:
        return self.current_status in TERMINAL_STATES
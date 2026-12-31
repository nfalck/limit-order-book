import pytest
from orderbook import events
from orderbook.domain import CancelReason

def test_event_immutability():
    """Verify that event attributes cannot be modified after creation."""
    event = events.Cancelled(
        message_seq=1,
        timestamp=0.5,
        order_id=7,
        cancelled_quantity=10,
        reason=CancelReason.USER
    )

    with pytest.raises(AttributeError):
        event.cancelled_quantity = 20

    assert event.cancelled_quantity == 10

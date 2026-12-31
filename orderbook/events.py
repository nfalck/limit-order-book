"""
Event records for the limit order book.

Defines immutable records of order acceptance, trade execution,
cancellation, amendment, stop order activation, iceberg replenishment
and market quote updates.

Events capture changes in the state of the order book and provide a
historical record for analysis.

All timestamps represent simulated time in seconds, prices are in integer ticks,
and quantities in integer shares.
"""
from orderbook import domain
import datetime
from typing import NamedTuple


class Accepted(NamedTuple):
    """
    Record of a new order that the book has accepted, copied as it was submitted.

    Attributes:
        message_seq: Number of the message that caused this event.
        timestamp: Simulated time in seconds.
        order_id: The ID of the order that was accepted.
        side: Whether it buys or sells.
        quantity: # of shares when the order was submitted.
        price: The limit price in ticks. None = Market Order.
        validity: How long the order stays alive.
        expiry: The last day of a GTD order. None for any other order.
        visible: The size of each visible slice. None if not an iceberg.
        trigger: The price in ticks that triggers a stop order. None if not a stop order.

    """
    message_seq: int
    timestamp: float
    order_id: int
    side: domain.Side
    quantity: int
    price: int | None
    validity: domain.Validity
    expiry: datetime.date | None
    visible: int | None
    trigger: int | None


class Trade(NamedTuple):
    """
    Record of an execution between two orders.

    Attributes:
        message_seq: Number of the message that caused this event.
        timestamp: Simulated time in seconds.
        price: The trade price in ticks.
        quantity: # of shares traded.
        aggressor_side: The side of the incoming order.
        aggressor_id: The ID of the incoming order, which caused the trade.
        resting_id: The ID of the order that was waiting in the book.

    """
    message_seq: int
    timestamp: float
    price: int
    quantity: int
    aggressor_side: domain.Side
    aggressor_id: int
    resting_id: int


class Cancelled(NamedTuple):
    """
    Record of an order cancellation.

    Attributes:
        message_seq: Number of the message that caused this event.
        timestamp: Simulated time in seconds.
        order_id: The ID of the order that was cancelled.
        cancelled_quantity: # of shares that were cancelled.
        reason: Why the order was cancelled.

    """
    message_seq: int
    timestamp: float
    order_id: int
    cancelled_quantity: int
    reason: domain.CancelReason


class Amended(NamedTuple):
    """
    Record of a modification to an existing order.

    Attributes:
        message_seq: Number of the message that caused this event.
        timestamp: Simulated time in seconds.
        order_id: The ID of the order that was changed.
        old_price: The limit price before, in ticks, or None if there was none.
        new_price: The limit price after, in ticks, or None if there is none.
        old_remaining: # of shares left to trade before.
        new_remaining: # of shares left to trade after.

    """
    message_seq: int
    timestamp: float
    order_id: int
    old_price: int | None
    new_price: int | None
    old_remaining: int
    new_remaining: int


class StopTriggered(NamedTuple):
    """
    Record of a stop order activation.

    Attributes:
        message_seq: Number of the message that caused this event.
        timestamp: Simulated time in seconds.
        order_id: The ID of the stop order that was triggered.
        trigger_price: The specified trigger price threshold, in ticks.
        last_price: The trade price that triggered the order, in ticks.
    """
    message_seq: int
    timestamp: float
    order_id: int
    trigger_price: int
    last_price: int


class IcebergReplenished(NamedTuple):
    """
    Record of a newly displayed iceberg order slice.

    Attributes:
        message_seq: Number of the message that caused this event.
        timestamp: Simulated time in seconds.
        order_id: The ID of the iceberg order.
        displayed_quantity: # of shares in the new visible slice.
        remaining_quantity: Total outstanding quantity, including both hidden and visible shares.
    """
    message_seq: int
    timestamp: float
    order_id: int
    displayed_quantity: int
    remaining_quantity: int


class Quote(NamedTuple):
    """
    Record of the best available bid and ask quotes.

    Attributes:
        message_seq: Number of the message that caused this event.
        timestamp: Simulated time in seconds.
        bid_price: The best bid in ticks, or None if there is no bid.
        bid_size: The visible shares at the best bid, or None.
        ask_price: The best ask in ticks, or None if there is no ask.
        ask_size: The visible shares at the best ask, or None.
    """
    message_seq: int
    timestamp: float
    bid_price: int | None
    bid_size: int | None
    ask_price: int | None
    ask_size: int | None

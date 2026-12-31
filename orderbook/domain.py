"""
Domain models and validation rules for the limit order book.

Defines order characteristics, validity instructions, cancellation
reasons and order-specific validation rules.

Prices are represented as integer ticks and monetary values in CHF centimes to avoid
floating-point precision errors.
"""
import dataclasses
import datetime
from enum import Enum

# To have integers comparing exactly, instead of floats
TICK_IN_CENTIMES = 2
MIN_ICEBERG_NOTIONAL_IN_CENTIMES = 1_000_000


# To set fixed allowed values and reduce risk of inconsistent strings
class Side(Enum):
    """Side of an order: buy (bid) or sell (ask)."""
    BUY = "buy"
    SELL = "sell"


class Validity(Enum):
    """Validity of an order: how long it stays alive."""
    DAY = "day"  # Until the end of the day
    GTD = "gtd"  # Good till date: until selected expiry date
    IOC = "ioc"  # Immediate or cancel: execute what is possible now, cancel the rest
    FAK = "ioc"  # Alias for IOC
    FOK = "fok"  # Fill or kill: execute everything and if not possible, cancel the entire order


class CancelReason(Enum):
    """Definition of possible reasons for order cancellations."""
    USER = "user"  # Trader cancellation request
    UNFILLED = "unfilled"  # IOC/FAK orders that cannot be fully fulfilled
    EXPIRED = "expired"  # Order that has reached its expiry


# To identify invalid orders before they enter the order book
# Exception inherited class to distinguish order validation errors from other errors
class InvalidOrderError(Exception):
    """Raised when an order breaks a rule."""


@dataclasses.dataclass(slots=True)  # Slots to reduce memory consumption and prevent creation of undeclared instance attributes
class Order:
    """
    Domain model of an order in the order book.

    Attributes:
        id: Order ID number that identifies the order.
        side: Whether to buy or sell.
        quantity: # of shares when the order was submitted.
        price: The limit price in ticks. None = Market Order.
        validity: How long the order stays alive.
        expiry: The last day of a GTD order. None for any other order.
        visible: The size of each visible slice. None if not an iceberg.
        trigger: The price in ticks that triggers a stop order. None if not a stop order.
        remaining: # of shares still left to trade.
    """

    id: int
    side: Side
    quantity: int
    price: int | None = None
    validity: Validity = Validity.DAY  # DAY as default when user does not specify
    expiry: datetime.date | None = None
    visible: int | None = None
    trigger: int | None = None
    remaining: int = dataclasses.field(init=False)  # Derived attribute

    def __post_init__(self) -> None:
        """Performs general and order-specific validations after initialization
        and sets the remaining quantity to the original submitted quantity.

        Raises:
            InvalidOrderError: If any order validation rule is violated.
        """
        # A method for each aspect of order validation (separation of concerns principle)
        self._check_positive_values()
        self._check_expiry()
        if self.is_iceberg:
            self._check_iceberg()
        if self.is_stop:
            self._check_stop()
        self.remaining = self.quantity

    def _check_positive_values(self) -> None:
        if self.quantity <= 0:
            raise InvalidOrderError("Quantity must be above 0")
        if self.price is not None and self.price <= 0:
            raise InvalidOrderError("Price must be above 0")
        if self.visible is not None and self.visible <= 0:
            raise InvalidOrderError("Visible quantity must be above 0")
        if self.trigger is not None and self.trigger <= 0:
            raise InvalidOrderError("Trigger price must be above 0")

    def _check_expiry(self) -> None:
        if self.validity is Validity.GTD and self.expiry is None:
            raise InvalidOrderError("A GTD order needs an expiry date")
        if self.validity is not Validity.GTD and self.expiry is not None:
            raise InvalidOrderError("Only a GTD order can have an expiry date")


# @property is used in order to recalculate the results every time they are accessed

    @property
    def is_iceberg(self) -> bool:
        """Whether only part of the order is visible."""
        return self.visible is not None

    @property
    def is_immediate(self) -> bool:
        """Whether the order must trade now and never wait in the book."""
        return self.validity in (Validity.IOC, Validity.FOK)

    def _check_iceberg(self) -> None:
        if self.price is None:
            raise InvalidOrderError("An iceberg order needs a limit price")
        if self.is_immediate:
            raise InvalidOrderError("An iceberg order cannot be IOC or FOK")
        if self.visible >= self.quantity:
            raise InvalidOrderError("Visible quantity must be smaller than the total quantity")

        notional_in_centimes = self.quantity * self.price * TICK_IN_CENTIMES
        if notional_in_centimes < MIN_ICEBERG_NOTIONAL_IN_CENTIMES:
            raise InvalidOrderError("An iceberg order must be worth at least CHF 10,000")

    @property
    def is_stop(self) -> bool:
        """Whether the order waits for a trigger price."""
        return self.trigger is not None

    def _check_stop(self) -> None:
        if self.is_immediate:
            raise InvalidOrderError("A stop order cannot be IOC or FOK")
        if self.is_iceberg:
            raise InvalidOrderError("A stop order cannot be an iceberg")

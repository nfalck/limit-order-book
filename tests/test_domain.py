import datetime
import pytest
from orderbook import domain

BUY = domain.Side.BUY
SELL = domain.Side.SELL
GTD = domain.Validity.GTD
IOC = domain.Validity.IOC
FOK = domain.Validity.FOK
EXPIRY = datetime.date(year=2029, month=10, day=29)  # What could possibly go wrong? :)


def test_limit_order():
    """Verify that a valid limit order is correctly initialized."""
    order = domain.Order(id=1, side=BUY, quantity=10, price=7500)

    assert order.price == 7500
    assert order.validity is domain.Validity.DAY
    assert order.remaining == 10


def test_market_order_has_no_price():
    """Verify that a market order has no specified limit price."""
    order = domain.Order(id=1, side=BUY, quantity=10)

    assert order.price is None


@pytest.mark.parametrize("validity", [IOC, FOK])  # Run same test twice through this list of values
def test_immediate_order(validity):
    """Verify that IOC and FOK orders are classified as immediate."""
    order = domain.Order(
        id=1, side=BUY, quantity=10, price=7500, validity=validity
    )

    assert order.is_immediate


def test_gtd_order_keeps_its_expiry():
    """Verify that a GTD order keeps its specified expiry date."""
    order = domain.Order(
        id=1, side=BUY, quantity=10, price=7500, validity=GTD, expiry=EXPIRY
    )

    assert order.expiry == EXPIRY


def test_iceberg_order():
    """Verify iceberg order classification and quantity initialization."""
    order = domain.Order(
        id=1, side=SELL, quantity=300, price=7501, visible=100
    )

    assert order.is_iceberg
    assert order.remaining == 300


def test_iceberg_minimum_notional_value():
    """Verify that an iceberg order with minimum notional value is accepted. Boundary value testing."""
    # 100 * 5000 ticks * 0.02 CHF = 10 000 CHF, minimum for iceberg order in SIX
    order = domain.Order(
        id=1, side=SELL, quantity=100, price=5000, visible=10
    )

    assert order.is_iceberg


def test_stop_loss_and_stop_limit():
    """Verify that stop loss and stop limit orders are correctly classified as stop orders."""
    stop_loss = domain.Order(id=1, side=SELL, quantity=5, trigger=7498)
    stop_limit = domain.Order(
        id=2, side=SELL, quantity=5, price=7490, trigger=7498
    )
    assert stop_loss.is_stop
    assert stop_limit.is_stop


def test_fak_is_alias_for_ioc():
    """Verify that FAK is alias for IOC."""
    assert domain.Validity.FAK is domain.Validity.IOC


# Cases of invalid orders and part of the error message that we expect
# Checking the message proves the order was rejected for the right reason
INVALID_ORDERS = [
    (dict(quantity=0), "Quantity must be above 0"),
    (dict(quantity=-5), "Quantity must be above 0"),
    (dict(quantity=10, price=0), "Price must be above 0"),
    (dict(quantity=300, price=7500, visible=0), "Visible quantity must be above 0"),
    (dict(quantity=10, trigger=0), "Trigger price must be above 0"),
    (dict(quantity=10, price=7500, validity=GTD), "A GTD order needs an expiry date"),
    (dict(quantity=10, price=7500, expiry=EXPIRY), "Only a GTD order can have an expiry date"),
    (dict(quantity=300, visible=100), "An iceberg order needs a limit price"),
    (
        dict(quantity=300, price=7500, visible=100, validity=IOC),
        "An iceberg order cannot be IOC or FOK",
    ),
    (
        dict(quantity=300, price=7500, visible=100, validity=FOK),
        "An iceberg order cannot be IOC or FOK",
    ),
    (dict(quantity=300, price=7500, visible=300), "Visible quantity must be smaller than the total quantity"),
    (dict(quantity=99, price=5000, visible=10), "An iceberg order must be worth at least CHF 10,000"),
    (
        dict(quantity=10, trigger=7498, validity=IOC),
        "A stop order cannot be IOC or FOK",
    ),
    (
        dict(quantity=10, trigger=7498, validity=FOK),
        "A stop order cannot be IOC or FOK",
    ),
    (
        dict(quantity=300, price=7500, visible=100, trigger=7498),
        "A stop order cannot be an iceberg",
    ),
]


@pytest.mark.parametrize("details, message", INVALID_ORDERS)  # a test for each case in INVALID_ORDERS
def test_invalid_order_is_rejected(details, message):
    with pytest.raises(domain.InvalidOrderError, match=message):
        domain.Order(id=1, side=BUY, **details)

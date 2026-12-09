"""Domain exceptions for OrderFlow."""


class OrderFlowError(Exception):
    """Base domain exception."""


class SkuNotFoundError(OrderFlowError):
    """Raised when an unknown SKU is referenced."""


class InsufficientStockError(OrderFlowError):
    """Raised when available inventory cannot satisfy requested quantity."""


class OrderNotFoundError(OrderFlowError):
    """Raised when an order ID does not exist."""


class InvalidOrderTransitionError(OrderFlowError):
    """Raised when an invalid state transition is requested."""

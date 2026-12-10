"""Logger initialization."""

import typing

import loguru


def _get_logger() -> loguru.Logger:
    """Logger factory."""
    return loguru.logger


logger: typing.Final[loguru.Logger] = _get_logger()

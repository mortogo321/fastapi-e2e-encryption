import logging
import logging.config
import re

# The first part finds the ID of a record, which can stay. The second one finds 13 or more digits,
# and between them everything that parse_national_id() accepts. In an address, a space is %20 or +.
NUMBERS = re.compile(r"([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})|\d(?:(?:[\s+-]|%20)*\d){12,}")


class SafeFormatter(logging.Formatter):
    """Hides national IDs, in case that a message or an error ever contains one."""

    def format(self, record: logging.LogRecord) -> str:
        return NUMBERS.sub(lambda match: match[1] or "[hidden number]", super().format(record))


def set_up_logs(level: str) -> None:
    # Otherwise Python reports a wrong log call with all its values, and without the formatter
    logging.raiseExceptions = False
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "safe": {"()": SafeFormatter, "format": "%(levelname)s %(name)s: %(message)s"}
            },
            "handlers": {"console": {"class": "logging.StreamHandler", "formatter": "safe"}},
            "root": {"level": level, "handlers": ["console"]},
            # uvicorn brings handlers that do not hide anything. This also removes those of the
            # loggers below it, like uvicorn.access.
            "loggers": {"uvicorn": {"handlers": [], "propagate": True}},
        }
    )

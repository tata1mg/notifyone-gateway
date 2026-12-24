from enum import Enum


class ProcessingType(str, Enum):
    SYNC = "SYNC"
    ASYNC = "ASYNC"
    UNKNOWN = "UNKNOWN"

    def __str__(self):
        return self.value

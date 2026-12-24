from enum import Enum


class NotificationRequestLogStatus(str, Enum):
    NEW = "NEW"
    INITIATED = "INITIATED"
    FAILED = "FAILED"
    SUCCESS = "SUCCESS"
    USER_OPT_OUT = "USER_OPT_OUT"
    NOT_ELIGIBLE = "NOT_ELIGIBLE"

    def __str__(self):
        return self.value

from enum import Enum


class EventPriority(Enum):
    CRITICAL = 'critical'
    HIGH = 'high'
    MEDIUM = 'medium'
    LOW = 'low'

    @classmethod
    def _missing_(cls, _value):
        return cls.LOW
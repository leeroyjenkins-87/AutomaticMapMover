"""Extensions for Active Modification Monitor (see base.py for how to add one)."""
from .base import Extension
from .rocket_league import RocketLeagueExtension

# Every available extension, in the order shown under Menu > Extensions
ALL = [
    RocketLeagueExtension(),
]

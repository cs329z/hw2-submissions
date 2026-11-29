# --------------------------------------------------------------------------- configuration loading
import json as _json
import os as _os

_DEFAULT = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__))), "config", "venue.json")
_Core = Exchange


def _load(config):
    if config is None:
        config = _DEFAULT
    if isinstance(config, (str, _os.PathLike)):
        with open(config, encoding="utf-8") as handle:
            config = _json.load(handle)
    return copy.deepcopy(config)


class Exchange(_Core):
    def __init__(self, config=None):
        super().__init__(_load(config))

    @classmethod
    def restore(cls, config, state):
        return super().restore.__func__(cls, _load(config), state)


__all__ = ["Exchange"]

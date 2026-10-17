from vocbee.sources.base import RawEntry, SourceAdapter
from vocbee.sources.candidates import CandidatesAdapter
from vocbee.sources.cefrj import CefrjAdapter
from vocbee.sources.openjam import OpenjamAdapter

ADAPTERS: dict[str, type] = {
    "cefrj": CefrjAdapter,
    "openjam": OpenjamAdapter,
    "candidates": CandidatesAdapter,
}


def get_adapter(name: str) -> SourceAdapter:
    try:
        return ADAPTERS[name]()
    except KeyError:
        raise ValueError(f"Unknown source adapter: {name!r}") from None


__all__ = ["RawEntry", "SourceAdapter", "get_adapter", "ADAPTERS"]

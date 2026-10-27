from wabeely.sources.base import RawEntry, SourceAdapter
from wabeely.sources.candidates import CandidatesAdapter
from wabeely.sources.cefrj import CefrjAdapter
from wabeely.sources.openjam import OpenjamAdapter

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

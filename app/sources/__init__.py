import yaml

from app.sources.base import Source
from app.sources.greenhouse import GreenhouseSource
from app.sources.lever import LeverSource

REGISTRY = {"greenhouse": GreenhouseSource, "lever": LeverSource}


def load_sources(path: str) -> list[Source]:
    with open(path) as f:
        cfg = yaml.safe_load(f) or {}
    sources: list[Source] = []
    for kind, entries in cfg.items():
        cls = REGISTRY.get(kind)
        if cls is None:
            raise ValueError(f"Unknown source type '{kind}' in {path}")
        for e in entries or []:
            sources.append(cls(token=e["token"], company=e.get("name")))
    return sources

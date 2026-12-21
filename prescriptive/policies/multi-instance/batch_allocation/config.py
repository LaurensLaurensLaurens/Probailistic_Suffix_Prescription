"""Einstellungen des Planers aus config.yaml; unbekannte oder unsinnige Werte sind ein Fehler."""
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import yaml

FOLDER = Path(__file__).resolve().parents[1]
PROJECT = FOLDER.parents[2]


@dataclass(frozen=True)
class Config:
    samples: int = 100
    base_events: int = 10
    max_extra_events: int = 40
    min_count: int = 70
    start_quantile: float = 0.10
    end_quantile: float = 0.90
    max_attempts: int = 2000
    seed: int = 0
    device: str = "auto"
    chunk_rows: int = 40000
    solver_seconds: float = 60.0
    mip_rel_gap: float = 1e-6
    tie_break_eur: float = 1e-7
    checkpoint: str = ""
    rates: str = "rates_bpic17.yaml"

    def __post_init__(self):
        if not 0 < self.min_count <= self.samples:
            raise ValueError("min_count muss zwischen 1 und samples liegen")
        if not 0 <= self.start_quantile < self.end_quantile <= 1:
            raise ValueError("Es muss 0 <= start_quantile < end_quantile <= 1 gelten")
        if self.base_events < 1 or self.max_extra_events < 0 or self.max_attempts < self.samples:
            raise ValueError("base_events >= 1, max_extra_events >= 0 und max_attempts >= samples erwartet")

    @property
    def checkpoint_path(self) -> Path:
        return (PROJECT / self.checkpoint).resolve()

    @property
    def rates_path(self) -> Path:
        return (FOLDER / self.rates).resolve()

    def to_dict(self):
        return asdict(self)


def load_config(path=None, **overrides) -> Config:
    values = yaml.safe_load(Path(path or FOLDER / "config.yaml").read_text(encoding="utf-8")) or {}
    values.update(overrides)
    unknown = set(values) - {field.name for field in fields(Config)}
    if unknown:
        raise ValueError(f"Unbekannte Einstellungen: {', '.join(sorted(unknown))}")
    return Config(**values)

"""
Datenverträge. Zeiten sind Sekunden seit 1970 (naive UTC, die Zeitbasis der Engine), Dauern für Kosten Stunden.
Ein Schlüssel ist (Fall, Arbeitsschritt, Vorkommen); das Vorkommen zählt jede Bindung (start/resume) ab Fallbeginn.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

Key = Tuple[str, str, int]

FORECAST, REQUESTED, RUNNING = "prognostiziert", "angefordert", "laufend"


@dataclass(frozen=True)
class Request:
    """Eine bekannte Anfrage (start/resume ist fällig, der Fall braucht jetzt jemanden)."""
    case_id: str
    activity: str
    lifecycle: str
    since: float


@dataclass(frozen=True)
class Binding:
    """Eine laufende Work Session. resource None: Systemschritt, bindet keinen Mitarbeiter."""
    activity: str
    resource: Optional[str]
    since: float


@dataclass(frozen=True)
class CaseState:
    """Beobachtbarer Zustand eines Falls. counts: Bindungen je Arbeitsschritt bis jetzt, laufende eingeschlossen."""
    case_id: str
    prefix: Tuple[dict, ...]
    last_time: float
    counts: Dict[str, int]
    running: Tuple[Binding, ...] = ()
    request: Optional[Request] = None
    # Schon zugeteilter Beginn, dessen Event die Engine im selben Augenblick noch schreibt: (Arbeitsschritt, Lifecycle)
    committed: Optional[Tuple[str, str]] = None


@dataclass(frozen=True)
class StateSnapshot:
    now: float
    cases: Tuple[CaseState, ...]
    busy: Dict[str, Tuple[str, str, float]]  # Mitarbeiter -> (Fall, Arbeitsschritt, seit)
    trigger: Optional[Request]  # die Anfrage, die den Batch auslöst
    version: int  # Zahl der Events im Log der Engine


@dataclass(frozen=True)
class SessionSample:
    activity: str
    occurrence: int
    start: float
    end: Optional[float]  # None: abgeschnitten, kein Ende bis zum Limit
    release: str  # suspend, complete, ate_abort, withdraw, EOS oder "abgeschnitten"
    known: bool  # lief schon oder war schon angefordert


@dataclass
class CaseForecast:
    case_id: str
    samples: List[List[SessionSample]]  # je gültigem Suffix seine Sessions
    attempts: int = 0
    degraded: bool = False  # weniger als die verlangten gültigen Suffixe


@dataclass
class DemandItem:
    key: Key
    kind: str
    count: int
    start: float
    end: float
    mean_hours: float
    fixed_resource: Optional[str] = None
    truncated: int = 0
    flags: Tuple[str, ...] = ()
    start_p90: Optional[float] = None
    eligible: List[str] = field(default_factory=list)

    @property
    def case_id(self):
        return self.key[0]

    @property
    def activity(self):
        return self.key[1]

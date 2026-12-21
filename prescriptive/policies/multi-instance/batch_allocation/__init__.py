"""
Globale, batchweise Ressourcenoptimierung aus PSP-Suffixen (Spezifikation v2.2). Der Ordner heißt multi-instance und ist
wegen des Bindestrichs kein Python-Paket; Skripte nehmen ihn in sys.path auf und importieren batch_allocation.

    config.py     Einstellungen (config.yaml)
    contracts.py  Datenverträge (StateSnapshot, SessionSample, DemandItem, ...)
    adapter.py    liest den beobachtbaren Zustand der Engine, ändert nichts am Simulator
    sampler.py    Suffixe aus dem PSP, mit Fortsetzung offener Sessions und Wiederverwendung je Fall
    sessions.py   Work Sessions aus Events (Lifecycle-Parser, Vorkommensschlüssel)
    demand.py     70-%-Filter und Karte aus P10-Start, P90-Ende und mittlerer Dauer
    bilp.py       BILP, hart und lexikografisch (erst Abdeckung, dann Kosten)
    planner.py    ein Batch: Zustand -> Suffixe -> Karte -> Zuordnung
    rates.py      Stundensätze je Mitarbeiter

Stand: Karte und BILP. Batch-Ausführung im laufenden Simulator (allocate, Trigger) folgt erst nach der Abdeckungsmessung.
"""

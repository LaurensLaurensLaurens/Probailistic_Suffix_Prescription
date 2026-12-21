"""Basis auf dem doppelten v3-Log (2026-12-01, Nutzer: „über Nacht … das Basismodell auf dem vierfachen Eventlog trainieren“, nach dem
Hinweis auf den Speicher: „dann mach halt doppelten“).

Alle Prefixe von 64k Fällen kodiert der Loader nicht auf einmal (21.11.: MemoryError schon beim 2-fachen Log, Spitze ≈ 52 GB; Grenze
56 GB je Prozess), und Zusammenfügen + Gewichten der Wahlpunkt-Proben legten den Datensatz je einmal doppelt an. Neu daher TRAIN
load_share / --load-share s mit --load-chunks N ohne only_points: in N Stücken von Fällen kodieren, je Stück alle Proben am Options-Event
eines Wahlpunkts behalten (im Training gleich point_weight-mal, wie _weight_points) und von den übrigen Prefixen den Anteil s (s = 1:
alle), dann Tensor für Tensor zusammenfügen und die Stücke dabei freigeben (Spitze ≈ Datensatz + ein Tensor). fit gewichtet danach nicht
noch einmal. Dazu _point_hits (die Trefferberechnung aus _weight_points herausgezogen, _weight_points sonst unverändert).

Aufruf im Ordner process-simulation-engine:
  .venv/bin/python <dieses Skript> referenz   vor dem Anwenden: _weight_points auf einem kleinen Log festhalten (referenz.json)
  .venv/bin/python <dieses Skript> anwenden   Änderungen in psp_model.py / train_psp_real.py (Sicherungen in sicherung/)
  .venv/bin/python <dieses Skript> pruefen    nach dem Anwenden: _weight_points wie referenz.json; Stücke mit s = 1 gleich wie ohne
                                              Stücke (gleiche Proben), mit Gewicht 3 gleich wie _weight_points(…, 3); mit s = 0,25 alle
                                              Wahlpunkt-Proben und ≈ 25 % der übrigen
  .venv/bin/python <dieses Skript> zurueck    Sicherungen zurückspielen
"""
import json
from pathlib import Path
import shutil
import sys
import warnings

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
P = ROOT/"prescriptive"
DATEIEN = {"psp_model.py": P/"estimators/psp_model.py", "train_psp_real.py": P/"scripts/train_psp_real.py"}
BASIS = P/"models/psp_model_durchlaufzeit_simv3_s60_zaehler_zeit_tf1.pkl"
L4 = P/"scripts/results_100k/sim_basis_20261123/log_x4_basisvokabular.pkl"

RUMPF_ALT = '''        from interventions import option_token
        names = [entry[0] for entry in train.all_categories[0]]
        activity = train.categorical_tensors[names.index(ACTIVITY)]
        ids = train.all_categories[0][names.index(ACTIVITY)][2]
        last = train.encoder_decoder.window_size - train.encoder_decoder.min_suffix_size - 1

        def token(name, lifecycle):  # Nummern des Tokens (gap_tokens: mit jeder Abstandsklasse)
            base = f"{name}|{lifecycle}" if self.lifecycle_tokens else name
            if self.gap_tokens():
                return torch.tensor([number for label, number in ids.items() if self._split_gap_token(label)[0] == base], dtype=activity.dtype)
            return torch.tensor([ids.get(base, -1)], dtype=activity.dtype)

        hit = torch.zeros(len(train), dtype=torch.bool)
        nur_punkte = self.params.get("only_point_names")  # 2026-11-22: ein Netz je Wahlpunkt und Option (nur Proben dieser Punkte)
        for point in self.points.values():
            if nur_punkte and point.name not in set(nur_punkte):
                continue
            if point.kind == "control_flow":
                kept = [option for option in point.options if keep is None or option_token(option) in set(keep)]
                if not kept:
                    continue
                options = torch.cat([token(*option_token(option).split("|")) for option in kept])
                decision = token(point.activity, point.lifecycle)
                hit |= torch.isin(activity[:, last], options) & torch.isin(activity[:, last - 1], decision)
                if self.option_in_decoder() or self.option_in_encoder():  # die Option als erstes Event des Suffix
                    hit |= torch.isin(activity[:, last + 1], options) & torch.isin(activity[:, last], decision)
            elif keep is None:
                hit |= torch.isin(activity[:, last], token(point.activity, point.lifecycle))
'''

NEUE_FUNKTIONEN = '''    def _chunked_share(self, loader, kind, chunks, share, keep, weight=1):
        """
        load_share (2026-12-01, basis_x2_20261201): den Datensatz kind ("train" / "val") des Loaders in chunks Stücken von Fällen kodieren,
        je Stück alle Proben am Options-Event eines Wahlpunkts (_point_hits) weight-mal (wie _weight_points) und von den übrigen Prefixen
        den Anteil share (gelost, Saat aus seed, Stück und kind) behalten; dann Tensor für Tensor zusammenfügen und die Stücke dabei
        freigeben (Spitze ≈ Datensatz + ein Tensor statt doppelt). share = 1, weight = 1: dieselben Proben wie get_dataset; weight w: wie
        _weight_points(get_dataset, w) (jeweils bis auf die Reihenfolge).
        """
        from event_log_loader.new_event_log_loader_v2 import EventLogDataset
        df = loader.get_encoded_dataframe(kind)
        spalte = loader.encoder_decoder.case_name
        faelle = df[spalte].drop_duplicates().to_numpy()
        teile, kategorien = [], None
        for i, stueck in enumerate(np.array_split(faelle, chunks)):
            bundle, cats, statics = loader.encoder_decoder.encode_df(df[df[spalte].isin(set(stueck.tolist()))])
            ds = EventLogDataset(bundle, cats, statics, loader.encoder_decoder)
            del bundle
            hit = self._point_hits(ds, keep).numpy()
            rng = np.random.default_rng([int(self.seed), i, 0 if kind == "train" else 1])
            behalten = hit | (rng.random(len(ds)) < share)
            index = np.flatnonzero(behalten).tolist() + np.flatnonzero(hit).tolist() * (max(int(weight), 1) - 1)
            teil = ds.subset(index)
            del ds
            if kategorien is None:
                kategorien = (teil.all_categories, teil.all_static_categories)
            elif teil.all_categories != kategorien[0] or teil.all_static_categories != kategorien[1]:
                raise ValueError("load_share: Kategorien der Stücke verschieden")
            teile.append({"categorical": list(teil.categorical_tensors), "continuous": list(teil.continuous_tensors),
                          "eos_padding": teil.eos_padding, "zero_padding": teil.zero_padding, "case_ids": teil.case_ids,
                          "static_categorical": teil.static_categorical_tensor, "static_continuous": teil.static_continuous_tensor,
                          "markings": teil.prefixes_petri_net_marking})
            del teil
            print(f"PSP load_share {kind}: Stück {i + 1}/{chunks}, {len(stueck):,} Fälle, {len(index):,} Proben aus {len(hit):,} "
                  f"({int(hit.sum()):,} am Options-Event, je {max(int(weight), 1)}-mal; von den übrigen Anteil {share})", flush=True)

        def zusammen(name, k=None):  # Teile eines Tensors einsammeln, aus den Stücken lösen, zusammenfügen, Teile freigeben
            stuecke = []
            for t in teile:
                if k is None:
                    stuecke.append(t[name])
                    t[name] = None
                else:
                    stuecke.append(t[name][k])
                    t[name][k] = None
            ganz = torch.cat(stuecke)
            del stuecke
            return ganz

        bundle = {"categorical": [zusammen("categorical", k) for k in range(len(teile[0]["categorical"]))],
                  "continuous": [zusammen("continuous", k) for k in range(len(teile[0]["continuous"]))],
                  "eos_padding": zusammen("eos_padding"), "zero_padding": zusammen("zero_padding"),
                  "case_ids": tuple(c for t in teile for c in t["case_ids"]),
                  "static_categorical": zusammen("static_categorical"), "static_continuous": zusammen("static_continuous")}
        ganz = EventLogDataset(bundle, kategorien[0], kategorien[1], loader.encoder_decoder)
        ganz.prefixes_petri_net_marking = [m for t in teile for m in t["markings"]]
        return ganz

    def _point_hits(self, train, keep=None):
        """Je Probe von train: endet ihr Prefix am Options-Event eines Wahlpunkts (bool-Tensor)? Aus _weight_points (2026-12-01)."""
''' + RUMPF_ALT + '''        return hit

'''

AENDERUNGEN = [
    ("psp_model.py",
     '''        chunks = int(self.params.get("load_chunks") or 1)
        if chunks > 1 and not (self.params.get("only_points", False) and self.params.get("only_points_validation", False)):
            raise ValueError("load_chunks: nur mit only_points und only_points_validation (sonst wären alle Prefixe nötig)")

        def datasets(loader):
            if chunks == 1:
                return loader.get_dataset("train"), loader.get_dataset("val")
''',
     '''        chunks = int(self.params.get("load_chunks") or 1)
        share = self.params.get("load_share")  # 2026-12-01: alle Prefixe in Stücken laden (von den Nicht-Wahlpunkt-Proben Anteil share)
        if share is not None and (chunks <= 1 or self.params.get("only_points", False) or not 0.0 < float(share) <= 1.0):
            raise ValueError("load_share: Anteil in (0, 1], nur mit load_chunks > 1 und ohne only_points")
        if chunks > 1 and share is None and not (self.params.get("only_points", False) and self.params.get("only_points_validation", False)):
            raise ValueError("load_chunks: nur mit only_points und only_points_validation oder mit load_share (sonst wären alle Prefixe nötig)")

        def datasets(loader):
            if chunks == 1:
                return loader.get_dataset("train"), loader.get_dataset("val")
            if share is not None:  # 2026-12-01 (basis_x2_20261201): Training schon je Stück mit point_weight gewichtet
                return (self._chunked_share(loader, "train", chunks, float(share), keep, self.params.get("point_weight", 1)),
                        self._chunked_share(loader, "val", chunks, float(share), keep, 1))
'''),
    ("psp_model.py",
     '''        train, weighted = self._weight_points(train, self.params.get("point_weight", 1), only=self.params.get("only_points", False), keep=keep)
''',
     '''        if share is not None:  # 2026-12-01: _chunked_share hat schon gewichtet (keine zweite Kopie des Datensatzes)
            weighted = int(self._point_hits(train, keep).sum()) // max(int(self.params.get("point_weight", 1)), 1)
        else:
            train, weighted = self._weight_points(train, self.params.get("point_weight", 1), only=self.params.get("only_points", False), keep=keep)
'''),
    # erst den Rumpf von _weight_points ersetzen, dann die neuen Funktionen davor einfügen (sonst stünde der alte Rumpf zweimal da)
    ("psp_model.py", RUMPF_ALT + '''        chosen = torch.nonzero(hit).reshape(-1).tolist()''',
     '''        hit = self._point_hits(train, keep)  # 2026-12-01: Trefferberechnung nach _point_hits verschoben (unverändert)
        chosen = torch.nonzero(hit).reshape(-1).tolist()'''),
    ("psp_model.py", '''    def _weight_points(self, train, weight, only=False, keep=None):''',
     NEUE_FUNKTIONEN + '''    def _weight_points(self, train, weight, only=False, keep=None):'''),
    ("train_psp_real.py",
     '''    parser.add_argument("--vocab-from", default=None,''',
     '''    parser.add_argument("--load-share", type=float, default=None,
                        help="mit --load-chunks ohne --only-points: alle Prefixe in Stücken laden, alle Wahlpunkt-Proben behalten und von den "
                             "übrigen diesen Anteil (1 = alle; Speicher, z. B. 2-facher Simulator-Log; psp_model load_share, 2026-12-01)")
    parser.add_argument("--vocab-from", default=None,'''),
    ("train_psp_real.py",
     '''    if args.load_chunks:
        params["load_chunks"] = args.load_chunks
''',
     '''    if args.load_chunks:
        params["load_chunks"] = args.load_chunks
    if args.load_share is not None:
        params["load_share"] = args.load_share
'''),
]


def ersetzt():
    texte = {k: p.read_text() for k, p in DATEIEN.items()}
    for datei, alt, neu in AENDERUNGEN:
        n = texte[datei].count(alt)
        if n != 1:
            sys.exit(f"ABBRUCH: Stelle in {datei} {n}-mal gefunden: {alt[:80]!r}")
        texte[datei] = texte[datei].replace(alt, neu)
    return texte


def anwenden():
    texte = ersetzt()
    (HERE/"sicherung").mkdir(exist_ok=True)
    for k, p in DATEIEN.items():
        ziel = HERE/"sicherung"/f"{k}.vor_load_share.bak"
        if not ziel.exists():
            shutil.copy2(p, ziel)
        p.write_text(texte[k])
    print("ANGEWENDET", ", ".join(DATEIEN))


def zurueck():
    for k, p in DATEIEN.items():
        shutil.copy2(HERE/"sicherung"/f"{k}.vor_load_share.bak", p)
    print("ZURÜCK")


def klein(n=400):
    """Basis-Modell und Loader auf den ersten n Fällen des 4-fachen Logs, Aufteilung wie in fit."""
    import numpy as np
    import pandas as pd
    import torch
    sys.path.insert(0, str(ROOT))
    from prescriptive.estimators.psp_model import PSPModel, _vocabulary_from, CASE, TIMESTAMP
    from event_log_loader.new_event_log_loader_v2 import EventLogLoader
    m = PSPModel.load(str(BASIS))
    L = pd.read_pickle(L4)
    faelle = np.sort(L[CASE].astype(str).unique())[:n]
    log = L[L[CASE].astype(str).isin(set(faelle))].sort_values([CASE, TIMESTAMP], kind="stable")
    np.random.seed(m.seed)
    torch.manual_seed(m.seed)
    ctx = _vocabulary_from(str(BASIS))
    ctx.__enter__()
    loader = EventLogLoader(event_log_location=m.view(log), event_log_properties=m.properties())
    return m, loader, ctx


def schluessel(ds):
    import numpy as np
    import torch
    g = torch.Generator().manual_seed(0)
    k = torch.zeros(len(ds), dtype=torch.float64)
    for t in list(ds.categorical_tensors) + list(ds.continuous_tensors) + [ds.eos_padding, ds.zero_padding]:
        t = t.reshape(len(ds), -1).double()
        k += (t * torch.rand(t.shape[1], generator=g, dtype=torch.float64)).sum(1)
    return np.sort(k.numpy())


def gleich(a, b):
    import numpy as np
    return len(a) == len(b) and np.allclose(schluessel(a), schluessel(b), rtol=0, atol=1e-6)


def kennzahlen(m, train):
    import numpy as np
    gew, n = m._weight_points(train, 3)
    nur, n2 = m._weight_points(train, 1, only=True)
    return {"n": len(train), "gewichtet": len(gew), "treffer": n, "nur": len(nur), "treffer_nur": n2,
            "schluessel_gewichtet": float(np.sum(schluessel(gew))), "schluessel_nur": float(np.sum(schluessel(nur)))}


def referenz():
    m, loader, _ = klein()
    r = kennzahlen(m, loader.get_dataset("train"))
    (HERE/"referenz.json").write_text(json.dumps(r, indent=1))
    print("REFERENZ", r)


def pruefen():
    import numpy as np
    m, loader, _ = klein()
    train, val = loader.get_dataset("train"), loader.get_dataset("val")
    ref = json.loads((HERE/"referenz.json").read_text())
    neu = kennzahlen(m, train)
    fehler = []
    for k, v in ref.items():
        if not np.isclose(v, neu[k], rtol=1e-12, atol=1e-6):
            fehler.append(f"_weight_points {k}: vorher {v}, nachher {neu[k]}")
    if int(m._point_hits(train).sum()) != ref["treffer"]:
        fehler.append("_point_hits ≠ Treffer von _weight_points")
    for kind, ds in (("train", train), ("val", val)):
        t_ds = int(m._point_hits(ds).sum())
        if t_ds == 0:
            fehler.append(f"{kind}: keine Treffer im kleinen Log (Test ohne Aussage)")
        voll = m._chunked_share(loader, kind, 3, 1.0, None, 1)
        if not gleich(voll, ds):
            fehler.append(f"{kind}: Stücke mit Anteil 1 ≠ ohne Stücke ({len(voll)} vs {len(ds)})")
        gew = m._chunked_share(loader, kind, 3, 1.0, None, 3)
        if not gleich(gew, m._weight_points(ds, 3)[0]):
            fehler.append(f"{kind}: Stücke mit Gewicht 3 ≠ _weight_points(…, 3) ({len(gew)})")
        if len(voll.case_ids) != len(voll) or len(voll.prefixes_petri_net_marking) != len(voll):
            fehler.append(f"{kind}: case_ids / markings passen nicht zur Probenzahl")
        teil = m._chunked_share(loader, kind, 3, 0.25, None, 1)
        t_teil = int(m._point_hits(teil).sum())
        uebrige, erwartet = len(teil) - t_teil, 0.25 * (len(ds) - t_ds)
        sd = np.sqrt((len(ds) - t_ds) * 0.25 * 0.75)
        if t_teil != t_ds or abs(uebrige - erwartet) > 5 * sd + 1:
            fehler.append(f"{kind}: Anteil 0,25: Treffer {t_teil} vs {t_ds}, übrige {uebrige} vs erwartet {erwartet:.0f} ± {sd:.0f}")
        print(f"{kind}: {len(ds):,} Proben ({t_ds:,} Treffer); Stücke Anteil 1: {len(voll):,}; Gewicht 3: {len(gew):,}; "
              f"Anteil 0,25: {len(teil):,} ({t_teil:,} Treffer, übrige {uebrige:,} ≈ {erwartet:.0f})", flush=True)
    print("PRÜFUNG", "OK" if not fehler else "FEHLER\n  " + "\n  ".join(fehler))
    sys.exit(0 if not fehler else 1)


def trocken():
    import py_compile
    import tempfile
    texte = ersetzt()
    with tempfile.TemporaryDirectory(dir=HERE) as d:
        for k, t in texte.items():
            (Path(d)/k).write_text(t)
            py_compile.compile(str(Path(d)/k), doraise=True)
    print("TROCKEN OK", {k: t.count("def _point_hits") for k, t in texte.items()})


if __name__ == "__main__":
    {"referenz": referenz, "anwenden": anwenden, "pruefen": pruefen, "zurueck": zurueck, "trocken": trocken}[sys.argv[1]]()

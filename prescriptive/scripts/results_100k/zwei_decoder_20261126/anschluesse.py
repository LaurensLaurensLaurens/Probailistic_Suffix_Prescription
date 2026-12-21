"""Anschlüsse der zwei Decoder in psp_model.py und train_psp_real.py (2026-11-26).

Vorbereitet, während ED25 / ED50 / ED0 und ihre Prüfreihen liefen (die starten laufend neue Prozesse, die psp_model importieren; die
geteilten Dateien werden erst danach geändert). Jede Ersetzung braucht genau einen Treffer.
  pruefen   nur nachsehen, ob alle Stellen eindeutig gefunden werden (ändert nichts)
  anwenden  Sicherungen nach sicherung/ (md5 in sicherung/md5.txt), dann ersetzen
Ohne two_decoders bleibt alles wie vorher: einzige Änderung im Ziehen ist der Aufruf der Zeitköpfe über _time_heads, der für Netze
ohne Zeit-Decoder genau decoder.numeric_prediction(hidden[0], …) aufruft.
"""
import hashlib
from pathlib import Path
import shutil
import sys

HERE = Path(__file__).resolve().parent
P = HERE.parents[2]
PSP = P/"estimators/psp_model.py"
TRAIN = P/"scripts/train_psp_real.py"

PSP_EDITS = [
    ("Kopf: two_decoders",
     "#   Ziehen bleiben unverändert (beim Ziehen und in der Validierung wird nie maskiert). Standard 0 = aus.\n",
     "#   Ziehen bleiben unverändert (beim Ziehen und in der Validierung wird nie maskiert). Standard 0 = aus.\n"
     "# - two_decoders (2026-11-26, estimators/zwei_decoder.py): eigener Zeit-Decoder neben dem Event-Decoder. \"frozen\" (Standard bei\n"
     "#   True): Encoder eingefroren; \"event\": Encoder lernt nur über den Event-Verlust. Der Event-Decoder lernt nur über den Event-\n"
     "#   Verlust, der Zeit-Decoder (Kopie des Decoders beim Anlegen, nach dem Warmstart) nur über den Zeitverlust; feste\n"
     "#   Aufgabengewichte statt GradNorm (die Aufgaben teilen keine lernenden Gewichte), Clipping je Decoder. Ziehen: Event aus dem\n"
     "#   Event-Decoder, Zeiten aus dem Zeit-Decoder zu diesem Event (_time_heads). Nur mit time_on_event; nicht mit head_only,\n"
     "#   static_only, route_gradients, sequence_loss, remaining_head, decoder_context, static_in_decoder. time_input_dropout:\n"
     "#   Eingabe-Dropout des Zeit-Decoders (Standard 0; input_dropout gilt für den Event-Decoder). Loss Attenuation, Dropout-Masken\n"
     "#   (eigene je Decoder) und das Ziehen mit Event und Zeit je Schritt bleiben. Ohne two_decoders unverändert.\n"),
    ("Hilfsfunktion _time_heads",
     "def _new_remaining_head(hidden_size):\n",
     "def _time_heads(net, hidden, event_ids):\n"
     "    \"\"\"Zeitköpfe zum gezogenen Event (draw_cases, _keyed_draw); mit zwei Decodern (zwei_decoder.py) aus dem Zeit-Decoder.\"\"\"\n"
     "    if getattr(net, \"time_decoder\", None) is not None:\n"
     "        return net.time_prediction(event_ids)\n"
     "    return net.decoder.numeric_prediction(hidden[0], event_ids)\n"
     "\n\n"
     "def _new_remaining_head(hidden_size):\n"),
    ("fit: Warmstart von einem Netz mit Zeit-Decoder",
     "                net.decoder.add_input_dropout()\n"
     "            net.load_state_dict(state, strict=True)\n",
     "                net.decoder.add_input_dropout()\n"
     "            if any(k.startswith(\"time_decoder.\") for k in state):  # 2026-11-26: Quelle mit zwei Decodern – Zeit-Decoder mitladen\n"
     "                from prescriptive.estimators.zwei_decoder import attach_matching\n"
     "                attach_matching(net, state)\n"
     "            net.load_state_dict(state, strict=True)\n"),
    ("fit: two_decoders anlegen",
     "        net.input_dropout = input_dropout\n",
     "        net.input_dropout = input_dropout\n"
     "        two = self.params.get(\"two_decoders\")  # 2026-11-26 zwei Decoder (zwei_decoder.py, siehe oben)\n"
     "        time_input_dropout = float(self.params.get(\"time_input_dropout\", 0.0) or 0.0)\n"
     "        if two:\n"
     "            from prescriptive.estimators.zwei_decoder import ENCODER_MODES, attach_time_decoder, two_decoder_groups, two_decoder_trainer\n"
     "            two = two if isinstance(two, str) else \"frozen\"\n"
     "            if two not in ENCODER_MODES:\n"
     "                raise ValueError(f\"two_decoders: einer von {ENCODER_MODES}\")\n"
     "            if (not self.time_on_event() or head_only or self.params.get(\"static_only\", False) or self.params.get(\"route_gradients\", False)\n"
     "                    or self.params.get(\"sequence_loss\") or self.params.get(\"remaining_head\", False)\n"
     "                    or self.params.get(\"decoder_context\", False) or self.params.get(\"static_in_decoder\", False)):\n"
     "                raise ValueError(\"two_decoders: nur mit time_on_event, ohne head_only, static_only, route_gradients, sequence_loss, \"\n"
     "                                 \"remaining_head, decoder_context, static_in_decoder\")\n"
     "            if getattr(net, \"time_decoder\", None) is None:\n"
     "                attach_time_decoder(net)  # nach Warmstart und Eingabe-Dropout: Kopie des (ggf. gelernten) Decoders\n"
     "            if time_input_dropout:\n"
     "                if not 0.0 < time_input_dropout < 1.0:\n"
     "                    raise ValueError(\"time_input_dropout: Anteil zwischen 0 und 1\")\n"
     "                if getattr(net.time_decoder, \"input_mask_vector\", None) is None:\n"
     "                    net.time_decoder.add_input_dropout()\n"
     "            net.time_input_dropout = time_input_dropout\n"
     "            print(f\"PSP two_decoders: Encoder {two}, Eingabe-Dropout Event {input_dropout:.2f} / Zeit {time_input_dropout:.2f}\", flush=True)\n"
     "        elif time_input_dropout or getattr(net, \"time_decoder\", None) is not None:\n"
     "            raise ValueError(\"time_input_dropout und Warmstart von einem Netz mit Zeit-Decoder nur mit two_decoders\")\n"),
    ("fit: Optimierer",
     "        elif self.params.get(\"static_in_decoder\", False) and self.params.get(\"static_learning_rate\"):\n",
     "        elif two:  # 2026-11-26 zwei Decoder: Event-Decoder (+ Encoder) und Zeit-Decoder getrennt (two_decoder_groups)\n"
     "            two_groups, two_params = two_decoder_groups(net, self.params[\"learning_rate\"], two)\n"
     "            optimizer = torch.optim.AdamW(params=two_groups, lr=self.params[\"learning_rate\"], weight_decay=0)\n"
     "        elif self.params.get(\"static_in_decoder\", False) and self.params.get(\"static_learning_rate\"):\n"),
    ("fit: Trainer",
     "            trainer_class = _routed_trainer(Trainer, *routed_params)\n",
     "            trainer_class = _routed_trainer(Trainer, *routed_params)\n"
     "        if two:\n"
     "            trainer_class = two_decoder_trainer(Trainer, *two_params)\n"),
    ("fit: requires_grad zurück",
     "        if head_only or self.params.get(\"static_only\", False) or self.params.get(\"route_gradients\", False):\n"
     "            for parameter in net.parameters():\n",
     "        if head_only or self.params.get(\"static_only\", False) or self.params.get(\"route_gradients\", False) or two:\n"
     "            for parameter in net.parameters():\n"),
    ("fit: time_input_dropout nach dem Training 0",
     "        net.input_dropout = 0.0  # nur fürs Training; der Anteil steht in params\n",
     "        net.input_dropout = 0.0  # nur fürs Training; der Anteil steht in params\n"
     "        if two:\n"
     "            net.time_input_dropout = 0.0\n"),
    ("_load_net: Zeit-Decoder erkennen",
     "        mask = \"decoder.input_mask_vector\" in checkpoint[\"model_state_dict\"]  # 2026-11-25 Eingabe-Dropout\n"
     "        if not head and not context and not offsets and not static and not mask:\n",
     "        mask = \"decoder.input_mask_vector\" in checkpoint[\"model_state_dict\"]  # 2026-11-25 Eingabe-Dropout\n"
     "        two = any(key.startswith(\"time_decoder.\") for key in checkpoint[\"model_state_dict\"])  # 2026-11-26 zwei Decoder\n"
     "        if not head and not context and not offsets and not static and not mask and not two:\n"),
    ("_load_net: Zeit-Decoder anlegen",
     "        if mask:\n"
     "            net.decoder.add_input_dropout()\n",
     "        if mask:\n"
     "            net.decoder.add_input_dropout()\n"
     "        if two:\n"
     "            from prescriptive.estimators.zwei_decoder import attach_matching\n"
     "            attach_matching(net, checkpoint[\"model_state_dict\"])\n"),
    ("draw_cases: Zeitköpfe",
     "                    means, logvars = model.decoder.numeric_prediction(hidden[0], cat_values[ACTIVITY + \"_mean\"].reshape(-1))\n",
     "                    means, logvars = _time_heads(model, hidden, cat_values[ACTIVITY + \"_mean\"].reshape(-1))\n"),
    ("_keyed_draw: Zeitköpfe",
     "        means, logvars = model.decoder.numeric_prediction(hidden[0], torch.as_tensor(activity))\n",
     "        means, logvars = _time_heads(model, hidden, torch.as_tensor(activity))\n"),
]

TRAIN_EDITS = [
    ("Argumente",
     "vorigen Events eine Masken-Eingabe bekommt (psp_model input_dropout), z. B. 0.25; Ziel bleibt das echte Event\")\n"
     "    args = parser.parse_args()\n",
     "vorigen Events eine Masken-Eingabe bekommt (psp_model input_dropout), z. B. 0.25; Ziel bleibt das echte Event\")\n"
     "    parser.add_argument(\"--two-decoders\", nargs=\"?\", const=\"frozen\", choices=[\"frozen\", \"event\"], default=None,\n"
     "                        help=\"2026-11-26 zwei Decoder: eigener Zeit-Decoder (psp_model two_decoders); frozen = Encoder eingefroren \"\n"
     "                             \"(Standard), event = Encoder lernt nur über den Event-Verlust\")\n"
     "    parser.add_argument(\"--time-input-dropout\", type=float, default=None,\n"
     "                        help=\"2026-11-26 Eingabe-Dropout des Zeit-Decoders (nur mit --two-decoders; --input-dropout gilt dann für den \"\n"
     "                             \"Event-Decoder)\")\n"
     "    args = parser.parse_args()\n"),
    ("Parameter",
     "        params[\"input_dropout\"] = args.input_dropout\n",
     "        params[\"input_dropout\"] = args.input_dropout\n"
     "    if args.two_decoders:\n"
     "        if (not args.time_on_event or args.head_only or args.static_only or args.route_gradients or args.sequence_loss\n"
     "                or args.remaining_head or args.decoder_context or args.static_in_decoder):\n"
     "            parser.error(\"--two-decoders nur mit --time-on-event, ohne --head-only, --static-only, --route-gradients, \"\n"
     "                         \"--sequence-loss, --remaining-head, --decoder-context, --static-in-decoder\")\n"
     "        params[\"two_decoders\"] = args.two_decoders\n"
     "    if args.time_input_dropout:\n"
     "        if not args.two_decoders or not 0.0 < args.time_input_dropout < 1.0:\n"
     "            parser.error(\"--time-input-dropout: Anteil zwischen 0 und 1, nur mit --two-decoders\")\n"
     "        params[\"time_input_dropout\"] = args.time_input_dropout\n"),
]


def plan(path, edits):
    text = path.read_text(encoding="utf-8")
    ok = True
    for name, old, new in edits:
        count = text.count(old)
        print(f"{'OK  ' if count == 1 else 'FEHL'} {path.name}: {name} ({count} Treffer)")
        ok &= count == 1
        if count == 1:
            text = text.replace(old, new)
    return ok, text


def main(mode):
    results = [(path, *plan(path, edits)) for path, edits in ((PSP, PSP_EDITS), (TRAIN, TRAIN_EDITS))]
    if not all(ok for _, ok, _ in results):
        print("nicht alle Stellen eindeutig – nichts geändert")
        return 1
    if mode != "anwenden":
        print("alle Stellen eindeutig (pruefen: nichts geändert)")
        return 0
    backup = HERE/"sicherung"
    backup.mkdir(exist_ok=True)
    with open(backup/"md5.txt", "a") as handle:
        for path, _, _ in results:
            target = backup/(path.name + ".bak")
            shutil.copy2(path, target)
            handle.write(f"{hashlib.md5(target.read_bytes()).hexdigest()}  {target.name}  (Stand vor anschluesse.py, {path})\n")
    for path, _, text in results:
        path.write_text(text, encoding="utf-8")
        print(f"geschrieben: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "pruefen"))

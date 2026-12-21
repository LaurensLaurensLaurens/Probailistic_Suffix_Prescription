"""Feste MC-Dropout-Teilnetze und wiederholte Prozessziehungen darunter.

Opt-in für den Laurens-1-Sampler. Batchreihenfolge: Fall, Maskensatz, innere
Ziehung. Ein Maskensatz umfasst alle Encoder-/Decoder-LSTM-Schichten. Die
Maskenerzeugung besitzt einen separaten Zufallsstrom; Aktivitäts-/Zeitziehungen
laufen weiter. Kontext umfasst auch Optionsabstand, Re-Encoding und alle Aktionen.

Decoder-Masken (Einstellung fixed_dropout_masks['decoder_masks']):
- 'per_suffix' (Standard, bisheriges Verhalten): eine Decoder-Maske je Satz für
  alle Suffix-Positionen.
- 'per_position' (2026-12-07): je Satz eine vorab festgelegte Decoder-Maske je
  Suffix-Position (Maskenwechsel je Event wie im Paper); alle Suffixe eines
  Satzes und alle Aktionen nutzen an Position t dieselbe Maske. Die Encoder-Maske
  bleibt eine je Satz. Position = Zahl der Decoder-Schritte seit der letzten
  Encoder-Maskenanfrage (Beginn eines Rollouts). Positionsmasken werden aus
  (Saat, Schicht, Position) deterministisch erzeugt statt gespeichert.
- 'shared' (2026-12-08, CV/ERM-Policy): eine einzige Decoder-Maske für alle
  Sätze, alle Positionen, alle Suffixe und alle Aktionen der Sitzung (also je
  Entscheidung einmal gezogen); die Encoder-Maske bleibt eine je Satz.
  Epistemische Streuung entsteht damit nur aus dem Encoder.
"""
from contextlib import contextmanager
import hashlib

import numpy as np
import torch


DECODER_MASK_MODES = ('per_suffix', 'per_position', 'shared')


def mask_settings(model):
    """(Maskensätze, Decoder-Maskenmodus) oder None ohne Opt-in."""
    settings = (getattr(model, 'params', None) or {}).get('fixed_dropout_masks')
    if not settings:
        return None
    if not isinstance(settings, dict) or type(settings.get('groups')) is not int:
        raise ValueError('fixed_dropout_masks benötigt {"groups": ganze Zahl >= 2}')
    if settings['groups'] < 2:
        raise ValueError('Mindestens zwei Maskensätze zur Unsicherheitszerlegung nötig')
    mode = settings.get('decoder_masks', 'per_suffix')
    if mode not in DECODER_MASK_MODES:
        raise ValueError(f'decoder_masks muss eines von {DECODER_MASK_MODES} sein')
    return settings['groups'], mode


def mask_groups(model):
    settings = mask_settings(model)
    return None if settings is None else settings[0]


def _layer_part(name):
    head = name.split('.',1)[0]
    if head == 'encoder':
        return 'encoder'
    if head in ('decoder', 'time_decoder'):
        return 'decoder'
    return None


class FixedMaskSession:
    def __init__(self, net, cases, n, groups, draw_slice=None, decoder_masks='per_suffix'):
        total = draw_slice['total_draws'] if draw_slice is not None else n
        indices = np.asarray(draw_slice['indices'] if draw_slice is not None else np.arange(n),dtype=np.int64)
        if type(n) is not int or type(total) is not int or total % groups or total // groups < 2 or cases < 1:
            raise ValueError('Je Fall mindestens zwei Ziehungen pro Maskensatz; n muss durch groups teilbar sein')
        if len(indices)!=n or len(np.unique(indices))!=n or np.any(indices<0) or np.any(indices>=total):
            raise ValueError('Ungültige globale Ziehungsindizes')
        if decoder_masks not in DECODER_MASK_MODES:
            raise ValueError(f'decoder_masks muss eines von {DECODER_MASK_MODES} sein')
        self.net, self.cases, self.n, self.groups = net, cases, n, groups
        self.decoder_masks = decoder_masks
        # per_position: aktuelle Suffix-Position je Decoder-Schicht im laufenden Rollout
        self.positions, self.position_masks, self.max_positions = {}, {}, {}
        self.total, self.indices, self.inner = total, indices, total // groups
        self.row_indices = (np.arange(cases)[:,None]*total+indices[None,:]).reshape(-1)
        # Genau eine Ziehung unabhängig von Anzahl der Schichten und Rolloutlänge.
        self.seed = int(torch.randint(2**31-1, (1,)).item())
        self.cache, self.originals, self.calls = {}, [], {}

    def sample(self, name, original, batch, device):
        if batch != self.cases * self.n:
            raise ValueError(f'Feste Masken: Batch {batch}, erwartet {self.cases * self.n}')
        self.calls[name] = self.calls.get(name, 0) + 1
        if self.decoder_masks == 'per_position':
            part = _layer_part(name)
            if part is None:
                raise ValueError(f'Unbekannte Dropout-Schicht für Masken je Position: {name}')
            if part == 'decoder':
                position = self.positions.get(name, 0)
                self.positions[name] = position + 1
                self.max_positions[name] = max(self.max_positions.get(name, 0), position + 1)
                self.position_masks[name] = self.position_masks.get(name, 0) + 1
                # Nicht speichern: aus (Saat, Schicht, Position) jederzeit gleich reproduzierbar.
                return self._generate(f'{self.seed}:{name}:{position}', original, device)
            # Encoder-Anfrage = Beginn eines Rollouts: Decoder-Positionen von vorn zählen.
            self.positions.clear()
        if self.decoder_masks == 'shared':
            part = _layer_part(name)
            if part is None:
                raise ValueError(f'Unbekannte Dropout-Schicht für gemeinsame Decoder-Maske: {name}')
            if part == 'decoder':
                if name not in self.cache:
                    self.cache[name] = self._generate(f'{self.seed}:{name}:shared', original, device, shared=True)
                return self.cache[name]
        if name not in self.cache:
            self.cache[name] = self._generate(f'{self.seed}:{name}', original, device)
        return self.cache[name]

    def _generate(self, key, original, device, shared=False):
        device = torch.device(device)
        cuda = [device.index if device.index is not None else torch.cuda.current_device()] if device.type == 'cuda' else []
        if device.type not in ('cpu', 'cuda'):
            raise ValueError('Feste Dropout-Masken unterstützen CPU/CUDA')
        seed = int.from_bytes(hashlib.blake2b(key.encode(),digest_size=8).digest(),'little')
        # Den Prozess-Zufallsstrom weder zurücksetzen noch durch Masken verändern.
        with torch.random.fork_rng(devices=cuda):
            if cuda:
                torch.cuda.default_generators[cuda[0]].manual_seed(seed)
            else:
                torch.random.default_generator.manual_seed(seed)
            base = original(self.cases * self.groups, device=device)
        expanded = []
        # shared: alle Ziehungen eines Falls nutzen die Maskenzeile von Satz 0
        sets = np.zeros_like(self.indices) if shared else self.indices//self.inner
        group_rows=(np.arange(self.cases)[:,None]*self.groups+sets[None,:]).reshape(-1)
        for value in base:
            expanded.append(value.index_select(1,torch.as_tensor(group_rows,device=value.device)))
        return tuple(expanded)

    def install(self):
        self.net.__dict__['_fixed_mask_session'] = self
        for name, layer in self.net.named_modules():
            original = getattr(layer, '_mc_dropout_sample_mask', None)
            if original is None:
                continue
            previous = layer.__dict__.get('_mc_dropout_sample_mask')
            had_override = '_mc_dropout_sample_mask' in layer.__dict__
            self.originals.append((layer,had_override,previous))
            def sample(B,device,_name=name,_original=original):
                return self.sample(_name,_original,B,device)
            layer._mc_dropout_sample_mask = sample
        if not self.originals:
            self.restore()
            raise ValueError('Keine unterstützten MC-Dropout-LSTM-Schichten gefunden')

    def restore(self):
        for layer, had_override, previous in reversed(self.originals):
            if had_override:
                layer._mc_dropout_sample_mask = previous
            else:
                layer.__dict__.pop('_mc_dropout_sample_mask',None)
        self.net.__dict__.pop('_fixed_mask_session',None)

    def audit(self):
        if self.decoder_masks == 'per_position':
            scope = ('encoder mask fixed per set; decoder mask per suffix position, pre-determined per set '
                     'and shared by all draws and actions of the set')
            layers = {name:({'mask_generation_calls':self.position_masks[name],'positions':self.max_positions[name]}
                            if name in self.position_masks else {'mask_generation_calls':1})
                      | {'distinct_mask_rows_per_position':self.cases*self.groups,'requests':self.calls[name]}
                      for name in self.calls}
        elif self.decoder_masks == 'shared':
            scope = ('encoder mask fixed per set; one decoder mask shared by all sets, positions, draws and '
                     'actions of the session')
            layers = {name:{'mask_generation_calls':1,'requests':self.calls[name],
                'distinct_mask_rows':(self.cases if _layer_part(name)=='decoder' else self.cases*self.groups)}
                for name in self.cache}
        else:
            scope = 'entire suffix including option gap and prefix encoding'
            layers = {name:{'mask_generation_calls':1,
                'distinct_mask_rows':self.cases*self.groups,'requests':self.calls[name]} for name in self.cache}
        return {'groups':self.groups,'draws_per_group':self.inner,'cases':self.cases,
            'layout':'case, mask, process_draw','mask_scope':scope,'decoder_masks':self.decoder_masks,
            'global_draws_per_case':self.total,'local_draws_per_case':self.n,
            'seed':self.seed,'layers':layers}


@contextmanager
def fixed_mask_context(model, cases, n):
    settings = mask_settings(model)
    if settings is None:
        yield None
        return
    groups, decoder_masks = settings
    if not (model.params or {}).get('keyed_noise'):
        raise ValueError('Gruppierte Dropout-Ziehungen benötigen keyed_noise für das getrennte Prozessrauschen')
    if (model.params or {}).get('shared_option_gap') or getattr(model,'option_gap_distributions',None) is not None:
        raise ValueError('Gruppierte Ziehungen benötigen unabhängig gesampelte Optionsabstände')
    if model._evaluator().sample_argmax:
        raise ValueError('Gruppierte Unsicherheitszerlegung benötigt Aktivitäts-Sampling')
    current = getattr(model.net,'_fixed_mask_session',None)
    if current is not None:
        if (current.cases,current.n,current.groups,current.decoder_masks) != (cases,n,groups,decoder_masks):
            raise ValueError('Inkompatible verschachtelte Masken-Batches')
        yield current
        return
    session = FixedMaskSession(model.net,cases,n,groups,getattr(model,'_dropout_draw_slice',None),decoder_masks)
    try:
        session.install()
        yield session
    finally:
        model.last_dropout_audit = session.audit()
        session.restore()


def grouped_statistics(values, groups):
    """Varianzkomponenten und MC-SE aus M unabhängigen Gruppen à K Ziehungen.

values: (..., M*K), meist Aktionen x Ziehungen oder ein gepaarter Aktionskontrast.
Die Varianz der Gruppenmittel enthält aleatorisches MC-Rauschen A/K. Diesen
Anteil vor der epistemischen Schätzung abziehen; negative Schätzungen explizit
ausweisen und nur für Standardabweichungen auf 0 klemmen.
"""
    values = np.asarray(values,dtype=float)
    if values.ndim == 0 or not np.isfinite(values).all():
        raise ValueError('Endliche Ziehungswerte mit letzter Dimension M*K erwartet')
    if type(groups) is not int or groups < 2 or values.shape[-1] % groups:
        raise ValueError('Mindestens zwei Gruppen; Ziehungszahl durch Gruppen teilbar')
    inner = values.shape[-1] // groups
    if inner < 2:
        raise ValueError('Mindestens zwei innere Ziehungen je Gruppe nötig')
    draws = values.reshape(*values.shape[:-1],groups,inner)
    means = draws.mean(axis=-1)
    aleatoric = draws.var(axis=-1,ddof=1).mean(axis=-1)
    between = means.var(axis=-1,ddof=1)
    raw_epistemic = between - aleatoric / inner
    epistemic = np.maximum(raw_epistemic,0.)
    return {'groups':groups,'draws_per_group':inner,'mean':values.mean(axis=-1),
        'group_means':means,'aleatoric_variance':aleatoric,
        'epistemic_variance_unclipped':raw_epistemic,'epistemic_variance':epistemic,
        'epistemic_clipped':raw_epistemic<0,'aleatoric_std':np.sqrt(aleatoric),
        'epistemic_std':np.sqrt(epistemic),'predictive_std':np.sqrt(aleatoric+epistemic),
        'mc_se_mean':np.sqrt(between/groups),
        'conditional_process_mc_se':np.sqrt(aleatoric/(groups*inner))}


def statistics_json(values, groups):
    return {key:value.tolist() if isinstance(value,(np.ndarray,np.generic)) else value
            for key,value in grouped_statistics(values,groups).items()}

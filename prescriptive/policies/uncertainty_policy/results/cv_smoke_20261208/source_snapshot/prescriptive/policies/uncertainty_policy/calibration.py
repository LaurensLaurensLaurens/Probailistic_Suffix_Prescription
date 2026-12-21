"""Referenzverteilungen mit expliziter Falltrennung und Sampling-Fingerabdruck."""
from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np


METRICS = ('ale_C','epi_C','ale_T','epi_T')


class MissingReference(ValueError):
    pass


@dataclass
class CalibrationReference:
    design: dict
    by_variant: dict
    pooled_conformance: dict
    provenance: dict

    @classmethod
    def fit(cls, records, *, design, calibration_cases, training_cases, test_cases,
            validation_cases=()):
        cal,train,test,valid = (set(map(str,x)) for x in
            (calibration_cases,training_cases,test_cases,validation_cases))
        if not cal or cal & (train|test|valid) or valid & (train|test) or train & test:
            raise ValueError('Kalibrierungsfälle müssen von Training, Test und Policy-Validierung getrennt sein')
        rows = list(records)
        if not rows or any(str(row['case']) not in cal for row in rows):
            raise ValueError('Referenzzeilen dürfen ausschließlich Kalibrierungsfälle enthalten')
        values,pooled = {},{}
        for row in rows:
            if (row['K'],row['J']) != (design['K'],design['J']):
                raise ValueError('Abweichendes K/J in Kalibrierungszeilen')
            point,variant = str(row['point']),str(row['variant'])
            stats = values.setdefault(point,{}).setdefault(variant,{metric:[] for metric in METRICS})
            for metric in METRICS:
                value = float(row[metric])
                if not np.isfinite(value) or value<0:
                    raise ValueError('Endliche nichtnegative Unsicherheitswerte erwartet')
                stats[metric].append(value)
            p = float(row['p_conform'])
            if not 0<=p<=1:raise ValueError('Ungültiger Conformance-Anteil')
            pooled.setdefault(point,[]).append(p)
        return cls(design,values,pooled,{'calibration_cases':sorted(cal),
            'training_case_count':len(train),'test_case_count':len(test),
            'policy_validation_cases':sorted(valid),'rows':len(rows),
            'threshold_ties':'strict inequalities; values equal to the cutoff are retained',
            'pooled_conformance':'all available variants, including bank, pooled within each intervention point'})

    def assert_design(self, design):
        if self.design != design:
            raise ValueError('Kalibrierung passt nicht zu Modell, K/J, Baseline, EOS-Limit oder Prozessmodell')

    def values(self, point, variant, metric):
        try:
            return np.asarray(self.by_variant[point][variant][metric],dtype=float)
        except KeyError as error:
            raise MissingReference(f'Keine Referenz für {point}/{variant}/{metric}') from error

    def upper(self, point, variant, metric, q=.9):
        return float(np.quantile(self.values(point,variant,metric),q))

    def lower_conformance(self, point, q=.8):
        try:values = self.pooled_conformance[point]
        except KeyError as error:raise MissingReference(f'Keine Conformance-Referenz für {point}') from error
        return float(np.quantile(values,q))

    def percentile(self, point, variant, metric, value):
        """Midrank nur zur Anzeige; Filter verwenden tie-robuste Rohwertschwellen."""
        values = self.values(point,variant,metric)
        return float(((values<value).sum()+.5*(values==value).sum())/len(values))

    def save(self, path):
        Path(path).write_text(json.dumps(self.__dict__,ensure_ascii=False,indent=2,allow_nan=False))

    @classmethod
    def load(cls, path):
        return cls(**json.loads(Path(path).read_text()))


def split_calibration_validation(heldout_cases, seed=42, calibration_fraction=.5):
    ids = np.asarray(sorted(set(map(str,heldout_cases))))
    if len(ids)<2 or not 0<calibration_fraction<1:
        raise ValueError('Mindestens zwei Fälle und Anteil in (0,1) erwartet')
    ids = np.random.default_rng(seed).permutation(ids)
    split = min(len(ids)-1,max(1,int(len(ids)*calibration_fraction)))
    return set(ids[:split]),set(ids[split:])

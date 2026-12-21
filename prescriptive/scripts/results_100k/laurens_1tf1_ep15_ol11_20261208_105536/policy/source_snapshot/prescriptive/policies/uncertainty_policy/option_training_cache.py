"""Reuse the verified Laurens tensor cache for option-specific fine tuning.

The original cache contains each complete case chunk followed by two extra
copies of point rows (point_weight=3). Reconstruct that documented layout from
the loader's case lengths, retain only the original rows, and select this
network's point/option. Freshly encoded boundary cases verify every tensor.
No case split, numerical scale, tensor value, example weight or order changes.
"""
import json
from pathlib import Path

import numpy as np
import torch


def install(model_class, base, cache_folder):
    cache_folder = Path(cache_folder)

    def cached_points(self, loader, kind, chunks, keep):
        from event_log_loader.new_event_log_loader_v2 import EventLogDataset
        from interventions import option_token
        folder = cache_folder / kind
        metadata = json.loads((folder/'metadata.json').read_text())
        assert metadata['weight'] == (3 if kind == 'train' else 1)
        assert metadata['share'] == 1.0 and metadata['chunk_boundary_rows_verified']
        frame = loader.get_encoded_dataframe(kind)
        case_column = loader.encoder_decoder.case_name
        ordered = frame[case_column].drop_duplicates().astype(str).to_numpy()
        assert ordered.tolist() == json.loads((folder/'cases.json').read_text()), 'Cache case order differs'
        grouped = frame.groupby(case_column)
        sizes = grouped.size()
        case_rows = grouped.indices
        sizes.index = sizes.index.astype(str)
        sizes = sizes - loader.encoder_decoder.min_suffix_size
        assert bool((sizes > 0).all())
        arrays = {name: np.memmap(folder/(name+'.bin'), mode='r', dtype=spec['dtype'],
                                 shape=(metadata['samples'], *spec['tail_shape']))
                  for name, spec in metadata['tensors'].items()}
        ids = next(c[2] for c in base.reference.all_categories[0] if c[0] == 'concept:name')
        last = loader.encoder_decoder.window_size-loader.encoder_decoder.min_suffix_size-1
        indices, case_ids = [], []
        cursor = 0
        wanted_points = set(self.params['only_point_names'])
        wanted_options = set(keep)
        # run_laurens1_separate.py built the cache in 32 case chunks. The new
        # training recipe requests 16; restore its row order after extraction.
        cache_chunks = 32
        for number, part in enumerate(np.array_split(ordered, cache_chunks)):
            cases = np.sort(part)
            counts = sizes.reindex(cases).to_numpy(dtype=np.int64)
            original_rows = int(counts.sum())
            block = arrays['cat_0'][cursor:cursor+original_rows, last-1:last+1]
            all_hits = np.zeros(original_rows, dtype=bool)
            selected = np.zeros(original_rows, dtype=bool)
            for point in base.points.values():
                decision = ids[f'{point.activity}|{point.lifecycle}']
                for option in point.options:
                    token = option_token(option)
                    hit = (block[:,0] == decision) & (block[:,1] == ids[token])
                    all_hits |= hit
                    if point.name in wanted_points and token in wanted_options:
                        selected |= hit
            extra = int(all_hits.sum()) * (metadata['weight']-1)
            if extra:
                duplicate = arrays['cat_0'][cursor+original_rows:cursor+original_rows+int(all_hits.sum()), last-1:last+1]
                np.testing.assert_array_equal(duplicate, block[all_hits])
            # Verify both boundaries of each original chunk using fresh encoding.
            for offset, case in ((0,cases[0]), (int(counts[:-1].sum()),cases[-1])):
                bundle, categories, statics = loader.encoder_decoder.encode_df(frame.iloc[case_rows[case]])
                assert categories == base.reference.all_categories
                assert statics == base.reference.all_static_categories
                count = int(sizes.loc[case])
                assert len(bundle['case_ids']) == count
                fresh = {**{f'cat_{j}':v for j,v in enumerate(bundle['categorical'])},
                         **{f'num_{j}':v for j,v in enumerate(bundle['continuous'])},
                         'eos':bundle['eos_padding'], 'zero':bundle['zero_padding'],
                         'static_cat':bundle['static_categorical'], 'static_num':bundle['static_continuous']}
                for name, tensor in fresh.items():
                    np.testing.assert_array_equal(tensor.numpy(), arrays[name][cursor+offset:cursor+offset+count])
            indices.extend((cursor+np.flatnonzero(selected)).tolist())
            case_ids.extend(np.repeat(cases, counts)[selected].tolist())
            cursor += original_rows + extra
            print(f'OPTION_CACHE {kind} {number+1}/{cache_chunks}: {int(selected.sum())} original point examples; boundary tensors verified',flush=True)
        assert cursor == metadata['samples'], f'Cache layout mismatch: {cursor} != {metadata["samples"]}'
        assert indices, 'No examples for this point and option'
        native_case_order = [str(case) for part in np.array_split(ordered, chunks) for case in np.sort(part)]
        rank = {case: i for i, case in enumerate(native_case_order)}
        order = np.argsort([rank[case] for case in case_ids], kind='stable')
        indices = np.asarray(indices, dtype=np.int64)[order]
        case_ids = np.asarray(case_ids)[order].tolist()
        tensors = {name:torch.from_numpy(np.array(array[indices],copy=True)) for name,array in arrays.items()}
        bundle = {'categorical':[tensors[f'cat_{j}'] for j in range(len(base.reference.all_categories[0]))],
                  'continuous':[tensors[f'num_{j}'] for j in range(len(base.reference.all_categories[1]))],
                  'eos_padding':tensors['eos'], 'zero_padding':tensors['zero'], 'case_ids':tuple(case_ids),
                  'static_categorical':tensors['static_cat'], 'static_continuous':tensors['static_num']}
        return EventLogDataset(bundle,base.reference.all_categories,base.reference.all_static_categories,loader.encoder_decoder)

    model_class._chunked_points = cached_points

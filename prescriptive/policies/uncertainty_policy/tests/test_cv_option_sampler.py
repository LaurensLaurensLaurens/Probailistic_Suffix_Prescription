"""Routing and bank-mixture checks for independently trained option networks."""
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from prescriptive.policies.uncertainty_policy import cv_option_sampler as module
from prescriptive.policies.uncertainty_policy.statistics import BASELINE


class OptionSamplerTests(unittest.TestCase):
    def test_same_token_at_different_points_uses_different_networks(self):
        routes = {('p1', 'A|complete'): {'folder': 'network-1'},
                  ('p2', 'A|complete'): {'folder': 'network-2'}}
        router = module.NetworkRouter(routes, 'catalog', 2)
        token = SimpleNamespace(option_token=lambda option: option+'|complete')
        with patch.dict('sys.modules', interventions=token), patch.object(module, '_load', side_effect=lambda path, *_: path) as load:
            self.assertEqual(router.get('p1', 'A'), 'network-1')
            self.assertEqual(router.get('p2', 'A'), 'network-2')
            self.assertEqual(router.get('p1', 'A'), 'network-1')
            self.assertEqual(load.call_count, 2)
            with self.assertRaises(ValueError):
                router.get('unknown', 'A')

    def test_split_draws_preserve_network_selection_and_bank_mixture(self):
        sampler = module.OptionCVSampler.__new__(module.OptionCVSampler)
        sampler.K, sampler.J, sampler.draw_splits, sampler.horizon = 2, 3, 4, 100
        sampler.rng, sampler.pool = np.random.default_rng(42), None
        sampler.process_model, sampler.caps, sampler.default_cap = 'process', {}, 10
        sampler.model = SimpleNamespace(knows=lambda point: True)
        sampler.routes = {('p', 'A'): {'id': 'n1'}, ('p', 'B'): {'id': 'n2'}}
        sampler.router = SimpleNamespace(get=lambda point, option: {'A': 1., 'B': 2.}[option])

        def sample(network, process, caps, cap, job):
            _, _, _, _, begin, end, _ = job
            count = end-begin
            return {name: np.full(count, network if name in ('T', 'T_raw', 'D') else 0)
                    for name in module.FIELDS}

        token = SimpleNamespace(option_token=lambda option: option)
        with patch.dict('sys.modules', interventions=token), patch.object(module, '_sample', side_effect=sample):
            draws = sampler.sample(SimpleNamespace(name='p'), [], ['A', 'B'], 0, {'A': .4, 'B': .6})
        self.assertEqual(draws['A'].T.shape, (2, 3))
        np.testing.assert_array_equal(draws['A'].T, 1.)
        np.testing.assert_array_equal(draws['B'].T, 2.)
        indices = np.array(sampler.last_sampling['bank_action_indices'])
        np.testing.assert_array_equal(draws[BASELINE].T, indices+1)
        self.assertEqual(sampler.last_sampling['option_networks'], {'A': 'n1', 'B': 'n2'})

    def test_corrupt_network_is_rejected_before_sampling(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            (path/'last.pt').write_bytes(b'changed')
            (path/'option_networks.json').write_text(json.dumps({'networks': [
                {'id': 'n1', 'point': 'p', 'token': 'A', 'checkpoint': '.', 'sha256': {'last.pt': 'wrong'}}]}))
            with self.assertRaises(ValueError):
                module.load_routes(path)


if __name__ == '__main__':
    unittest.main()

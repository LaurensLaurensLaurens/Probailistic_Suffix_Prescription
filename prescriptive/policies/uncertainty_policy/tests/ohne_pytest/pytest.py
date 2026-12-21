"""Minimaler Ersatz für pytest (approx, raises, mark.parametrize) für Tests ohne installiertes pytest."""
import math
from contextlib import contextmanager

class approx:
    def __init__(self, expected, rel=1e-6, abs=1e-12):self.e, self.rel, self.abs = expected, rel, abs
    def __eq__(self, other):return math.isclose(other, self.e, rel_tol=self.rel, abs_tol=self.abs)
    def __repr__(self):return f'approx({self.e})'

@contextmanager
def raises(exc):
    try:
        yield
    except exc:
        return
    raise AssertionError(f'{exc.__name__} nicht ausgelöst')

class _Mark:
    def parametrize(self, names, values):
        def deco(f):
            f._params = (names, values)
            return f
        return deco
mark = _Mark()

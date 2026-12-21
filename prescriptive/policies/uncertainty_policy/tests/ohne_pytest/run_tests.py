# Ersatz-Runner für Umgebungen ohne pytest (Simulator-venv). Aufruf aus Probabilistic_Suffix_Prescription:
#   PYTHONPATH=prescriptive/policies/uncertainty_policy/tests/ohne_pytest:. process-simulation-engine/.venv/bin/python \
#   prescriptive/policies/uncertainty_policy/tests/ohne_pytest/run_tests.py <modul> ...
import importlib, sys, traceback
ok = fail = 0
for name in sys.argv[1:]:
    mod = importlib.import_module(name)
    for attr in sorted(dir(mod)):
        f = getattr(mod, attr)
        if not (attr.startswith('test_') and callable(f)):continue
        cases = [((), {})]
        if hasattr(f, '_params'):
            names, values = f._params
            keys = [n.strip() for n in names.split(',')]       # wie pytest: mehrere Namen kommagetrennt, Werte als Tupel
            cases = [((), {keys[0]: v} if len(keys) == 1 else dict(zip(keys, v))) for v in values]
        for a, k in cases:
            try:
                f(*a, **k); ok += 1
            except Exception:
                fail += 1; print('FAIL', name, attr, k); traceback.print_exc()
print(f'{ok} ok, {fail} failed')
sys.exit(1 if fail else 0)

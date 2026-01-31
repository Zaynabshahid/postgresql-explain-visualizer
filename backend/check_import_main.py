import importlib, traceback
try:
    importlib.import_module('main')
    print('imported main ok')
except Exception:
    traceback.print_exc()

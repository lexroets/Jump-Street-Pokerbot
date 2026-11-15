import importlib.util as _u, os as _o
_s = _u.spec_from_file_location('v22base_g', _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), 'v22.py'))
_m = _u.module_from_spec(_s); _s.loader.exec_module(_m)
class Agent(_m.Agent):
    ATC_BLINDS = 0

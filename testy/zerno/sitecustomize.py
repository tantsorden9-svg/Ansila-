# відтворюваність прогонів: random.Random() і secrets.randbits() беруть зерно з SIMSEED + лічильник викликів
import os, random, secrets, hashlib
_s = os.environ.get("SIMSEED")
if _s:
    _f = os.environ["SIMCNT"]
    def _nxt():
        try: n = int(open(_f).read())
        except Exception: n = 0
        open(_f, "w").write(str(n + 1))
        return int(hashlib.sha256(f"{_s}:{n}".encode()).hexdigest()[:8], 16)
    _R = random.Random
    class R2(_R):
        def __new__(cls, *a): return _R.__new__(cls)
        def __init__(self, x=None): _R.__init__(self, _nxt() if x is None else x)
    random.Random = R2
    secrets.randbits = lambda k: _nxt() & ((1 << k) - 1)

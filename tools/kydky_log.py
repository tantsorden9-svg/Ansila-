"""Спільний журнал кидків: кожен запуск svit/hospodarstvo/shlyakh дописує свій вивід у journal/kydky.md,
щоб числа в розділі можна було звірити з кидком (вказівка користувача 30.11.2026: «ніколи в числах не помиляйся»)."""
import datetime, io, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOG = ROOT / "journal" / "kydky.md"


class Tee(io.TextIOBase):
    def __init__(self, a):
        self.a, self.buf = a, io.StringIO()

    def write(self, s):
        self.a.write(s)
        self.buf.write(s)
        return len(s)

    def flush(self):
        self.a.flush()


def start():
    t = Tee(sys.stdout)
    sys.stdout = t
    return t


def finish(t):
    sys.stdout = t.a
    text = t.buf.getvalue().strip()
    if not text:
        return
    if not LOG.exists():
        LOG.write_text("# Журнал кидків\n> Дописується автоматично (tools/kydky_log.py). Числа в розділах і журналах циклів — звіряти з цим.\n", encoding="utf-8")
    stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cmd = " ".join(pathlib.Path(sys.argv[0]).name.split() + sys.argv[1:])
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(f"\n## {stamp} — `{cmd}`\n```\n{text}\n```\n")

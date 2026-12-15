#!/usr/bin/env python3
"""Хуки проєкту «Ансіла» — проти пропусків кроків, забудькуватості й неточності.

  session — SessionStart: нагадує поточну точку симуляції й правила (після старту, /clear, стиснення).
  prompt  — UserPromptSubmit: запам'ятовує запит (для перевірки повноти) і ставить короткий якір.
  post    — PostToolUse (Write|Edit): лінт розділу після запису; перевірка lyudy.json.
  pre     — PreToolUse (Bash): перед `git commit` — звірка «глава → стан» (tools/pislya_hlavy.py);
            пропуск — коміт заборонено.
  stop    — Stop: (1) цикл без журналу / без оновленого stan.md — блок;
                  (2) змінено код/стан/команди після останнього рев'ю — блок до трьох перевірок
                      і ворожого рев'ю (сам, без агента — Ден, 15.12.2026). Один блок на набір змін, без зациклення.

Стан хуків — у .claude/hook-state/ (не комітиться).
"""
import hashlib, json, os, pathlib, re, subprocess, sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parents[2]  # .claude/hooks/hook.py → корінь проєкту


def shlyakh(f):
    """Шлях від Claude Code або Git Bash (/c/Users/...) → звичайний шлях Windows/POSIX."""
    m = re.match(r"^/([a-zA-Z])/(.*)", f)
    if os.name == "nt" and m:
        f = f"{m.group(1)}:/{m.group(2)}"
    return pathlib.Path(f)
STATE = ROOT / ".claude" / "hook-state"
# Що вважається «кодом, станом, командами» для ворожого рев'ю. Розділи й журнали перевіряє auditor (/perevir).
REVIEW_PATHS = ["tools", "state", ".claude/commands", ".claude/agents", ".claude/hooks",
                ".claude/settings.json", "CLAUDE.md"]
# ZADACHI.md і README.md свідомо не тут (рішення користувача 12.11.2026): трекер і довідка, не код/стан/команди.


def vvid():
    raw = sys.stdin.buffer.read()
    try:
        return json.loads(raw.decode("utf-8")) if raw.strip() else {}
    except ValueError:
        return {}


def vyvid(obj):
    print(json.dumps(obj, ensure_ascii=False))


def git(*args):
    r = subprocess.run(["git", "-c", "core.quotepath=off", *args], cwd=ROOT,
                       capture_output=True)
    return r.stdout


def chytaj(rel, n=None):
    p = ROOT / rel
    if not p.exists():
        return ""
    t = p.read_text(encoding="utf-8", errors="replace")
    return "\n".join(t.splitlines()[:n]) if n else t


# ---------- session ----------
def session(_):
    stan = chytaj("state/stan.md", 4)
    tochka = re.search(r"Після циклу.*", stan)
    tekst = (
        "ХУК SessionStart (проєкт «Ансіла»). Нагадування, бо контекст міг бути очищений:\n"
        f"- Поточна точка: {tochka.group(0).strip('> *') if tochka else 'див. state/stan.md'}\n"
        "- Мова — українська: відповіді, файли, коміти.\n"
        "- Стан не пам'ятати, а читати: перед будь-якою відповіддю про світ симуляції — відкрий файл "
        "у state/ і спирайся на нього; у відповіді називай файл (і рядок), звідки факт. Нема у файлах — так і скажи.\n"
        f"- Вік — тільки через tools/check.py <рік>. Python для скриптів: {sys.executable} (запуск з -I).\n"
        "- /dali — 9 кроків строго по порядку, жодного не пропускати (.claude/commands/dali.md).\n"
        "- Перед завершенням — три перевірки (повнота, нічого не забуто, точність), для коду/стану — ще й ворожий рев'ю."
    )
    vyvid({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": tekst}})


# ---------- prompt ----------
SLUZHBOVI = ("<agent-message from=", "<task-notification>", "[SYSTEM NOTIFICATION - NOT USER INPUT]",
             "Stop hook feedback:\n")


def prompt(d):
    STATE.mkdir(parents=True, exist_ok=True)
    tekst_zapytu = d.get("prompt", "")
    # Звіти агентів і службові сповіщення теж приходять через UserPromptSubmit — це не запит користувача.
    if any(tekst_zapytu.lstrip().startswith(s) for s in SLUZHBOVI):
        return
    (STATE / "zapyt.txt").write_text(tekst_zapytu, encoding="utf-8")
    tekst = ("ХУК UserPromptSubmit: розклади запит на окремі пункти й виконай кожен; "
             "факти про симуляцію — з файлів state/ з посиланням; українською.")
    vyvid({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": tekst}})


# ---------- post ----------
def perevir_lyudy(p):
    dani = json.loads(p.read_text(encoding="utf-8"))
    for x in dani["lyudy"]:
        assert isinstance(x.get("imya"), str) and isinstance(x.get("hto"), str), f"imya/hto: {x}"
        assert type(x.get("nar")) is int, f"nar не число: {x['imya']}"  # bool — теж int, тому type()
        if "pom" in x:
            assert type(x["pom"]) is int, f"pom не число: {x['imya']}"
        if "mis" in x:
            assert type(x["mis"]) is int and 1 <= x["mis"] <= 12, f"mis не 1–12: {x['imya']}"
        if "formy" in x:
            assert isinstance(x["formy"], list) and x["formy"] and all(isinstance(s, str) and s.strip() for s in x["formy"]), \
                f"formy має бути непорожнім списком рядків: {x['imya']}"
    zs = dani.get("zaboroneni_slova")
    assert isinstance(zs, list) and all(isinstance(s, str) and s.strip() for s in zs), \
        "zaboroneni_slova має бути списком непорожніх рядків"


def post(d):
    f = (d.get("tool_input") or {}).get("file_path") or ""
    if not f:
        return
    p = shlyakh(f)
    if not p.is_absolute():
        p = ROOT / p
    try:
        rel = p.resolve().relative_to(ROOT.resolve()).as_posix()
    except (ValueError, OSError):
        return
    if re.fullmatch(r"chapters/\d+-[^/]*\.md", rel) and not rel.startswith("chapters/000"):
        r = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "check.py"), "--lint", str(p)],
                           cwd=ROOT, capture_output=True)
        out = r.stdout.decode("utf-8", errors="replace").replace("\r", "").strip()
        err = r.stderr.decode("utf-8", errors="replace").replace("\r", "").strip()
        if r.returncode == 0 and not err:
            return
        if err or not out:
            vyvid({"decision": "block", "reason": f"ХУК: лінт розділу {rel} не відпрацював:\n{err or out}"})
            return
        # Заборонене слово, нема дати, помилка — блок. Згадка померлого — лише нагадування:
        # проза часто законно згадує мертвих, і блок на кожен Edit став би шумом.
        tverde = [l for l in out.splitlines() if "заборонене слово" in l or "рядка дати" in l or "не вдалося" in l
                  or ": будова: " in l]  # будова року з 255 (state/format.md §5) — теж блок
        if tverde or r.returncode == 2:
            vyvid({"decision": "block", "reason": f"ХУК лінту розділу {rel}:\n{out}\nВиправ."})
        else:
            vyvid({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext":
                   f"ХУК лінту розділу {rel} — нагадування (згадки померлих, обсяг старих розділів), перевір:\n{out}"}})
    elif rel == "state/lyudy.json":
        try:
            perevir_lyudy(p)
        except Exception as e:  # noqa: BLE001
            vyvid({"decision": "block", "reason": f"ХУК: state/lyudy.json зламаний — {e}"})


def zvirka_hlavy(n):
    """Крок 7а /dali: tools/pislya_hlavy.py N. Повертає список проблем (порожній — усе записано)."""
    try:
        r = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "pislya_hlavy.py"), str(n)],
                           capture_output=True, timeout=25)  # менше за таймаут хука (60 с)
    except Exception as e:  # noqa: BLE001
        return [f"tools/pislya_hlavy.py {n} не запустився: {e}"]
    vyvid_ = r.stdout.decode("utf-8", "replace")
    if r.returncode == 1:
        ryadky = [x.strip() for x in vyvid_.split("Поради (не блокують)")[0].splitlines() if x.strip().startswith("- ")]
        return [f"tools/pislya_hlavy.py {n}: з глави не записано в стан — "
                + "; ".join(x[2:] for x in ryadky[:8])
                + (f"; і ще {len(ryadky) - 8}" if len(ryadky) > 8 else "")
                + " (крок 7а /dali; повний список — запусти скрипт)"]
    if r.returncode != 0:
        return [f"tools/pislya_hlavy.py {n} не зміг прочитати стан: "
                + (r.stderr.decode("utf-8", "replace").strip().splitlines() or ["?"])[-1]]
    return []


def ostannii_rozdil():
    nomery = [int(m.group(1)) for f in (ROOT / "chapters").glob("*.md")
              if (m := re.match(r"(\d+)-", f.name)) and int(m.group(1)) > 0]
    return max(nomery) if nomery else None


# ---------- pre (PreToolUse, Bash) ----------
def pre(d):
    """Перед `git commit`: останній розділ мусить бути записаний у стан (крок 7а /dali).
    Stop-хук ловить це лише в кінці ходу — коли коміт уже зроблено; цей — до коміту."""
    cmd = (d.get("tool_input") or {}).get("command") or ""
    if not re.search(r"\bgit\b[^;&|\n]*\bcommit\b", cmd):
        return
    n = ostannii_rozdil()
    if not n or not (ROOT / "journal" / f"{n:03d}.md").exists():
        return  # розділ без журналу ловить Stop-хук (крок 6)
    problemy = zvirka_hlavy(n)
    if not problemy:
        return
    if "не записано в стан" in problemy[0]:
        vyvid({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
               "permissionDecisionReason": "ХУК перед комітом — " + problemy[0]
               + "\nДопиши в state/ і комить знову. Слово, що не людина й не місце, — у state/pislya_hlavy_vyniatky.json з причиною."}})
    else:  # скрипт упав — коміт не тримаємо, але кажемо
        vyvid({"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "ХУК перед комітом: " + problemy[0]}})


# ---------- stop ----------
def perevirka_cyklu():
    """Останній розділ (найбільший номер) мусить мати журнал і бути відображений у stan.md.
    Без git: працює й тоді, коли цикл уже закомічено в цьому ж ході."""
    nomery = []
    for f in (ROOT / "chapters").glob("*.md"):
        m = re.match(r"(\d+)-", f.name)
        if m and int(m.group(1)) > 0:
            nomery.append(int(m.group(1)))
    if not nomery:
        return []
    n = max(nomery)
    problemy = []
    if not (ROOT / "journal" / f"{n:03d}.md").exists():
        problemy.append(f"розділ {n:03d} є, а journal/{n:03d}.md нема (крок 6 /dali)")
    if f"після циклу {n}" not in chytaj("state/stan.md", 6).lower():
        problemy.append(f"state/stan.md не каже «після циклу {n}» (крок 7 /dali)")
    jf = ROOT / "journal" / f"{n:03d}.md"
    rozd = next((f for f in (ROOT / "chapters").glob(f"{n:03d}-*.md")), None)
    if n >= 255 and jf.exists() and rozd:
        # pravyla.md §0г: «нестача → дія» — рядок у журналі для кожної написаної пори
        j = jf.read_text(encoding="utf-8")
        pory_r = list(re.finditer(r"^## ((?:Осінь|Зима|Весна|Літо) \S+)", rozd.read_text(encoding="utf-8"), re.M))
        sek = j.split("## Тиск → дія", 1)[1].split("\n## ", 1)[0] if "## Тиск → дія" in j else None
        if not pory_r:
            pass  # розділ-вузол без пір — рядків «Тиск → дія» не треба
        elif sek is None:
            problemy.append(f"journal/{n:03d}.md без розділу «## Тиск → дія» (pravyla.md §0г)")
        else:
            for pora in dict.fromkeys(pm.group(1) for pm in pory_r):  # пора по місяцях — кілька заголовків
                if not re.search(rf"^- {re.escape(pora)}:", sek, re.M):
                    problemy.append(f"journal/{n:03d}.md «Тиск → дія»: нема рядка «- {pora}: …» (pravyla.md §0г)")
    if jf.exists():
        problemy += zvirka_hlavy(n)
    return problemy


def znimok():
    """Відбитки всіх файлів у REVIEW_PATHS за вмістом на диску — незалежно від комітів."""
    out = {}
    # chapters/ — лише щоб розпізнати цикл симуляції (сам розділ рев'ю не вимагає, його перевіряє auditor)
    for rel in [*REVIEW_PATHS, "chapters"]:
        p = ROOT / rel
        if p.is_file():
            faily = [p]
        elif p.is_dir():
            faily = sorted(x for x in p.rglob("*") if x.is_file())
        else:
            faily = []
        for x in faily:
            if "__pycache__" in x.parts:
                continue
            out[x.relative_to(ROOT).as_posix()] = hashlib.sha256(x.read_bytes()).hexdigest()
    return out


def stop(d):
    STATE.mkdir(parents=True, exist_ok=True)
    zn_f, blok_f = STATE / "review.json", STATE / "ostanniy_blok.txt"
    ostanniy = blok_f.read_text().strip() if blok_f.exists() else ""
    blok_f.write_text("")
    if d.get("stop_hook_active"):
        # Продовжуємо через цей хук. Ланцюжок обмежений: cycle → (review) → вихід.
        if ostanniy == "review":
            # Правки, зроблені під час рев'ю, вважаються переглянутими.
            zn_f.write_text(json.dumps(znimok()))
            return
        # Після блоку за цикл (дописано журнал / stan.md) або коли хід продовжує інший Stop-хук —
        # одразу перевірити, чи потрібне рев'ю. Перевірку циклу на продовженні не повторюємо
        # (вона й так спрацює на наступному ході), щоб не було ланцюжка з іншим хуком.
    else:
        problemy = perevirka_cyklu()
    if not d.get("stop_hook_active") and problemy:
        blok_f.write_text("cycle")
        vyvid({"decision": "block", "reason": "ХУК Stop — цикл не завершено:\n- " + "\n- ".join(problemy)})
        return

    teper = znimok()
    bulo, bytyi = None, False
    if zn_f.exists():
        try:
            bulo = json.loads(zn_f.read_text())
        except ValueError:
            pass
        if not isinstance(bulo, dict):
            bulo, bytyi = None, True  # битий знімок — не вимикає хук: рев'ю всього один раз
    if bulo is not None:
        zmineni = sorted(k for k in set(teper) | set(bulo) if teper.get(k) != bulo.get(k))
        rozdily = [k for k in zmineni if k.startswith("chapters/")]
        faily = [k for k in zmineni if not k.startswith("chapters/")]
        # Рішення користувача (12.11.2026): у циклі симуляції (змінено розділ) правки лише в state/
        # ворожого рев'ю не вимагають — стан після циклу перевіряє auditor (/perevir).
        if rozdily and all(k.startswith("state/") for k in faily):
            faily = []
        if not faily:
            zn_f.write_text(json.dumps(teper))
            return
    elif bytyi:
        faily = ["(знімок рев'ю був пошкоджений — переглянь усі змінені файли: git status)"]
    else:
        # Перший запуск: базою є HEAD (незакомічені зміни — неперевірені).
        out = git("status", "--porcelain", "--untracked-files=all", "--", *REVIEW_PATHS).decode("utf-8", "replace")
        faily = [l[3:] for l in out.splitlines() if l.strip()]
        if not faily:
            zn_f.write_text(json.dumps(teper))
            return
    if not faily:
        return
    zn_f.write_text(json.dumps(teper))  # один блок на набір змін
    blok_f.write_text("review")
    zapyt = chytaj(".claude/hook-state/zapyt.txt").strip()
    zapyt = (zapyt[:600] + "…") if len(zapyt) > 600 else zapyt
    reason = (
        "ХУК Stop — змінено код/стан/команди, перевірки ще не було. Перш ніж завершити:\n"
        "1. ПОВНОТА. Останній запит користувача:\n«" + zapyt + "»\n"
        "   Розклади на пункти; для кожного — зроблено / не зроблено / чому.\n"
        "2. НІЧОГО НЕ ЗАБУТО. Змінені файли: " + ", ".join(faily[:20]) + ".\n"
        "   Кожна зміна згадана у відповіді? Пов'язані файли оновлено (ZADACHI.md, stan.md, lyudy.json, docs/)? "
        "Нове правило чи виправлення від користувача — записано в пам'ять?\n"
        "3. ТОЧНІСТЬ. Кожне твердження про стан, віки, факти — з файлу (file:рядок) або з виводу запуску. "
        "Не перевірене — так і назвати.\n"
        "4. ВОРОЖИЙ РЕВ'Ю — САМ, без агента (Ден, 15.12.2026): перечитай диф і файли як чужі, "
        "не спираючись на свої висновки; шукай помилки й перевіряй запуском (на копії). Підтверджене — виправ.\n"
        "Після цього коротко звітуй користувачу, що знайдено й виправлено."
    )
    vyvid({"decision": "block", "reason": reason})


if __name__ == "__main__":
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8")
    dii = {"session": session, "prompt": prompt, "post": post, "pre": pre, "stop": stop}
    d = vvid()
    try:
        dii[sys.argv[1]](d)
    except Exception as e:  # хук не повинен ламати сесію
        print(f"Хук Ансіли ({sys.argv[1:]}) впав: {e}", file=sys.stderr)
    sys.exit(0)

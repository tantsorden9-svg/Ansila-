#!/usr/bin/env bash
# Усі автоматичні перевірки однією командою; працює на чистому клоні (потрібен лише Python 3.12+), мережі не треба.
#   bash scripts/check.sh   — код 0: усе гаразд; інакше — 1 і список того, що впало
# Відомі ще не полагоджені помилки рушія позначено в testy/ (@vidoma) — вони не червоні; нова помилка — червона.
set -u
cd "$(dirname "$0")/.." || exit 1
TYM=$(mktemp -d); trap 'rm -rf "$TYM"' EXIT
export PYTHONDONTWRITEBYTECODE=1
# Збірка книги — на копії, щоб перевірка не міняла docs/; а стан читаємо звідти ж, бо частина команд пише в журнал кидків.
mkdir "$TYM/k" && cp -r tools state journal chapters doslidzhennya .claude CLAUDE.md README.md ZADACHI.md "$TYM/k/" && mkdir "$TYM/k/docs" || exit 1
zapusk() {  # назва команда…
  local n=$1; shift
  ( cd "$TYM/k" && "$@" ) > "$TYM/$n.log" 2>&1; echo $? > "$TYM/$n.kod"
}
# Тести — чотирма гуртами водночас; класи збираються самі, тож новий не загубиться.
for g in 0 1 2 3; do
  kl=$(grep -oP '^class \K\w+(?=\(unittest)' testy/test_rushii.py | awk -v g=$g 'NR % 4 == g {print "testy.test_rushii." $1}')
  ( VIDOMI=1 python3 -m unittest $kl > "$TYM/testy$g.log" 2>&1; echo $? > "$TYM/testy$g.kod" ) &
done
( python3 -m unittest testy.test_chysto > "$TYM/testy_chysto.log" 2>&1; echo $? > "$TYM/testy_chysto.kod" ) &
zapusk maino      python3 -I tools/hospodarstvo.py perevir &
zapusk rushii     python3 -I tools/yadro.py perevir &
zapusk lykho      python3 -I tools/lykho.py perevir &
zapusk nahoda     python3 -I tools/nahoda.py perevir &
zapusk zdorovya   python3 -I tools/zdorovya.py perevir &
zapusk spadok     python3 -I tools/spadok.py perevir &
zapusk shliub     python3 -I tools/shliub.py perevir &
zapusk imena      python3 -I tools/imena.py perevir &
zapusk pislya     python3 -I tools/pislya_hlavy.py &
zapusk knyha      python3 -I tools/build_book.py &
wait
grep -h "^Ran" "$TYM"/testy*.log
zle=0
for f in "$TYM"/*.kod; do
  n=$(basename "$f" .kod)
  if [ "$(cat "$f")" = 0 ]; then echo "ок    $n"; else zle=1; echo "ПАДАЄ $n"; tail -n 40 "$TYM/$n.log"; fi
done
exit $zle

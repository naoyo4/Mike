#!/bin/sh
# Mike の日記とページを、~/Nora から写して GitHub（Mike のレポ）に送る。
#   sh ~/Mike/publish.sh        写して送る
#   sh ~/Mike/publish.sh view   写して、このＰＣの中だけでページを見る（送らない）
#   sh ~/Mike/publish.sh copy   写すだけ
cd "$(dirname "$0")" || exit 1
NORA="${NORA:-$HOME/Nora}"
for f in mike.md weekly.md mike.py mike_changes.md soul.txt mike_soul.txt; do
    [ -f "$NORA/$f" ] && cp "$NORA/$f" .
done
case "$1" in
copy) echo "写しました。"; exit 0 ;;
view) echo "ブラウザで http://127.0.0.1:8001/ を開いてください。終わるときは Ctrl+C。"
      exec python3 -m http.server 8001 --bind 127.0.0.1 ;;
esac
git add -A
git diff --cached --quiet && { echo "変わった所がないので、何も送りません。"; exit 0; }
git commit -q -m "日記 $(date '+%Y-%m-%d %H:%M')" && git push -q && echo "送りました。"

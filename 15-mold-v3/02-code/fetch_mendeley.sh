#!/usr/bin/env bash
# Resumable download of the public Mendeley zip (CC BY 4.0 as recorded). Fresh signed URL per attempt.
cd "$(dirname "$0")/../01-data/raw/mendeley" || exit 1
for i in $(seq 1 200); do
  url=$(curl -s -o /dev/null -w '%{redirect_url}' "https://data.mendeley.com/public-api/zip/jrbx34k77g/download/2")
  [ -z "$url" ] && { sleep 5; continue; }
  curl -sL -C - --max-time 280 -o jrbx34k77g-2.zip "$url"
  if unzip -tqq jrbx34k77g-2.zip >/dev/null 2>&1; then echo "COMPLETE after $i attempts"; sha256sum jrbx34k77g-2.zip; exit 0; fi
  echo "attempt $i size $(stat -c %s jrbx34k77g-2.zip)"
done
exit 2

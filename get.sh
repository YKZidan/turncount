#!/bin/sh
# Downloads one result file part by part and checks it.  Usage: sh get.sh PHerc0139-constraints.zip
base=https://raw.githubusercontent.com/YKZidan/turncount/results
file=$1
sums=$(curl -fsSL "$base/SHA256SUMS") || { echo "Could not reach $base"; exit 1; }
sum=$(echo "$sums" | grep " $file\$")
if [ -z "$file" ] || [ -z "$sum" ]; then echo "Choose one of:"; echo "$sums" | sed 's/.* //'; exit 1; fi
if [ -e "$file" ]; then echo "$file is here already. Move it away first."; exit 1; fi
i=0
while curl -fsSL "$base/$(printf '%s.part%02d' "$file" $i)" >> "$file" 2>/dev/null; do
  i=$((i + 1)); echo "part $i"
done
if command -v sha256sum >/dev/null; then echo "$sum" | sha256sum -c -; else echo "$sum" | shasum -a 256 -c -; fi

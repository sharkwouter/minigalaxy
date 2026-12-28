#!/bin/bash

WORKDIR="$(dirname "$0")"/../data/po
if ! cd "$WORKDIR"; then
  echo "Failed to enter $WORKDIR"
  exit 1
fi

echo -n "Entered workdir: "
pwd

OUTPUTFILE="minigalaxy.mo"

for langfile in *.po; do
  OUTPUTDIR="../mo/${langfile%%.po}/LC_MESSAGES"
  echo "Process $langfile into $OUTPUTDIR"
  mkdir -p "${OUTPUTDIR}"
  msgfmt -o "${OUTPUTDIR}/${OUTPUTFILE}" "${langfile}"
done

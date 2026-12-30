#!/bin/sh
# Runs where the models are, inside LISTEN_DIR (run.sh copies it there): both recognisers over the clips in $NAME/,
# then rank.py. Needs venv/ and models.env in the current folder; LISTEN_DEVICE=cpu runs without a GPU.
set -eu
: "${NAME:?}"
set -a; . ./models.env; set +a
if [ "${LISTEN_DEVICE:-}" = cpu ]; then
  for i in 0 1 2 3; do
    DEVICE=cpu CPU_THREADS=16 venv/bin/python recognise.py whisper "$NAME" "$NAME/w$i.jsonl" "$i/4" > "$NAME/w$i.log" 2>&1 &
  done
  DEVICE=cpu CPU_THREADS=16 venv/bin/python recognise.py paraformer "$NAME" "$NAME/p.jsonl" > "$NAME/p.log" 2>&1 &
  wait
else
  # shellcheck disable=SC2086
  set -- $GPUS
  n=$(($# - 1)); [ "$n" -gt 0 ] || n=1
  i=0
  for g in $GPUS; do
    if [ "$i" -lt "$n" ]; then
      CUDA_VISIBLE_DEVICES=$g venv/bin/python recognise.py whisper "$NAME" "$NAME/w$i.jsonl" "$i/$n" > "$NAME/w$i.log" 2>&1 &
    fi
    last=$g; i=$((i + 1))
  done
  CUDA_VISIBLE_DEVICES=$last venv/bin/python recognise.py paraformer "$NAME" "$NAME/p.jsonl" > "$NAME/p.log" 2>&1 &
  wait
fi
tail -qn1 "$NAME"/w?.log "$NAME/p.log"
cat "$NAME"/w?.jsonl > "$NAME/w.jsonl"
venv/bin/python rank.py "$NAME" "$NAME/w.jsonl" "$NAME/p.jsonl" > "$NAME/misread.txt"
rm -f "$NAME"/*.opus

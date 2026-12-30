#!/bin/sh
# Two speech recognisers listen to the clips made by clips.py; the misread sentences are listed, with a better take
# where there is one.
#
#   sh run.sh CLIPS_DIR
#
# Where the models run (from the environment or the film.env file outside the repository, see ../film.env.example):
#   LISTEN_HOST   ssh destination of the machine with the models; empty or "local" runs them on this machine
#   LISTEN_DIR    folder there holding venv/ (faster-whisper, funasr, pypinyin, numpy) and models.env
#                 (absolute, or relative to the login folder on LISTEN_HOST)
#   LISTEN_DEVICE cpu to run without a GPU (slower)
# models.env on that machine: WHISPER_MODEL=…, PARAFORMER_MODEL=… (folders or hub names) and GPUS="0 1": the cards to
# use, the last one for paraformer, the others share whisper.
# Results land in CLIPS_DIR: misread.txt (the list), rank.jsonl (every take judged), picks.json (better takes).
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
ENV_FILE=${FILM_ENV:-$HOME/.config/chattutorial/film.env}
# shellcheck disable=SC1090
[ -f "$ENV_FILE" ] && . "$ENV_FILE"
CLIPS=$(cd "${1:?usage: sh run.sh CLIPS_DIR}" && pwd)
NAME=$(basename "$CLIPS")
HOST=${LISTEN_HOST:-local}
DIR=${LISTEN_DIR:?set LISTEN_DIR: the folder with venv/ and models.env}
DEVICE=${LISTEN_DEVICE:-}
[ -f "$CLIPS/index.jsonl" ] || { echo "no index.jsonl in $CLIPS: run clips.py first"; exit 1; }

if [ "$HOST" = local ]; then
  mkdir -p "$DIR"
  rm -rf "${DIR:?}/$NAME"
  cp -R "$CLIPS" "$DIR/$NAME"
  cp "$HERE/recognise.py" "$HERE/rank.py" "$HERE/job.sh" "$DIR/"
  (cd "$DIR" && NAME=$NAME LISTEN_DEVICE=$DEVICE sh job.sh)
  cp "$DIR/$NAME/rank.jsonl" "$DIR/$NAME/picks.json" "$DIR/$NAME/misread.txt" "$CLIPS/"
else
  TAR="$CLIPS.tar"
  COPYFILE_DISABLE=1 tar cf "$TAR" -C "$(dirname "$CLIPS")" "$NAME"
  ssh "$HOST" "mkdir -p '$DIR'"
  python3 "$HERE/send.py" "$TAR" "$HOST" "$DIR/$NAME.tar"
  rm -f "$TAR"
  scp -q "$HERE/recognise.py" "$HERE/rank.py" "$HERE/job.sh" "$HOST:$DIR/"
  ssh "$HOST" "cd '$DIR' && rm -rf '$NAME' && tar xf '$NAME.tar' && rm -f '$NAME.tar' && NAME='$NAME' LISTEN_DEVICE='$DEVICE' sh job.sh"
  scp -q "$HOST:$DIR/$NAME/rank.jsonl" "$HOST:$DIR/$NAME/picks.json" "$HOST:$DIR/$NAME/misread.txt" "$CLIPS/"
fi
cat "$CLIPS/misread.txt"

#!/bin/sh
# Put one course (or one changed lesson of it) on a running tutorial site without publishing the whole site.
#
#   sh place_course.sh SITE_DIR COURSE_ID COURSE_PATH [MEDIA_SUBDIR]            show what would change (dry run)
#   sh place_course.sh SITE_DIR COURSE_ID COURSE_PATH [MEDIA_SUBDIR] --apply    do it
#
# SITE_DIR     the local site folder (the one with site.yml)
# COURSE_ID    the course's id in site.yml, e.g. extras
# COURSE_PATH  its folder relative to SITE_DIR, e.g. courses/extras
# MEDIA_SUBDIR a folder of the local film library ($TUTORIAL_FILMS) to send along, e.g. 9-extras
#
# Machine values (environment, or the film.env file outside the repository; see film.env.example):
#   TUTORIAL_HOST     ssh destination of the server
#   TUTORIAL_DIR      the site folder on the server (holds site.yml), absolute or relative to the login folder
#   TUTORIAL_MEDIA    the film folder on the server
#   TUTORIAL_FILMS    the local film library (only with MEDIA_SUBDIR)
#   TUTORIAL_SERVICE  the systemd user unit to restart (optional; the library is re-read on every request anyway)
#   TUTORIAL_URL      the public address, for the check at the end (optional)
#
# Why not a full publish: when the server runs another engine commit or its site.yml has lines this checkout lacks,
# a full publish rolls them back. This sends only the course folder (never its .chattutorial/ data or
# tutorial.local.yml), the one film folder, and adds the course's line to the server's site.yml if it is missing,
# after a dated backup of that file.
set -eu
ENV_FILE=${FILM_ENV:-$HOME/.config/chattutorial/film.env}
# shellcheck disable=SC1090
[ -f "$ENV_FILE" ] && . "$ENV_FILE"
APPLY=
ARGS=
for a in "$@"; do
  if [ "$a" = --apply ]; then APPLY=1; else ARGS="$ARGS $a"; fi
done
# shellcheck disable=SC2086
set -- $ARGS
SITE=${1:?usage: sh place_course.sh SITE_DIR COURSE_ID COURSE_PATH [MEDIA_SUBDIR] [--apply]}
ID=${2:?course id}
CPATH=${3:?course path}
SUB=${4:-}
HOST=${TUTORIAL_HOST:?set TUTORIAL_HOST}
DIR=${TUTORIAL_DIR:?set TUTORIAL_DIR}
case "$ID" in *[!A-Za-z0-9_-]*) echo "course id: letters, digits, - and _ only"; exit 1;; esac
[ -f "$SITE/$CPATH/tutorial.yml" ] || { echo "no $SITE/$CPATH/tutorial.yml"; exit 1; }
DRY=-n
[ -n "$APPLY" ] && DRY=

echo "== course folder $CPATH -> $HOST:$DIR/$CPATH"
[ -n "$APPLY" ] && ssh "$HOST" "mkdir -p '$DIR/$CPATH'"
rsync -a $DRY -i --delete --exclude=/.chattutorial/ --exclude=/tutorial.local.yml "$SITE/$CPATH/" "$HOST:$DIR/$CPATH/"
if [ -n "$SUB" ]; then
  FILMS=${TUTORIAL_FILMS:?set TUTORIAL_FILMS}
  MEDIA=${TUTORIAL_MEDIA:?set TUTORIAL_MEDIA}
  echo "== films $FILMS/$SUB -> $HOST:$MEDIA/$SUB"
  [ -n "$APPLY" ] && ssh "$HOST" "mkdir -p '$MEDIA/$SUB'"
  rsync -a $DRY -i --exclude='.*' "$FILMS/$SUB/" "$HOST:$MEDIA/$SUB/"
fi

echo "== site.yml on the server"
# shellcheck disable=SC2029
ssh "$HOST" "cd '$DIR' && ID='$ID' CPATH='$CPATH' APPLY='$APPLY' python3 -" <<'PY'
import os, re, shutil, time
id_, path, apply = os.environ["ID"], os.environ["CPATH"], os.environ["APPLY"]
lines = open("site.yml", encoding="utf-8").read().splitlines(keepends=True)
start = next((i for i, l in enumerate(lines) if re.match(r"courses:\s*$", l)), None)
if start is None:
    raise SystemExit("site.yml has no top-level `courses:` list: add the course by hand")
end = start + 1
while end < len(lines) and (lines[end].startswith((" ", "-", "\t")) or not lines[end].strip()):
    end += 1
block = "".join(lines[start:end])
if re.search(r"id:\s*['\"]?%s['\"]?\s*[,}\n]" % re.escape(id_), block):
    print(f"already lists {id_}")
else:
    line = f"- {{id: {id_}, path: {path}}}\n"
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1
    if not apply:
        print(f"would add after line {end}: {line.strip()}")
    else:
        backup = f"site.yml.before-{id_}-{time.strftime('%Y%m%d%H%M%S')}"
        shutil.copy2("site.yml", backup)
        lines.insert(end, line)
        open("site.yml", "w", encoding="utf-8").writelines(lines)
        print(f"added {line.strip()} (backup {backup})")
PY

if [ -z "$APPLY" ]; then
  echo "dry run: nothing changed. Run again with --apply."
  exit 0
fi
if [ -n "${TUTORIAL_SERVICE:-}" ]; then
  # shellcheck disable=SC2029
  ssh "$HOST" "XDG_RUNTIME_DIR=/run/user/\$(id -u) systemctl --user restart '$TUTORIAL_SERVICE'" && echo "restarted $TUTORIAL_SERVICE"
fi
if [ -n "${TUTORIAL_URL:-}" ]; then
  sleep 2
  python3 "$(cd "$(dirname "$0")" && pwd)/site_check.py" "$TUTORIAL_URL" --course "$ID"
fi

#!/bin/sh
set -eu

# Auto backup script for selected folders. Designed to be run from cron.
# - Adds all files from `mainapp` except __pycache__, migrations and static
# - Adds all files from `timepilot` except __pycache__
# - Commits if there are staged changes and pushes to origin/master

PROJECT_DIR="/home/timepilot/django-projekt"
LOCK_DIR="/tmp/auto_backup.lock"
LOGFILE="/home/timepilot/auto_backup.log"

PATH=/usr/local/bin:/usr/bin:/bin

timestamp() { date +"%Y-%m-%d %H:%M:%S"; }

echo "$(timestamp) - starting auto_backup" >> "$LOGFILE" 2>&1 || true

# simple lock to avoid concurrent runs
if ! mkdir "$LOCK_DIR" 2>/dev/null; then
  echo "$(timestamp) - another backup run is in progress, exiting" >> "$LOGFILE" 2>&1 || true
  exit 0
fi
trap 'rm -rf "$LOCK_DIR"' EXIT INT TERM

cd "$PROJECT_DIR" || {
  echo "$(timestamp) - cannot cd to $PROJECT_DIR" >> "$LOGFILE" 2>&1 || true
  exit 1
}

# Ensure .git exists
if [ ! -d .git ]; then
  echo "$(timestamp) - not a git repository" >> "$LOGFILE" 2>&1 || true
  exit 1
fi

# Add files from mainapp excluding __pycache__, migrations and static
if [ -d mainapp ]; then
  echo "$(timestamp) - staging mainapp (exclusions: __pycache__, migrations, static)" >> "$LOGFILE" 2>&1 || true
  find mainapp \
    -type d \( -name '__pycache__' -o -name 'migrations' -o -name 'static' \) -prune \
    -o -type f -print0 | xargs -0 --no-run-if-empty git add -- 2>>"$LOGFILE" || true
fi

# Add files from timepilot excluding __pycache__
if [ -d timepilot ]; then
  echo "$(timestamp) - staging timepilot (exclude __pycache__)" >> "$LOGFILE" 2>&1 || true
  find timepilot \
    -type d -name '__pycache__' -prune -o -type f -print0 | xargs -0 --no-run-if-empty git add -- 2>>"$LOGFILE" || true
fi

# Optionally add other folders here

# Exit if nothing staged
if git diff --staged --quiet; then
  echo "$(timestamp) - no changes to commit" >> "$LOGFILE" 2>&1 || true
  exit 0
fi

# Commit and push
COMMIT_MSG="Auto backup: $(date +"%Y-%m-%d %H:%M:%S")"
echo "$(timestamp) - committing changes" >> "$LOGFILE" 2>&1 || true
git commit -m "$COMMIT_MSG" >> "$LOGFILE" 2>&1 || true

echo "$(timestamp) - pushing to origin/master" >> "$LOGFILE" 2>&1 || true
# If upstream not set, this will set it
git push origin HEAD:master >> "$LOGFILE" 2>&1 || {
  echo "$(timestamp) - git push failed" >> "$LOGFILE" 2>&1 || true
  exit 1
}

echo "$(timestamp) - auto_backup finished successfully" >> "$LOGFILE" 2>&1 || true

exit 0
set -e
cd /home/timepilot/django-projekt

git add mainapp/templates 
git add mainapp/views.py
git add mainapp/urls.py
git add timepilot/settings.py
git add manage.py
git add timepilot/urls.py
git add timepilot/wsgi.py

if git diff --staged --quiet; then
echo "$(date): No changes to commit."
exit 0
fi
git commit -m "Auto backup: $(date '+%Y-%m-%d %H:%M:%S')"
git push origin master

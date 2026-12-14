#!/bin/zsh
# Set up the Mac mini as the job runner: PostgreSQL 16, the job database, the Python
# environment, and (optionally) the database and raw files moved from the build server.
# Safe to re-run: every step checks before it acts. It never uses sudo; the steps that
# need an administrator are printed at the end.
#
# Usage, from the repository root:
#   ops/mac-setup.sh                                   empty database, migrations only
#   ops/mac-setup.sh --dump iexf.dump --raw raw.tar    restore the moved database and raw files
set -euo pipefail

dump="" rawtar=""
while (( $# )); do
  case "$1" in
    --dump) dump="$2"; shift 2 ;;
    --raw) rawtar="$2"; shift 2 ;;
    *) echo "unknown argument: $1"; exit 2 ;;
  esac
done

home="$(pwd)"
[[ -f "$home/pyproject.toml" && -d "$home/ops/launchd" ]] || { echo "run from the repository root"; exit 1; }
[[ "$(uname)" == Darwin ]] || { echo "this script is for macOS"; exit 1; }
command -v brew >/dev/null || { echo "install Homebrew first: https://brew.sh"; exit 1; }

echo "== packages"
for pkg in uv postgresql@16; do
  brew list --versions "$pkg" >/dev/null || brew install "$pkg"
done
pgbin="$(brew --prefix postgresql@16)/bin"
export PATH="$pgbin:$PATH"
grep -q "brew shellenv" "$HOME/.zprofile" 2>/dev/null \
  || echo "eval \"\$($(brew --prefix)/bin/brew shellenv)\"" >> "$HOME/.zprofile"
grep -q "postgresql@16/bin" "$HOME/.zprofile" 2>/dev/null \
  || echo "export PATH=\"$pgbin:\$PATH\"" >> "$HOME/.zprofile"   # launchd jobs use a login shell
brew services list | grep -q "^postgresql@16 *started" || brew services start postgresql@16
until pg_isready -q -h localhost; do sleep 1; done

echo "== job database"
if [[ ! -f .env ]]; then
  cp .env.example .env
  chmod 600 .env
fi
if ! grep -q "^DATABASE_URL=postgresql" .env; then
  password="$(openssl rand -hex 16)"
  psql -h localhost -d postgres -qtc "SELECT 1 FROM pg_roles WHERE rolname = 'iexf'" | grep -q 1 \
    || psql -h localhost -d postgres -qc "CREATE ROLE iexf LOGIN PASSWORD '$password'"
  psql -h localhost -d postgres -qc "ALTER ROLE iexf PASSWORD '$password'"
  sed -i '' "s|^DATABASE_URL=.*|DATABASE_URL=postgresql://iexf:$password@localhost/iexf|" .env
  echo "DATABASE_URL written to .env (local only, readable by you alone)"
fi
psql -h localhost -d postgres -qtc "SELECT 1 FROM pg_database WHERE datname = 'iexf'" | grep -q 1 \
  || createdb -h localhost -O iexf iexf
set -a; source .env; set +a

if [[ -n "$dump" ]]; then
  rows="$(psql "$DATABASE_URL" -qtAc "SELECT count(*) FROM information_schema.tables WHERE table_schema = 'public'")"
  if [[ "$rows" != 0 ]]; then
    echo "the job database already has tables; not restoring over them"
  else
    echo "restoring $dump (several minutes)"
    pg_restore --no-owner --no-acl --role=iexf -d "$DATABASE_URL" "$dump"
  fi
fi

echo "== Python environment"
uv sync --frozen
uv run iexf migrate

if [[ -n "$rawtar" ]]; then
  echo "== raw files"
  mkdir -p data/raw
  tar -xkf "$rawtar" -C data/raw   # -k: never replace a file already here (invariant 3)
fi
if [[ -n "$dump" || -n "$rawtar" ]]; then
  uv run iexf raw-check
fi

echo "== checks"
uv run iexf status || true
cat <<'EOF'

Left for you (needs an administrator, or a value only you have):
  1. Time zone: sudo systemsetup -settimezone Asia/Kolkata
  2. Keep the machine awake for the 07:15 to 23:30 jobs:
       sudo pmset -a sleep 0 disksleep 0 && sudo pmset -a autorestart 1
  3. In .env fill PUBLISH_DATABASE_URL (Neon owner connection string), SMTP_URL,
     ALERT_EMAIL_TO and IEXF_USER_AGENT. BLOB_READ_WRITE_TOKEN is optional.
  4. One run by hand: set -a; source .env; set +a; uv run iexf daily --no-refresh && uv run iexf publish
  5. Then install the schedules: ops/launchd/install.sh
EOF

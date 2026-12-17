#!/usr/bin/env bash
set -eo pipefail

# Prompts must never consume the script when the installer is piped to bash.
case "${1:-}" in
  --defaults) USE_DEFAULTS=true ;;
  "") USE_DEFAULTS=false ;;
  *) echo "Usage: bash install.sh [--defaults]" >&2; exit 2 ;;
esac

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

section() {
  echo -e "\n${GREEN}==> $1${NC}"
}

warn() {
  echo -e "${YELLOW}Warning:${NC} $1"
}

error() {
  echo -e "${RED}Error:${NC} $1"
}

prompt_value() {
  local prompt="$1"
  local default="$2"
  local value
  read -r -p "$prompt [$default]: " value </dev/tty || return 1
  if [ -z "$value" ]; then
    value="$default"
  fi
  printf '%s' "$value"
}

prompt_secret() {
  local value
  read -r -s -p "$1: " value </dev/tty || return 1
  printf '\n' >&2
  printf '%s' "$value"
}

prompt_yes_no() {
  local prompt="$1"
  local default="$2"
  local reply
  while true; do
    read -r -p "$prompt [$default]: " reply </dev/tty || return 1
    reply="${reply:-$default}"
    case "${reply,,}" in
      y|yes) printf 'True'; return 0 ;;
      n|no) printf 'False'; return 0 ;;
      *) echo "Please answer y or n." >&2 ;;
    esac
  done
}

validate_float() {
  local value="$1"
  [[ "$value" =~ ^-?[0-9]+([.][0-9]+)?$ ]]
}

REPO_URL="https://github.com/bjadda/Waveshare-ePaper-10.85-dashboard.git"
INSTALL_DIR="$HOME/dashboard"
MAIN_FILE="$INSTALL_DIR/main.py"
CONFIG_FILE="$INSTALL_DIR/dashboard_config.json"
VENV="$INSTALL_DIR/.venv"
SERVICE_TEMPLATE="$INSTALL_DIR/systemd/epaper-dashboard.service"
SERVICE_FILE="/etc/systemd/system/epaper-dashboard.service"
DASH_USER="$(id -un)"
DASH_USER_ESC="$(printf '%s' "$DASH_USER" | sed 's/[\\/&]/\\&/g')"

section "Checking environment"
if [ "$(id -u)" -eq 0 ]; then
  error "Run as your regular Pi user. The installer uses sudo as needed."
  exit 1
fi

IS_RPI=false
if grep -q "Raspberry Pi" /proc/cpuinfo 2>/dev/null; then
  IS_RPI=true
elif [ -f /proc/device-tree/model ] && grep -q "Raspberry Pi" /proc/device-tree/model 2>/dev/null; then
  IS_RPI=true
fi

if [ "$IS_RPI" = false ]; then
  warn "Raspberry Pi model could not be detected."
fi

section "Installing Raspberry Pi OS dependencies"
sudo apt-get update
sudo apt-get install -y git ca-certificates python3-venv python3-pil python3-requests \
  python3-spidev python3-gpiozero python3-lgpio iputils-ping

section "Cloning/updating repository"
if [ -d "$INSTALL_DIR/.git" ]; then
  echo "Repository already exists at $INSTALL_DIR"
  case "$(git -C "$INSTALL_DIR" remote get-url origin)" in
    "$REPO_URL"|"${REPO_URL%.git}"|git@github.com:bjadda/Waveshare-ePaper-10.85-dashboard.git) ;;
    *) error "Unexpected origin at $INSTALL_DIR. Existing files were left alone."; exit 1 ;;
  esac
  if [ -n "$(git -C "$INSTALL_DIR" status --porcelain --untracked-files=no)" ]; then
    error "Local edits in $INSTALL_DIR. Commit or stash them before upgrading."
    exit 1
  fi
  if [ "$(git -C "$INSTALL_DIR" branch --show-current)" != main ]; then
    error "The dashboard checkout is not on main. Switch to main before upgrading."
    exit 1
  fi
  git -C "$INSTALL_DIR" pull --ff-only origin main
elif [ -d "$INSTALL_DIR" ] && [ -n "$(ls -A "$INSTALL_DIR")" ]; then
  error "$INSTALL_DIR exists and is not empty, but is not a git repository."
  exit 1
else
  git clone "$REPO_URL" "$INSTALL_DIR"
fi

cd "$INSTALL_DIR"

section "Enabling SPI"
if command -v raspi-config >/dev/null 2>&1; then
  sudo raspi-config nonint do_spi 0 || warn "Failed to enable SPI automatically. Please verify with raspi-config."
else
  warn "raspi-config not found. Please ensure SPI is enabled manually."
fi

# Use the OS builds of Pillow and GPIO on ARMv6. Optional widget packages
# live in a venv so pip never has to modify the system interpreter.
python3 -m venv --system-site-packages "$VENV"
"$VENV/bin/python" -c 'import gpiozero, lgpio, PIL, requests, spidev'

section "Collecting configuration"
if [ ! -f "$MAIN_FILE" ]; then
  error "Expected file not found: $MAIN_FILE"
  exit 1
fi

configure_new_dashboard() (
  umask 077
  echo "Set a location for weather and sunrise/sunset. Leave both values at zero to skip."
  GPS_LAT="$(prompt_value 'GPS latitude' 0.0)"
  GPS_LON="$(prompt_value 'GPS longitude' 0.0)"
  if ! validate_float "$GPS_LAT" || ! validate_float "$GPS_LON" ||
      ! awk -v lat="$GPS_LAT" -v lon="$GPS_LON" 'BEGIN { exit !(lat >= -90 && lat <= 90 && lon >= -180 && lon <= 180) }'; then
    error "Use a latitude between -90 and 90 and a longitude between -180 and 180."
    exit 1
  fi

  echo -e "\nEnable optional widgets (y/n):"
  ENABLE_STRAVA="$(prompt_yes_no 'Strava (activity stats)' n)"
  ENABLE_BAMBU="$(prompt_yes_no 'Bambu Lab (3D printer status)' n)"
  ENABLE_ROBOROCK="$(prompt_yes_no 'Roborock (vacuum status)' n)"
  ENABLE_ANTIGRAVITY="$(prompt_yes_no 'Antigravity (requires your own OAuth client, see docs/legacy-privacy.md)' n)"
  ENABLE_CLAUDE="$(prompt_yes_no 'Claude (usage limits)' n)"
  ENABLE_OPENAI="$(prompt_yes_no 'OpenAI/Codex (usage limits)' n)"
  ENABLE_SPOTIFY="$(prompt_yes_no 'Spotify via Last.fm (now playing)' n)"

  BAMBU_IP=""
  BAMBU_SERIAL=""
  BAMBU_ACCESS_CODE=""
  ROBOROCK_EMAIL=""
  LASTFM_API_KEY=""
  LASTFM_USERNAME=""

  if [ "$ENABLE_BAMBU" = "True" ]; then
    BAMBU_IP="$(prompt_value 'Bambu printer IP address' '')"
    BAMBU_SERIAL="$(prompt_value 'Bambu printer Serial Number' '')"
    BAMBU_ACCESS_CODE="$(prompt_secret 'Bambu printer Access Code')"
  fi

  if [ "$ENABLE_ROBOROCK" = "True" ]; then
    ROBOROCK_EMAIL="$(prompt_value 'Roborock account email' '')"
  fi

  if [ "$ENABLE_SPOTIFY" = "True" ]; then
    LASTFM_API_KEY="$(prompt_secret 'Last.fm API Key')"
    LASTFM_USERNAME="$(prompt_value 'Last.fm Username' '')"
  fi

  if [ ! -e "$INSTALL_DIR/config.env" ]; then
    section "Writing config.env"
    cat > "$INSTALL_DIR/config.env" <<CFG
LOCATION_LAT=$GPS_LAT
LOCATION_LON=$GPS_LON
ENABLE_STRAVA=$ENABLE_STRAVA
ENABLE_BAMBU=$ENABLE_BAMBU
ENABLE_ROBOROCK=$ENABLE_ROBOROCK
ENABLE_ANTIGRAVITY=$ENABLE_ANTIGRAVITY
ENABLE_CLAUDE=$ENABLE_CLAUDE
ENABLE_OPENAI=$ENABLE_OPENAI
ENABLE_SPOTIFY=$ENABLE_SPOTIFY
BAMBU_IP=$BAMBU_IP
BAMBU_SERIAL=$BAMBU_SERIAL
BAMBU_ACCESS_CODE=$BAMBU_ACCESS_CODE
ROBOROCK_EMAIL=$ROBOROCK_EMAIL
LASTFM_API_KEY=$LASTFM_API_KEY
LASTFM_USERNAME=$LASTFM_USERNAME
CFG
  fi

  section "Writing dashboard_config.json"
  export CONFIG_FILE GPS_LAT GPS_LON ENABLE_STRAVA ENABLE_BAMBU ENABLE_ROBOROCK ENABLE_ANTIGRAVITY ENABLE_CLAUDE ENABLE_OPENAI ENABLE_SPOTIFY
  export BAMBU_IP BAMBU_SERIAL BAMBU_ACCESS_CODE ROBOROCK_EMAIL LASTFM_API_KEY LASTFM_USERNAME
  python3 - <<'PY'
import os
import pathlib

from dashboard import dashboard_config, dashboard_defaults

path = pathlib.Path(os.environ["CONFIG_FILE"])
config = {}

def enabled(name):
    return os.environ.get(name) == "True"

def value(name):
    return os.environ.get(name, "").strip()

config["version"] = dashboard_config.CONFIG_VERSION
config["location"] = {
    "lat": float(os.environ["GPS_LAT"]),
    "lon": float(os.environ["GPS_LON"])
}
widgets = config.setdefault("widgets", {})
widgets.update({
    "strava": enabled("ENABLE_STRAVA"),
    "bambu": enabled("ENABLE_BAMBU"),
    "roborock": enabled("ENABLE_ROBOROCK"),
    "antigravity": enabled("ENABLE_ANTIGRAVITY"),
    "claude": enabled("ENABLE_CLAUDE"),
    "openai": enabled("ENABLE_OPENAI"),
    "spotify": enabled("ENABLE_SPOTIFY")
})

integrations = config.setdefault("integrations", {})
bambu = integrations.setdefault("bambu", {})
if enabled("ENABLE_BAMBU") or any(value(name) for name in ("BAMBU_IP", "BAMBU_SERIAL", "BAMBU_ACCESS_CODE")):
    bambu["ip"] = value("BAMBU_IP")
    bambu["serial"] = value("BAMBU_SERIAL")
    bambu["access_code"] = value("BAMBU_ACCESS_CODE")

roborock = integrations.setdefault("roborock", {})
if enabled("ENABLE_ROBOROCK") or value("ROBOROCK_EMAIL"):
    roborock["email"] = value("ROBOROCK_EMAIL")

lastfm = integrations.setdefault("lastfm", {})
if enabled("ENABLE_SPOTIFY") or any(value(name) for name in ("LASTFM_API_KEY", "LASTFM_USERNAME")):
    lastfm["api_key"] = value("LASTFM_API_KEY")
    lastfm["username"] = value("LASTFM_USERNAME")

openai = integrations.setdefault("openai", {})
openai.setdefault("label", "OPENAI / CODEX")
openai.setdefault("project_ids", [])
openai.setdefault("model_filters", ["gpt-5-codex", "gpt-5.3-codex", "codex-mini-latest"])

dashboard_config.save_config(path.parent, config, dashboard_defaults.dashboard_config_defaults())
PY
)

if [ -f "$CONFIG_FILE" ]; then
  echo "Preserving existing $CONFIG_FILE and widget credentials."
elif [ "$USE_DEFAULTS" = true ]; then
  install -m 600 config/dashboard_config.example.json "$CONFIG_FILE"
else
  configure_new_dashboard
fi

section "Checking optional widget dependencies"
"$VENV/bin/python" - <<'PY'
import json
from pathlib import Path
import subprocess
import sys

widgets = json.loads(Path("dashboard_config.json").read_text(encoding="utf-8")).get("widgets", {})
packages = []
if widgets.get("bambu"):
    packages.append("paho-mqtt>=2,<3")
if widgets.get("roborock"):
    packages.extend(["aiomqtt", "python-roborock"])
if Path("token.json").exists():
    packages.extend(["google-api-python-client", "google-auth-httplib2", "google-auth-oauthlib"])
if packages:
    subprocess.run([sys.executable, "-m", "pip", "install", *packages], check=True)
PY

section "Installing systemd service"
if [ ! -f "$SERVICE_TEMPLATE" ]; then
  error "Service template $SERVICE_TEMPLATE not found."
  exit 1
fi

sed "s/%i/$DASH_USER_ESC/g" "$SERVICE_TEMPLATE" | sudo tee "$SERVICE_FILE" >/dev/null
sudo systemctl daemon-reload
sudo systemctl enable epaper-dashboard
if [ -c /dev/spidev0.0 ] && [ -c /dev/spidev0.1 ]; then
  sudo systemctl restart epaper-dashboard
else
  warn "SPI is not active yet. Reboot after enabling SPI. The dashboard will start on boot."
fi

section "Installation complete"
echo "Service commands:"
echo "  sudo systemctl status epaper-dashboard"
echo "  sudo systemctl restart epaper-dashboard"
echo "  sudo systemctl stop epaper-dashboard"
echo "  journalctl -u epaper-dashboard -f"
echo ""
echo "Configurator:"
echo "  python3 ~/dashboard/config_server.py --host 127.0.0.1 --port 8080"
echo ""
echo "OAuth reminder: for each enabled OAuth widget (Strava, Claude, OpenAI/Codex), run once as user '$DASH_USER':"
echo "  sudo systemctl stop epaper-dashboard"
echo "  ~/dashboard/.venv/bin/python ~/dashboard/main.py"
echo "Complete each prompt, then restart service: sudo systemctl restart epaper-dashboard"

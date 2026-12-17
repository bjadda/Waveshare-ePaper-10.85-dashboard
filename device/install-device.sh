#!/usr/bin/env bash
# From an unpacked release, run: bash device/install-device.sh
# To revert the most recent update: bash ~/paperboard/current/device/install-device.sh --rollback
set -euo pipefail
umask 077
exec 3>&1 1>&2
stage() { printf 'PAPERBOARD_STAGE %s %s\n' "$1" "$2" >&3; }
fail() { printf 'PAPERBOARD_ERROR %s\n' "$1"; exit 1; }
as_root() { sudo -n "$@"; }
control() { as_root systemctl "$@"; }

stage 5 "Checking device"
owner=$(id -un)
[[ $(id -u) != 0 ]] || fail "Run as the regular Raspberry Pi user."
[[ $owner =~ ^[a-zA-Z_][a-zA-Z0-9_-]*$ && $HOME =~ ^/[a-zA-Z0-9_./-]+$ ]] || fail "Unsupported login or home path."
as_root true || fail "Passwordless sudo is required for installation."
base="$HOME/paperboard"
current="$base/current"
system=/etc/systemd/system
backups=/var/lib/paperboard
mkdir -p "$base/releases"
exec 9>"$base/install.lock"
flock -n 9 || fail "Another Paperboard installation is running."
panel=epaper-dashboard.service
services=("$panel" paperboard-web.service paperboard-restart.path)
# 90-*.conf would be read BEFORE house.conf, which would override our ExecStart.
units=("$panel" "$panel.d/zz-paperboard.conf" paperboard-web.service
       paperboard-restart.path paperboard-restart.service)

switch_to() {
    local target=$1
    if [[ -z $target ]]; then
        if [[ -L $current ]]; then unlink "$current"; fi
        return
    fi
    [[ $target == "$base"/releases/* && -d $target ]] || return 1
    ln -s "$target" "$base/.switch-$$" || return 1
    mv -Tf "$base/.switch-$$" "$current"
}

save_previous() {
    local unit
    mkdir "$release/.rollback"
    printf '%s\n' "$previous" >"$release/.rollback/previous"
    as_root install -d -m 0700 "$backups" "$backup"
    for unit in "${units[@]}"; do
        if as_root test -L "$system/$unit"; then
            fail "A managed unit is a symbolic link. No changes were applied."
        elif as_root test -f "$system/$unit"; then
            as_root cp -p "$system/$unit" "$backup/${unit##*/}"
        fi
    done
    for unit in "${services[@]}"; do
        if control is-enabled --quiet "$unit" 2>/dev/null; then
            touch "$release/.rollback/$unit.enabled"
        fi
        if control is-active --quiet "$unit"; then
            touch "$release/.rollback/$unit.active"
        fi
    done
    touch "$release/.rollback/ready"
}

rollback() {
    local unit failed=0
    [[ -f $release/.rollback/ready ]] && as_root test -d "$backup" || return 1
    read -r previous <"$release/.rollback/previous" || return 1
    # Never ask systemd to execute anything from the caller's backup directory.
    for unit in paperboard-restart.path paperboard-web.service "$panel"; do
        control stop "$unit" 2>/dev/null || true
        if [[ ! -f $release/.rollback/$unit.enabled ]]; then
            control disable "$unit" 2>/dev/null || true
        fi
    done
    switch_to "$previous" || return 1
    for unit in "${units[@]}"; do
        if as_root test -f "$backup/${unit##*/}"; then
            as_root cp -p "$backup/${unit##*/}" "$system/$unit" || failed=1
        else
            as_root rm -f -- "$system/$unit" || failed=1
        fi
    done
    control daemon-reload || failed=1
    for unit in "${services[@]}"; do
        if [[ -f $release/.rollback/$unit.enabled ]]; then control enable "$unit" || failed=1; fi
        if [[ -f $release/.rollback/$unit.active ]]; then control start "$unit" || failed=1; fi
    done
    return "$failed"
}

previous=
if [[ -L $current ]]; then
    previous=$(readlink -f "$current")
    [[ $previous == "$base"/releases/* && -d $previous ]] || fail "Unrecognized current release."
elif [[ -e $current ]]; then
    fail "The current release path must be a symlink."
fi
if [[ ${1:-} == --rollback ]]; then
    [[ -n $previous ]] || fail "No active release to revert."
    release=$previous
    backup="$backups/${release##*/}"
    rollback || fail "Recovery failed. Check systemd status."
    stage 100 "Previous services restored"
    exit 0
fi
[[ $# == 0 ]] || fail "Usage: bash device/install-device.sh [--rollback]"
source_dir=$(cd "$(dirname "$0")/.." && pwd -P)
cd "$source_dir"
for item in main.py paperboard.py studio_server.py config_server.py dashboard fnt ink_assets icons lib/waveshare_epd/zero_sync.py studio device/prepare.py device/systemd device/check-startup.py device/panel-off.py; do
    [[ -e $item ]] || fail "The installation bundle is incomplete."
done

stage 15 "Checking dependencies"
missing=()
for pkg in python3 python3-venv python3-pil python3-requests python3-spidev python3-gpiozero \
           python3-lgpio iputils-ping openssl ca-certificates python3-paho-mqtt; do
    if [[ $(dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null || true) != 'install ok installed' ]]; then
        missing+=("$pkg")
    fi
done
if (( ${#missing[@]} )); then
    if ! as_root env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${missing[@]}"; then
        as_root apt-get update
        as_root env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends "${missing[@]}"
    fi
fi
if ! python3 -c 'import qrcode' 2>/dev/null; then
    as_root env DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends python3-qrcode ||
        echo 'Optional first-boot QR unavailable. Use the address on screen.'
fi
export PYTHONDONTWRITEBYTECODE=1
venv="$base/venv"
if [[ ! -x $venv/bin/python ]]; then
    if [[ -x $HOME/dashboard/.venv/bin/python ]] &&
       "$HOME/dashboard/.venv/bin/python" -c 'import gpiozero, lgpio, PIL, requests, spidev' 2>/dev/null; then
        venv="$HOME/dashboard/.venv"
    else
        python3 -m venv --system-site-packages --without-pip "$venv"
    fi
fi
python="$venv/bin/python"
"$python" -c 'import gpiozero, lgpio, PIL, requests, spidev'

stage 30 "Enabling SPI"
spi_ready() { [[ -c /dev/spidev0.0 && -c /dev/spidev0.1 ]]; }
if ! spi_ready; then
    as_root raspi-config nonint do_spi 0
    for _ in {1..10}; do spi_ready && break; sleep 1; done
    spi_ready || fail "SPI was enabled. Reboot the Pi and rerun this installer."
fi

stage 40 "Staging release"
release=$(mktemp -d "$base/releases/$(date -u +%Y%m%dT%H%M%SZ)-XXXXXXXX")
backup="$backups/${release##*/}"
for item in main.py paperboard.py studio_server.py config_server.py config dashboard device fnt ink_assets icons lib studio; do
    if [[ -e $item ]]; then cp -R "$item" "$release/"; fi
done
old=${previous:-"$HOME/dashboard"}
for item in dashboard_config.json hub.json config.env credentials.json token.json strava_token.json \
            roborock_session.pkl roborock_stats.json antigravity_creds.json claude_creds.json openai_creds.json; do
    if [[ -f $old/$item ]]; then install -m 0600 "$old/$item" "$release/$item"; fi
done
cd "$release"
"$python" studio/editor/build.py
stage 55 "Preparing configuration and HTTPS"
"$python" device/prepare.py | while IFS= read -r line; do
    case "$line" in
        "Dashboard address "*|"Certificate SHA-256 "*) printf '%s\n' "$line" >&3 ;;
        *) printf '%s\n' "$line" ;;
    esac
done
"$python" -c 'import main, paperboard, studio_server'
for unit in "${units[@]}"; do
    name=${unit##*/}
    sed -e "s|@USER@|$owner|g" -e "s|@HOME@|$HOME|g" -e "s|@PYTHON@|$python|g" \
        "device/systemd/$name" >".$name.install"
done

stage 65 "Saving recovery point"
save_previous
recover() {
    local rc=$?
    trap - EXIT HUP INT TERM
    if (( rc )); then
        if rollback; then
            echo "PAPERBOARD_ERROR Startup failed. Previous services restored."
        else
            echo "PAPERBOARD_ERROR Startup and automatic recovery failed. Check systemd status."
        fi
    fi
    exit "$rc"
}
trap recover EXIT
trap 'exit 1' HUP INT TERM
stage 75 "Switching services"
if [[ ! -e $base/restart.request ]]; then touch "$base/restart.request"; fi
if ! as_root test -d "$system/$panel.d"; then
    as_root install -d -m 0755 "$system/$panel.d"
fi
for unit in "${units[@]}"; do
    if [[ $unit == "$panel" ]] && as_root test -f "$system/$unit"; then continue; fi
    as_root install -m 0644 ".${unit##*/}.install" "$system/$unit"
done
switch_to "$release"
control daemon-reload
control enable "${services[@]}"
started=$(date +%s)
control restart "${services[@]}"

stage 90 "Checking service startup"
"$python" device/check-startup.py "$started"
trap - EXIT HUP INT TERM
stage 100 "Installation complete"

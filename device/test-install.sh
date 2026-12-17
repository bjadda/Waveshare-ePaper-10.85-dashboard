#!/usr/bin/env bash
# Offline smoke test. Every privileged action and the Pi's Python are simulated.
set -euo pipefail
cd "$(dirname "$0")"
mock=$(mktemp -d "$PWD/mock-XXXXXXXX")
trap 'if [[ $mock == "$PWD"/mock-???????? ]]; then rm -rf -- "$mock"; fi' EXIT
mkdir -p "$mock/device"
cp -R systemd check-startup.py panel-off.py "$mock/device/"
# Git Bash without elevated symlink privileges uses text files for the pointers.
sed -e 's|^system=.*|system="$HOME/units"|' -e 's|^backups=.*|backups="$HOME/backups"|' \
    -e 's|^spi_ready().*|spi_ready() { return 0; }|' \
    -e 's/-L \$current/-f $current/g' install-device.sh >"$mock/device/install-device.sh"
(
    cd "$mock"
    export HOME="$PWD/home"
    mkdir -p dashboard fnt ink_assets icons lib/waveshare_epd studio "$HOME"/{units/epaper-dashboard.service.d,states,dashboard/.venv/bin,eink}
    touch lib/waveshare_epd/zero_sync.py
    touch main.py paperboard.py studio_server.py config_server.py device/prepare.py
    echo 'original' >"$HOME/dashboard/dashboard_config.json"
    echo 'existing' >"$HOME/dashboard/token.json"
    echo 'omit' >"$HOME/dashboard/private.json"
    echo 'legacy' >"$HOME/units/epaper-dashboard.service.d/house.conf"
    echo 'legacy' >"$HOME/units/epaper-dashboard.service"
    echo 'paired' >"$HOME/eink/ha.session"
    touch "$HOME/states/epaper-dashboard.service."{active,enabled}
    cat >"$HOME/dashboard/.venv/bin/python" <<'PY'
#!/usr/bin/env bash
case "$1" in
        -c|studio/editor/build.py) exit 0 ;;
    device/prepare.py) echo 'migrated' >> dashboard_config.json ;;
    device/check-startup.py) test ! -f "$HOME/fail" ;;
    *) exit 99 ;;
esac
PY
    chmod +x "$HOME/dashboard/.venv/bin/python"
    id() { if [[ $1 == -un ]]; then echo mock; else echo 1000; fi; }
    flock() { :; }
    ln() { printf '%s\n' "$2" >"$3"; }
    readlink() { cat "$2"; }
    dpkg-query() {
        if [[ -e $HOME/missing && $3 == python3-lgpio ]]; then return 1; fi
        echo 'install ok installed'
    }
    python3() {
        if [[ $1 == -c && $2 == 'import qrcode' ]]; then return 0; fi
        [[ $1 == -m && $2 == venv && $3 == --system-site-packages && $4 == --without-pip ]] || exit 96
        mkdir -p "$5/bin"
        cp "$HOME/python" "$5/bin/python"
    }
    sudo() {
        [[ $1 == -n ]] || exit 92
        shift
        case "$1" in
            systemctl)
                shift
                local action=$1 item
                shift
                case $action in
                    is-active) test -f "$HOME/states/$2.active" ;;
                    is-enabled) test -f "$HOME/states/$2.enabled" ;;
                    stop) rm -f "$HOME/states/$1.active" ;;
                    disable) rm -f "$HOME/states/$1.enabled" ;;
                    restart|start) for item; do touch "$HOME/states/$item.active"; done ;;
                    enable) for item; do touch "$HOME/states/$item.enabled"; done ;;
                    daemon-reload) : ;;
                    *) exit 93 ;;
                esac ;;
            test|true) "$@" ;;
            apt-get|env)
                [[ -e $HOME/missing ]] || exit 97
                echo "$*" >>"$HOME/apt.log" ;;
            install|cp|rm)
                [[ ${!#} == "$HOME/"* ]] || exit 94
                if [[ $1 == install && $2 == -d ]]; then
                    shift 4
                    mkdir -p "$@"
                else
                    "$@"
                fi ;;
            *) exit 95 ;;
        esac
    }
    export -f id sudo flock ln readlink dpkg-query python3
    script=device/install-device.sh
    bash "$script" >stages
    grep -q '^PAPERBOARD_STAGE 100 ' stages
    link="$HOME/paperboard/current"
    release=$(cat "$link")
    [[ -f $release/lib/waveshare_epd/zero_sync.py && -f $release/device/panel-off.py ]]
    grep -q original "$release/dashboard_config.json"
    grep -q migrated "$release/dashboard_config.json"
    cmp "$release/token.json" "$HOME/dashboard/token.json"
    [[ ! -f $release/private.json ]]
    grep -q 'User=mock' "$HOME/units/paperboard-web.service"
    grep -q 'ExecStart=.*/bin/python paperboard.py' "$HOME/units/epaper-dashboard.service.d/zz-paperboard.conf"
    echo 'custom' >"$release/dashboard_config.json"
    touch "$HOME/fail"
    if bash "$script" >stages 2>failure; then exit 80; fi
    grep -q 'Previous services restored' failure
    [[ $(cat "$link") == "$release" && -e $HOME/states/paperboard-web.service.active ]]
    unlink "$HOME/fail"
    bash "$script" >stages
    next=$(cat "$link")
    [[ $next != "$release" ]]
    grep -q custom "$next/dashboard_config.json"
    bash "$script" --rollback >stages
    [[ $(cat "$link") == "$release" ]]
    bash "$script" --rollback >stages
    [[ ! -e $link && ! -e $HOME/units/paperboard-web.service && ! -e $HOME/states/paperboard-web.service.active ]]
    [[ -e $HOME/states/epaper-dashboard.service.active ]]
    grep -q '^legacy$' "$HOME/units/epaper-dashboard.service.d/house.conf"
    grep -q '^paired$' "$HOME/eink/ha.session"
    [[ $(cat "$HOME/dashboard/dashboard_config.json") == original ]]
    # Re-run with no preinstalled dashboard, unit or venv.
    cp "$HOME/dashboard/.venv/bin/python" "$HOME/python"
    mv "$HOME/dashboard" "$HOME/legacy"
    unlink "$HOME/units/epaper-dashboard.service"
    unlink "$HOME/states/epaper-dashboard.service.active"
    unlink "$HOME/states/epaper-dashboard.service.enabled"
    touch "$HOME/missing"
    bash "$script" >stages
    grep -q 'install .* python3-lgpio$' "$HOME/apt.log"
    grep -q 'ExecStart=.*/paperboard/venv/bin/python paperboard.py' "$HOME/units/epaper-dashboard.service"
    bash "$script" --rollback >stages
    [[ ! -e $HOME/units/epaper-dashboard.service && ! -e $link ]]
    echo "Fresh install, upgrade, failed startup and both rollback paths passed."
)

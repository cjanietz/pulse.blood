# Source from the checkout root before entering the disposable client workspace.
case "${PULSE_BROWSER:-chromium}" in
    chromium) PULSE_PY="$PWD/.tools/browser/bin/python" ;;
    firefox) PULSE_PY="$PWD/.tools/firefox/bin/python" ;;
    *) echo 'PULSE_BROWSER must be chromium or firefox' >&2; exit 2 ;;
esac

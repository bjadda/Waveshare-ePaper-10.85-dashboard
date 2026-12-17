"""Best-effort HAT power cut outside the display process, including on SIGKILL."""
import os
from pathlib import Path
import sys
import time


def off():
    # lgpio opens its notification pipe relative to the working directory.
    # Use the writable release directory even when invoked from elsewhere.
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    import lgpio

    chip = lgpio.gpiochip_open(0)
    try:
        # Cut power first, independently of the optional select recovery.
        lgpio.gpio_claim_output(chip, 18, 0)
        time.sleep(0.3)
        sys.path.insert(0, str(root / 'lib'))
        from waveshare_epd.zero_sync import recover_selects
        recover_selects()
    finally:
        lgpio.gpiochip_close(chip)


if __name__ == '__main__':
    off()

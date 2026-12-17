"""Best-effort HAT power cut outside the display process, including on SIGKILL."""
import time
import lgpio


def off():
    chip = lgpio.gpiochip_open(0)
    try:
        # BCM18 is Waveshare PWR on the Zero W and Zero 2 W. Never touch SPI.
        lgpio.gpio_claim_output(chip, 18, 0)
        time.sleep(0.3)
    finally:
        lgpio.gpiochip_close(chip)


if __name__ == '__main__':
    off()

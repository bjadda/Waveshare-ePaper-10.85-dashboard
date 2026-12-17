"""One short panel test, independent of the integration polling clocks."""
import time
from dashboard import panel_guard, panel_sleep

STEP = 10
LENGTH = 120


def schedule(doc, requested, now):
    """Only the server can choose the start, speed and time limit."""
    previous = doc.pop('trialAt', 0)
    if requested:
        if len(doc['project']['order']) < 2:
            raise ValueError('Choose two or more dashboards for a rotation test.')
        if previous and now < previous + LENGTH:
            raise ValueError('A test is already running. Apply normally to stop it.')
        doc['trialAt'] = int(now) + 5
        doc['started'] = doc['trialAt'] + LENGTH
    elif previous and now < previous + LENGTH:
        doc['started'] = int(now)


def slot(doc, now):
    start = doc.get('trialAt', 0)
    if doc.get('enabled') and start and 0 <= now - start < LENGTH:
        return int((now - start) // STEP)
    return None


class PanelClock:
    """Observe atomic project replacements while the hardware loop sleeps."""
    def __init__(self, path, read):
        self.path = path
        self.read = read
        self.step = self.started = None
        self.full = False
        self.render_started = None
        self.sleep_window = None
        self.asleep_since = None
        self.failures = 0

    def begin(self, doc, now):
        self.render_started = time.monotonic()
        previous = self.step
        self.step = slot(doc, now)
        self.started = doc.get('trialAt') if self.step is not None else None
        # Each block starts with a full waveform followed by up to five partials.
        self.full = ((previous is None and self.step is not None) or
                     (previous is not None and
                      (self.step is None or previous < 6 <= self.step)))
        if self.step is not None:
            order = doc['project']['order']
            return order[self.step % len(order)]
        return None

    def needs_full(self, last, current):
        # The normal rotation clears on changes. During a trial the bounded
        # two-block plan above takes precedence over dashboard changes.
        return self.full or (self.step is None and last is not None and last != current)

    def wait(self, frame_start):
        # Include any first-boot wait for the minute boundary before timing
        # this frame. Avoid redrawing the same minute immediately after boot.
        deadline = max(max(frame_start, self.render_started or 0) + 60, time.monotonic() + 5)
        if self.failures:
            # Never hammer a stuck panel, even during a ten-second test.
            deadline = time.monotonic() + (60 if self.failures == 1 else 180 if self.failures == 2 else 900)
            while time.monotonic() < deadline:
                panel_guard.notify()
                time.sleep(min(1, max(0, deadline - time.monotonic())))
            return
        stamp = None
        while True:
            panel_guard.notify()
            delay = deadline - time.monotonic()
            try:
                mtime = self.path.stat().st_mtime_ns
                if stamp != mtime:
                    doc = self.read()
                    stamp = mtime
                now = time.time()
                if panel_sleep.window(doc, now) != self.sleep_window:
                    return
                if self.sleep_window:
                    # Keep GPIO power low. A clock correction, edit or missed
                    # event is recognized without drawing another white frame.
                    time.sleep(1)
                    continue
                start = doc.get('trialAt', 0) if doc.get('enabled') else 0
                if start and 0 < start - now <= 5:
                    delay = start - now
                elif self.step is not None:
                    if start != self.started or slot(doc, now) != self.step:
                        return
                    delay = start + (self.step + 1) * STEP - now
                elif slot(doc, now) is not None:
                    return
            except (OSError, ValueError):
                # A missing document is normal on a classic installation.
                if self.step is not None or self.sleep_window:
                    return
            if delay <= 0:
                return
            time.sleep(min(1, delay))

"""One short panel test, independent of the integration polling clocks."""
import time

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

    def begin(self, doc, now):
        previous = self.step
        self.step = slot(doc, now)
        self.started = doc.get('trialAt') if self.step is not None else None
        # Clear residual ink halfway through the test and when returning to normal.
        self.full = (previous is not None and
                     (self.step is None or previous < 6 <= self.step))
        if self.step is not None:
            order = doc['project']['order']
            return order[self.step % len(order)]
        return None

    def wait(self, frame_start):
        deadline = max(frame_start + 60, time.monotonic() + 5)
        stamp = None
        while True:
            delay = deadline - time.monotonic()
            try:
                mtime = self.path.stat().st_mtime_ns
                if stamp != mtime:
                    doc = self.read()
                    stamp = mtime
                now = time.time()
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
                if self.step is not None:
                    return
            if delay <= 0:
                return
            time.sleep(min(1, delay))

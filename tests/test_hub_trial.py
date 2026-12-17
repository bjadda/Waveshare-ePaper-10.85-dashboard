import time
import unittest
from unittest.mock import Mock, patch

from dashboard import hub_trial, ink_render


class Trial(unittest.TestCase):
    def setUp(self):
        order = ['one','two','three','four','five','six']
        self.doc = dict(enabled=True, project=dict(order=order, activeSet='home',
                        sets=[dict(order=order, id='home', minutes=5, durations={})]))
        self.clock = hub_trial.PanelClock(Mock(), lambda: self.doc)

    def test_12_steps_and_normal_cadence_even_after_reboot(self):
        doc, clock = self.doc, self.clock
        hub_trial.schedule(doc, True, 995)
        self.assertIsNone(clock.begin(doc, 999))
        for i in range(12):
            key = clock.begin(doc, 1000 + i*10)
            self.assertEqual(clock.full, i in (0, 6))
            self.assertEqual(clock.needs_full('different', key), i in (0, 6))
            self.assertEqual(key, doc['project']['order'][i % 6])
        self.assertIsNone(clock.begin(doc, 1120))
        self.assertTrue(clock.full)
        for when, board in [(1120, 'one'), (1419, 'one'), (1420, 'two')]:
            self.assertIsNone(hub_trial.slot(doc, when))
            self.assertEqual(ink_render.select_board(doc['project'], when, doc['started']), board)
        hub_trial.schedule(doc, False, 1430)
        self.assertEqual(doc['started'], 1120)

    def test_normal_full_refresh_on_each_five_minute_change(self):
        previous = None
        for minute in range(13):
            now = 1000 + minute * 60
            self.clock.begin(self.doc, now)
            board = ink_render.select_board(self.doc['project'], now, 1000)
            self.assertEqual(self.clock.needs_full(previous, board), minute in (5, 10))
            previous = board

    def test_clock_wakes_for_test_then_absorbs_transfer_time(self):
        tick = [992.25]
        doc, clock = self.doc, self.clock
        clock.path.stat.return_value.st_mtime_ns = 1
        def advance(seconds):
            tick[0] += seconds
            if tick[0] >= 995 and 'trialAt' not in doc:
                hub_trial.schedule(doc, True, 995)
                clock.path.stat.return_value.st_mtime_ns = 2
        with patch.object(time, 'time', lambda: tick[0]), patch.object(time, 'monotonic', lambda: tick[0]), \
                patch.object(time, 'sleep', advance):
            clock.wait(tick[0])
            for i in range(12):
                frame = tick[0]
                self.assertEqual(frame, 1000 + i*10)
                clock.begin(doc, frame)
                advance(7.3 if clock.full else 2.65)
                clock.wait(frame)
            self.assertEqual(tick[0], 1120)
            clock.begin(doc, tick[0])
            clock.wait(tick[0])
            self.assertEqual(tick[0], 1180)

    def test_slow_transfer_skips_missed_steps_and_cancellation_clears(self):
        hub_trial.schedule(self.doc, True, 995)
        self.clock.begin(self.doc, 1059)
        self.assertEqual(self.clock.begin(self.doc, 1071), 'two')
        self.assertTrue(self.clock.full)
        hub_trial.schedule(self.doc, False, 1075)
        self.assertEqual(self.doc['started'], 1075)
        self.assertIsNone(self.clock.begin(self.doc, 1076))
        self.assertTrue(self.clock.full)

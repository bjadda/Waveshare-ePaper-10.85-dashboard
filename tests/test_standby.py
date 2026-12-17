import unittest
from unittest.mock import Mock, patch, call
import main as app


class StandbyTests(unittest.TestCase):
    def setUp(self):
        self.panel = Mock(width=1360, height=480, last_frame=None, last_full_at=app.time.monotonic())
        self.black = bytes(170*480)
        alarm = patch.object(app, 'signal')
        alarm.start()
        self.addCleanup(alarm.stop)

    def test_zero_partial_and_recovery_full(self):
        p = self.panel
        with patch.object(app, 'PANEL_REINIT_EACH_FRAME', True):
            count = 0
            p.last_frame = self.black
            for i in range(5):
                old = p.last_frame
                frame = bytes([i+1]) + self.black[1:]
                count = app.refresh_display(p, frame, count)
                self.assertEqual(count,i+1)
                self.assertEqual(p.mock_calls, [
                    call.init_Part(),call.display_regions(old,frame,((0,0,8,1),(680,0,688,1))),
                    call.power_off()])
                self.assertEqual(p.refresh_pixels,16)
                p.reset_mock()
            self.assertEqual(app.refresh_display(p,self.black,count),0)
            self.assertEqual(p.mock_calls,[call.init(),call.display(self.black),call.power_off()])

    def test_multicore_reenters_partial_mode_after_full(self):
        p = self.panel
        other = self.black[:-1]+b'a'
        boxes = ((0,479,8,480),(1352,479,1360,480))
        with patch.object(app, 'PANEL_REINIT_EACH_FRAME', False):
            for count, frame in ((5,self.black),(0,other),(1,self.black)):
                app.refresh_display(p,frame,count)
        self.assertEqual(p.mock_calls, [
            call.init(),call.display(self.black),call.power_off(),
            call.init_Part(),call.display_regions(self.black,other,boxes),call.power_off(),
            call.power_on(),call.display_regions(other,self.black,boxes),call.power_off()])

    def test_unchanged_buffer_never_energizes_panel_or_counts_as_partial(self):
        p = self.panel
        frame = bytearray(self.black)
        self.assertEqual(app.refresh_display(p,frame,0),0)  # unknown baseline
        p.display.assert_called_once()
        frame[-1]=1
        self.assertEqual(p.last_frame,self.black)
        p.reset_mock()
        self.assertEqual(app.refresh_display(p,self.black,2),2)
        self.assertEqual(p.refresh_pixels,0)
        self.assertEqual(p.mock_calls,[])
        self.assertEqual(app.refresh_display(p,self.black,app.MAX_PARTIALS),0)
        p.display.assert_called_once()

    def test_partial_or_standby_failure_invalidates_baseline(self):
        for failure in ('display_regions','power_off'):
            p = self.panel
            p.last_frame = self.black
            getattr(p,failure).side_effect = TimeoutError()
            with self.assertRaises(TimeoutError):
                app.refresh_display(p,self.black[:-1]+b'1',0)
            self.assertIsNone(p.last_frame)
            p.abort_transfer.assert_called_once()
            p.reset_mock(side_effect=True)
            self.assertEqual(app.refresh_display(p,self.black,0),0)
            p.display.assert_called_once()
            p.reset_mock()

    def test_static_frame_gets_daily_full_even_when_skipping_duplicates(self):
        p = self.panel
        p.last_frame = self.black
        p.last_full_at -= 86400
        self.assertEqual(app.refresh_display(p, self.black, 0), 0)
        p.display.assert_called_once()
        self.assertGreater(p.last_full_at, app.time.monotonic()-2)

    def test_timeout_does_not_report_standby_and_releases_hat_power(self):
        p = self.panel
        for operation in ('display','power_off'):
            p.reset_mock(side_effect=True)
            getattr(p,operation).side_effect = TimeoutError()
            with self.assertRaises(TimeoutError):
                app.refresh_display(p,b'x',5)
            self.assertEqual(p.mock_calls[-1],call.abort_transfer())

    def test_failed_init_cannot_transfer(self):
        p = self.panel
        p.init.return_value = -1
        with self.assertRaises(OSError):
            app.refresh_display(p,b'x',5)
        p.display.assert_not_called()
        p.abort_transfer.assert_called_once()

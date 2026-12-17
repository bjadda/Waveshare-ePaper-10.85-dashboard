import unittest
from unittest.mock import Mock, patch, call
import main as app


class StandbyTests(unittest.TestCase):
    def setUp(self):
        self.panel = Mock(width=1360, height=480)
        alarm = patch.object(app, 'signal')
        alarm.start()
        self.addCleanup(alarm.stop)

    def test_zero_partial_and_recovery_full(self):
        p = self.panel
        with patch.object(app, 'PANEL_REINIT_EACH_FRAME', True):
            count = 0
            for i in range(5):
                count = app.refresh_display(p, b'frame', count)
                self.assertEqual(count,i+1)
                self.assertEqual(p.mock_calls, [
                    call.init_Part(), call.display_Partial(b'frame',0,0,1360,480),call.power_off()])
                p.reset_mock()
            self.assertEqual(app.refresh_display(p,b'next',count),0)
            self.assertEqual(p.mock_calls,[call.init(),call.display(b'next'),call.power_off()])

    def test_multicore_reenters_partial_mode_after_full(self):
        p = self.panel
        with patch.object(app, 'PANEL_REINIT_EACH_FRAME', False):
            for count in (5,0,1):
                app.refresh_display(p,b'x',count)
        self.assertEqual(p.mock_calls, [
            call.init(),call.display(b'x'),call.power_off(),
            call.init_Part(),call.display_Partial(b'x',0,0,1360,480),call.power_off(),
            call.power_on(),call.display_Partial(b'x',0,0,1360,480),call.power_off()])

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

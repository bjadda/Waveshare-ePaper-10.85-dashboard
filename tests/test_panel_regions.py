"""Check the packed 1360 × 480 frame planner without touching GPIO."""

import random
import unittest

from dashboard.panel_regions import windows


STRIDE = 1360 // 8
SIZE = STRIDE * 480


def flip(frame, x, y):
    frame[y * STRIDE + x // 8] ^= 0x80 >> (x % 8)


class PanelRegionTests(unittest.TestCase):
    def test_unchanged_frame_needs_no_windows(self):
        frame = b'\xaa\x55' * (SIZE // 2)
        self.assertEqual(windows(frame, bytearray(frame)), ())

    def test_both_frames_must_have_the_native_size_even_when_equal(self):
        for length in (0, SIZE - 1, SIZE + 1):
            for a, b in ((length, SIZE), (SIZE, length), (length, length)):
                with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                    windows(bytes(a), bytes(b))

    def test_seam_pixels_share_rows_but_have_separate_byte_bounds(self):
        old = b'\xff' * SIZE
        new = bytearray(old)
        flip(new, 679, 31)
        flip(new, 680, 34)
        expected = ((672, 31, 680, 35), (680, 31, 688, 35))
        self.assertEqual(windows(old, new), expected)
        self.assertEqual(windows(new, old), expected)

    def test_separated_edits_do_not_force_a_window_across_the_middle(self):
        old = bytes(SIZE)
        new = bytearray(old)
        for x, y in ((17, 9), (54, 17), (931, 6), (992, 12)):
            flip(new, x, y)
        self.assertEqual(windows(old, new), ((16, 6, 56, 18), (928, 6, 1000, 18)))

    def test_corner_change_leaves_only_one_guard_byte_on_other_half(self):
        for x, y in ((0, 0), (1359, 479)):
            with self.subTest(x=x, y=y):
                old = bytes(SIZE)
                new = bytearray(old)
                flip(new, x, y)
                active = x // 680
                boxes = windows(old, new)
                self.assertEqual(boxes[active], (x & ~7, y, (x & ~7) + 8, y + 1))
                x0, y0, x1, y1 = boxes[1 - active]
                self.assertEqual((x1 - x0, x0 % 8, y0, y1), (8, 0, y, y + 1))
                self.assertEqual(x0 // 680, 1 - active)

    def test_full_inversion_covers_both_halves(self):
        self.assertEqual(windows(bytes(SIZE), b'\xff' * SIZE),
                         ((0, 0, 680, 480), (680, 0, 1360, 480)))

    def test_sparse_edits_reconstruct_the_new_packed_frame(self):
        rng = random.Random(1085)
        old = rng.randbytes(SIZE)
        for i in range(12):
            with self.subTest(step=i):
                new = bytearray(old)
                for half in (0, 1):
                    for x in rng.sample(range(680), rng.randint(1, 6)):
                        flip(new, 680 * half + x, rng.randrange(480))
                left, right = windows(old, new)
                self.assertEqual(left[1::2], right[1::2])
                rebuilt = bytearray(old)
                for half, (x0, y0, x1, y1) in enumerate((left, right)):
                    self.assertTrue(680 * half <= x0 < x1 <= 680 * (half + 1))
                    self.assertTrue(0 <= y0 < y1 <= 480)
                    self.assertEqual((x0 % 8, x1 % 8), (0, 0))
                    for y in range(y0, y1):
                        span = slice(y * STRIDE + x0 // 8, y * STRIDE + x1 // 8)
                        rebuilt[span] = new[span]
                self.assertEqual(rebuilt, new)
                old = bytes(new)

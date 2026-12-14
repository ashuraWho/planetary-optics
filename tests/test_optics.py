import unittest
import numpy as np
from optics import Relay, select_peak
from positioning import Arm
from reproduce import simulation


class Geometry(unittest.TestCase):
    def test_relay(self):
        r = Relay()
        np.testing.assert_allclose(r.matrix(), np.diag([-0.5, -2]), atol=1.0e-13)
        self.assertAlmostEqual(r.width(), 0.09)
        self.assertAlmostEqual(r.width(-1), 0.14)
        self.assertAlmostEqual(r.width(1), 0.14)

    def test_free_gap(self):
        r = Relay()
        for d in (0, 15, 37, 65):
            self.assertAlmostEqual(np.linalg.det(r.matrix(0.7, gap=d)), 1)
            self.assertAlmostEqual(r.matrix(gap=d)[0, 1], 0)

    def test_corner_rays(self):
        for offset in (-1.5, -0.1, 0, 0.4, 1.6):
            _, heights = Relay().corner_rays(offset)
            self.assertAlmostEqual(np.ptp(heights[-1]), Relay().width(offset))

    def test_contrast(self):
        r = Relay()
        self.assertGreater(r.contrast(0, 0.13), r.contrast(0.9, 0.13))
        self.assertAlmostEqual(r.contrast(0, 0.09), 0)

    def test_peak(self):
        x = [0, 1, 2]
        self.assertIsNone(select_peak(x, [0, 0, 0], min_span=0.01))
        self.assertIsNone(select_peak(x, [1, 2, 3], min_span=0.01))
        self.assertEqual(select_peak(x, [0, 2, 0], min_span=0.01), 1)

    def test_kinematics(self):
        a = Arm()
        for p in ((110, 90), (80, 107), (180, 105)):
            np.testing.assert_allclose(a.forward(*a.inverse(*p)), p, atol=1e-10)
        for x in (0, 20, 220, 221):
            with self.assertRaises(ValueError):
                a.inverse(x, 0)

    def test_scan(self):
        rows = simulation()
        self.assertEqual(len(rows), 51)
        self.assertLess(np.max(np.abs(rows[:, 3])), 0.25)
        self.assertTrue(np.all(rows[:, 4] >= 90 - 1e-8))

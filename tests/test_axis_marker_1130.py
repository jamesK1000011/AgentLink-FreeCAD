# SPDX-License-Identifier: LGPL-2.1-or-later
"""The world axis marker in view_render (ranking item 43, owner 30 Nov)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402

from agentlink import render  # noqa: E402


class Marker(unittest.TestCase):
    def test_front_view(self):
        img = np.zeros((120, 120, 3))
        seen = render.axis_marker(img, "front", 40, 80)
        # front looks from -Y toward +Y with Z up: X right, Z up, Y away from the viewer
        self.assertEqual(seen, {"X": "right", "Y": "away from the viewer", "Z": "up"})
        self.assertTrue(np.allclose(img[80, 50], render.AXIS_COLOURS["X"]))

    def test_top_view(self):
        seen = render.axis_marker(np.zeros((120, 120, 3)), "top", 40, 80)
        self.assertEqual(seen, {"X": "right", "Y": "up", "Z": "toward the viewer"})

    def test_compose_reports_each_view(self):
        axes = {}
        render.compose([], ["front", "top"], 300, 200, axes=axes)
        self.assertEqual(sorted(axes), ["front", "top"])


if __name__ == "__main__":
    unittest.main()

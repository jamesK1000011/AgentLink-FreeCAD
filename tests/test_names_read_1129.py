# SPDX-License-Identifier: LGPL-2.1-or-later
"""namesRead (owner, 29 Nov): a typed name read as an object by its Label is said."""
import unittest

from agentlink import namesread


class O:
    def __init__(self, name, label):
        self.Name, self.Label = name, label


class NamesRead(unittest.TestCase):
    def test_a_name_is_not_said_a_label_is(self):
        namesread.start()
        namesread.note("Body", O("Body", "Plate"))
        namesread.note("Plate", O("Body", "Plate"))
        namesread.note("plate", O("Body", "Plate"))
        self.assertEqual(namesread.taken(), [{"given": "Plate", "object": "Body", "label": "Plate", "by": "label"},
                                             {"given": "plate", "object": "Body", "label": "Plate", "by": "label, other case"}])
        self.assertEqual(namesread.taken(), [])

    def test_off_outside_a_call(self):
        namesread.note("Plate", O("Body", "Plate"))
        self.assertEqual(namesread.taken(), [])

    def test_once_a_session(self):
        namesread.start("s1")
        namesread.note("Plate", O("Body", "Plate"))
        self.assertEqual(len(namesread.taken()), 1)
        namesread.start("s1")
        namesread.note("Plate", O("Body", "Plate"))
        namesread.note("Plate", O("Body001", "Plate"))  # another object now has that label: said again
        self.assertEqual(namesread.taken(), [{"given": "Plate", "object": "Body001", "label": "Plate", "by": "label"}])
        namesread.start("s2")
        namesread.note("Plate", O("Body", "Plate"))
        self.assertEqual(len(namesread.taken()), 1)

    def test_former_label(self):
        namesread.start()
        namesread.note("FrameW", O("Body", "Frame"), "label before a rename")
        self.assertEqual(namesread.taken()[0]["by"], "label before a rename")


if __name__ == "__main__":
    unittest.main()

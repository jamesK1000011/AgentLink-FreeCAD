# SPDX-License-Identifier: LGPL-2.1-or-later
"""Test-wide settings. Delta and lazy answers (agentlink/answershape.py, on by
default in the hub) are off here, so the older tests read whole answers;
tests/test_answershape_1130.py turns them on for its own cases."""
import os

os.environ.setdefault("AGENTLINK_DELTA", "0")
os.environ.setdefault("AGENTLINK_LAZY", "0")

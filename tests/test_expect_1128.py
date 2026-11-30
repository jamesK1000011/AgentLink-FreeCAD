# SPDX-License-Identifier: LGPL-2.1-or-later
"""28 Nov ranking item 8: expect, a hub-level key on any call. The hub reads
each check's path in the call's answer and says what it measured; in a
batch a check that does not hold stops the batch there. The server runs on
stand-ins in a child process (the "expect" case of test_fastpath.py)."""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from agentlink import expectkey  # noqa: E402
from agentlink.protocol import ToolError  # noqa: E402

_got = []


def got():
    if not _got:
        r = subprocess.run([sys.executable, os.path.join(HERE, "test_fastpath.py"), "child", "expect"], capture_output=True, text=True,
                           timeout=180, cwd=ROOT)
        if r.returncode != 0:
            raise AssertionError("child expect failed:\n" + r.stderr[-4000:])
        _got.append(json.loads(r.stdout.strip().splitlines()[-1]))
    return _got[0]


class Form(unittest.TestCase):
    def test_a_check_or_a_list(self):
        self.assertEqual(expectkey.form({"path": "n", "equals": 1}), [{"path": "n", "equals": 1}])
        for bad in ("n", [], [{"path": "n"}], [{"path": "n", "equals": 1, "atMost": 2}], [{"path": "n", "equals": 1, "op": "<"}],
                    [{"path": "n", "exists": True}] * 11):
            with self.assertRaises(ToolError):
                expectkey.form(bad)

    def test_check_reads_the_path_and_keeps_got_short(self):
        body = {"result": {"material": "removed", "volumeChange": -120.5}, "faces": list(range(200))}
        recs = expectkey.check(body, [{"path": "result.material", "equals": "removed"}, {"path": "result.volumeChange", "atMost": -1},
                                      {"path": "faces", "exists": True}, {"path": "nothere", "equals": 1}])
        self.assertEqual([r["holds"] for r in recs], [True, True, True, False])
        self.assertEqual(recs[2]["got"], {"list": 200})
        self.assertEqual(recs[3]["got"], "(missing)")
        self.assertFalse(expectkey.put(body, recs).get("expectHeld", True))


class Calls(unittest.TestCase):
    def test_a_direct_call_says_each_check_and_keeps_its_change(self):
        g = got()
        self.assertEqual(g["holds"]["body"]["expected"], [{"path": "n", "holds": True, "wanted": {"equals": 5}, "got": 5}])
        self.assertNotIn("expectHeld", g["holds"]["body"])
        m = g["misses"]["body"]
        self.assertFalse(m["expectHeld"])
        self.assertEqual([r["holds"] for r in m["expected"]], [False, True])
        self.assertIn("P6", g["labelsDirect"])

    def test_a_bad_form_is_refused_before_the_call(self):
        g = got()
        self.assertTrue(g["badForm"]["isError"])
        self.assertNotIn("P7", g["labelsDirect"])

    def test_run_carries_it(self):
        self.assertTrue(got()["run"]["body"]["expected"][0]["holds"])

    def test_a_batch_stops_at_a_check_that_does_not_hold(self):
        b = got()["batch"]["body"]
        self.assertEqual(b["done"], [0, 1])
        self.assertEqual(b["notRun"], [2])
        self.assertEqual(b["refused"]["code"], "expectNotHeld")
        self.assertEqual(b["refused"]["status"], "done")
        self.assertNotIn("P13", got()["labelsBatch"])

    def test_rollback_undoes_the_batch(self):
        r = got()["rolled"]["body"]
        self.assertEqual(r["result"], "rolled_back")
        self.assertEqual(r["refused"]["status"], "rolled_back")
        self.assertNotIn("P21", got()["labelsRolled"])
        self.assertNotIn("P22", got()["labelsRolled"])

    def test_a_fast_block_stops_at_a_check_that_does_not_hold(self):
        f = got()["fast"]
        self.assertTrue(f["isError"])
        self.assertIn("expect did not hold: n wanted", f["body"]["error"]["message"])
        self.assertIn("P42", got()["labelsFast"])
        self.assertNotIn("P43", got()["labelsFast"])

    def test_preview_runs_and_takes_all_of_it_back(self):
        b = got()["preview"]["body"]
        self.assertTrue(b["preview"])
        self.assertEqual(b["result"], "rolled_back")
        self.assertEqual(b["results"][0]["result"]["n"], 51)
        self.assertEqual(b["takenBack"], [0, 1])
        self.assertNotIn("P51", got()["labelsPreview"])

    def test_a_bad_form_in_a_batch_refuses_that_call(self):
        b = got()["batchBad"]["body"]
        self.assertEqual(b["refused"]["call"], 0)
        self.assertIn("The call was not run.", b["refused"]["error"])




class OneIndexRule(unittest.TestCase):
    """29 Nov (owner): a list place is [1], counting from 1, in an expect path too."""

    def test_places_from_1(self):
        body = {"made": {"faces": ["Face3", "Face4"]}, "steps": [{"ok": True}, {"ok": True}]}
        got = expectkey.check(body, expectkey.form([{"path": "made.faces[2]", "equals": "Face4"}, {"path": "steps[*].ok", "equals": True}]))
        self.assertTrue(all(r["holds"] for r in got), got)
        self.assertEqual(got[0]["path"], "made.faces[2]")
        for old in ("made.faces.0", "made.faces[0]", "made.faces.-1"):
            with self.assertRaises(ToolError) as e:
                expectkey.form({"path": old, "exists": True})
            self.assertIn("a list place is [1], counting from 1", e.exception.message)


class WhereAndExact(unittest.TestCase):
    """s1129b QA fix 9: a missing path says where the key is; equals says it is exact."""

    def test_found_at_and_note(self):
        body = {"a": {"volume": 10000}, "made": [{"face": "F1"}]}
        got = expectkey.check(body, expectkey.form([{"path": "volume", "equals": 10000}, {"path": "a.volume", "equals": 10000.5}]))
        self.assertEqual(got[0]["foundAt"], {"a.volume": 10000})
        self.assertEqual(got[1]["note"], "equals is exact; atLeast and atMost give a range")
        self.assertNotIn("note", expectkey.check(body, expectkey.form({"path": "a.volume", "equals": 10000}))[0])
        # s1129c QA fix 8: more places in equals than in the answer are said.
        g = expectkey.check({"volume": 14137.17}, expectkey.form({"path": "volume", "equals": 14137.166941829}))[0]
        self.assertEqual(g["note"], "equals is exact; atLeast and atMost give a range; got has 2 decimal places, equals has 9")


class Flat(unittest.TestCase):
    """Owner, 30 Nov: expectPath, expectOp, expectValue beside the inputs."""

    def test_fold(self):
        class T:
            schema = {"properties": {"length": {}}}

        args = {"length": 5, "expectPath": "volume", "expectOp": "atLeast", "expectValue": 1}
        self.assertEqual(expectkey.take(T(), args), [{"path": "volume", "atLeast": 1}])
        self.assertEqual(args, {"length": 5})
        args = {"expectPath": "made", "expectOp": "exists"}
        self.assertEqual(expectkey.take(T(), args), [{"path": "made", "exists": True}])
        for bad, words in (({"expectPath": "v", "expectOp": "bigger", "expectValue": 1}, "not one of"),
                           ({"expectPath": "v", "expectOp": "equals"}, "expectValue: missing"),
                           ({"expectOp": "equals", "expectValue": 1}, "expectPath: missing"),
                           ({"expect": {"path": "v", "equals": 1}, "expectPath": "v", "expectOp": "equals", "expectValue": 1}, "not both")):
            with self.assertRaises(ToolError) as e:
                expectkey.take(T(), dict(bad))
            self.assertIn(words, e.exception.message)


class BuiltIn(unittest.TestCase):
    """Owner, 30 Nov 1a: built-in checks on by default; the model may add, not remove."""

    class Pad:
        name = "pd_pad"
        schema = {"properties": {"length": {}}}

    def test_pad_checks_and_put(self):
        args = {"length": 4}
        checks = expectkey.take(self.Pad(), args)
        self.assertEqual([c["path"] for c in checks], ["volumeChange", "stored.Length"])
        ok = expectkey.check({"volumeChange": 2400.0, "stored": {"Length": 4.0}}, checks)
        self.assertTrue(expectkey.held(ok))
        self.assertNotIn("expected", expectkey.put({"volumeChange": 2400.0}, ok))  # held built-ins are not listed
        bad = expectkey.check({"volumeChange": 0.0, "stored": {"Length": 4.0}}, checks)
        out = expectkey.put({"volumeChange": 0.0}, bad)
        self.assertIs(out["expectHeld"], False)
        self.assertEqual(out["expected"][0]["builtIn"], "PartDesign Pad adds material")

    def test_missing_path_is_not_run_and_the_model_adds(self):
        args = {"extent": "upToFace", "expect": {"path": "volumeChange", "atLeast": 100}}
        checks = expectkey.take(self.Pad(), args)
        self.assertEqual(len(checks), 2)  # the model's and the built-in volume check; no length echo off length
        self.assertEqual(expectkey.check({"faces": 6}, checks)[0]["got"], "(missing)")
        self.assertEqual(len(expectkey.check({"faces": 6}, checks)), 1)

    def test_setting_off(self):
        import os

        os.environ["AGENTLINK_BUILTIN_CHECKS"] = "0"
        try:
            self.assertIsNone(expectkey.take(self.Pad(), {"length": 4}))
        finally:
            del os.environ["AGENTLINK_BUILTIN_CHECKS"]


if __name__ == "__main__":
    unittest.main()

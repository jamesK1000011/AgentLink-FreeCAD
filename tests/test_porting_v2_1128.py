# SPDX-License-Identifier: LGPL-2.1-or-later
"""port_scaffold v2 (28 Nov, ranking item 5): the add-on's declared facts,
read as text with their file and line: each addProperty (type, group,
tooltip), an enumeration's values, a constraint's limits, a constant
default, and the spin boxes and combo boxes of its .ui panels. Nothing of
the add-on runs. Plain Python: no FreeCAD."""
import json
import os
import shutil
import tempfile
import unittest

from agentlink import porting

TRAP = '''
open({!r}, "w").write("ran")
'''

INIT_GUI = '''
import FreeCADGui as Gui
class GearWB(Gui.Workbench):
    MenuText = "Gears"
class CmdGear:
    def GetResources(self):
        return {"MenuText": "Gear", "ToolTip": "Make a gear"}
Gui.addCommand("Gears_Gear", CmdGear())
'''

GEAR_PY = '''
TIP = "The number of teeth"
class Gear:
    def __init__(self, obj):
        obj.addProperty("App::PropertyIntegerConstraint", "Teeth", "Gear", TIP)
        obj.Teeth = (12, 3, 200, 1)
        obj.addProperty("App::PropertyLength", "Module", "Gear", QT_TRANSLATE_NOOP("App::Property", "The gear module"))
        obj.Module = 1.5
        obj.addProperty("App::PropertyEnumeration", "Kind", "Gear", "The tooth form")
        obj.Kind = ["involute", "cycloid"]
        obj.addProperty("App::PropertyAngle", "Pressure", "Gear", doc="The pressure angle")
        obj.Pressure = 20
'''

PANEL_UI = '''<?xml version="1.0" encoding="UTF-8"?>
<ui version="4.0">
 <widget class="QWidget" name="Form">
  <layout class="QVBoxLayout">
   <item>
    <widget class="Gui::QuantitySpinBox" name="module">
     <property name="unit" stdset="0"><string notr="true">mm</string></property>
     <property name="minimum"><double>0.100000000000000</double></property>
     <property name="maximum"><double>50.000000000000000</double></property>
     <property name="value"><double>1.500000000000000</double></property>
    </widget>
   </item>
   <item>
    <widget class="QComboBox" name="kind">
     <item><property name="text"><string>involute</string></property></item>
     <item><property name="text"><string>cycloid</string></property></item>
    </widget>
   </item>
  </layout>
 </widget>
</ui>
'''

BOMB_UI = '''<?xml version="1.0"?>
<!DOCTYPE ui [<!ENTITY a "aaaaaaaaaa"><!ENTITY b "&a;&a;&a;&a;&a;">]>
<ui><widget class="QSpinBox" name="s"><property name="maximum"><number>&b;</number></property></widget></ui>
'''


class Declared(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.trap = os.path.join(self.tmp, "trap.txt")
        root = self.root = os.path.join(self.tmp, "Gears")
        os.makedirs(os.path.join(root, "gears"))
        files = {"InitGui.py": INIT_GUI + TRAP.format(self.trap), "gears/__init__.py": TRAP.format(self.trap),
                 "gears/gear.py": GEAR_PY + TRAP.format(self.trap), "gears/panel.ui": PANEL_UI, "gears/bomb.ui": BOMB_UI}
        for rel, text in files.items():
            with open(os.path.join(root, rel), "w", encoding="utf-8") as f:
                f.write(text)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_properties_with_their_facts_and_lines(self):
        d = porting.read_declared(self.root)
        self.assertFalse(os.path.exists(self.trap), "the add-on's code ran")
        by = {p["name"]: p for p in d["properties"]}
        self.assertEqual(by["Teeth"]["tip"], "The number of teeth")
        self.assertEqual((by["Teeth"]["default"], by["Teeth"]["min"], by["Teeth"]["max"], by["Teeth"]["step"]), (12, 3, 200, 1))
        self.assertEqual((by["Module"]["unit"], by["Module"]["default"], by["Module"]["tip"]), ("mm", 1.5, "The gear module"))
        self.assertEqual(by["Kind"]["values"], ["involute", "cycloid"])
        self.assertEqual((by["Pressure"]["unit"], by["Pressure"]["tip"]), ("deg", "The pressure angle"))
        self.assertEqual((by["Teeth"]["file"], by["Teeth"]["line"]), (os.path.join("gears", "gear.py"), 5))

    def test_cards_are_records(self):
        notes = porting.read_declared(self.root)["cards"]["Gear"]["inputNotes"]
        self.assertEqual(notes["Teeth"], {"means": "The number of teeth", "default": 12, "min": 3, "max": 200,
                                          "type": "App::PropertyIntegerConstraint", "group": "Gear", "source": os.path.join("gears", "gear.py") + ":5"})

    def test_ui_widgets_and_a_file_with_entities_is_not_read(self):
        d = porting.read_declared(self.root)
        w = {x["widget"]: x for p in d["panels"] for x in p["widgets"]}
        self.assertEqual({k: w["module"][k] for k in ("unit", "minimum", "maximum", "value")}, {"unit": "mm", "minimum": 0.1, "maximum": 50.0, "value": 1.5})
        self.assertEqual(w["kind"]["items"], ["involute", "cycloid"])
        self.assertIn({"file": os.path.join("gears", "bomb.ui"), "reason": "uiNotRead", "why": "doctype"}, d["unread"])

    def test_scaffold_writes_declared_json(self):
        out_root = os.path.join(self.tmp, "ports")
        r = porting.scaffold(self.root, out_root=out_root, date="2026-11-28")
        self.assertFalse(os.path.exists(self.trap), "the add-on's code ran")
        self.assertEqual(r["declared"], {"properties": 4, "classes": 1, "panels": 1, "widgets": 2})
        self.assertIn("declared.json", r["files"])
        with open(os.path.join(out_root, r["port"], "declared.json"), encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual(doc["commands"][0]["command"], "Gears_Gear")
        self.assertIsInstance(doc["commands"][0]["line"], int)
        self.assertEqual(sorted(doc["cards"]["Gear"]["inputNotes"]), ["Kind", "Module", "Pressure", "Teeth"])


if __name__ == "__main__":
    unittest.main()

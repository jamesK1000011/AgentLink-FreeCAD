# Start here: Agent Link for FreeCAD
<!-- SPDX-License-Identifier: LGPL-2.1-or-later -->

## The shape of a session
- `session_state` first: what the document holds and the step count.
- Tools come in groups. `tool_groups` lists them and turns them on. `tool_groups { group }` gives one group only, with its tools; `detail: true` gives the full text of each group. Every tool can be called by name whether it is listed or not.
- The way to a tool is find, card, call. `tool_groups { find: "fillet edges" }` searches every tool by what it does — plain words, or FreeCAD's own names for the command or workbench ("PartDesign_Fillet", "techdraw", "drawing dimension") — and answers a few names with a line each. `tool_groups { card: name }` (up to 20 names) gives the description and inputs. Then call the tool by name (or in a `batch`): it runs unlisted.
- `tool_groups { now: true }` (alone, or with `find`) puts first the tools that fit what is in front: the active workbench, a sketch open in edit, the selection, and whether FreeCAD's own command for the tool is active just now. Without a window it goes by the document's objects only.
- `enable: [group]` lists a whole group and loads every description in it.
- Every change is one undo step: `history_undo`, `history_redo` (and checkpoints where an add-on offers them). `history_diff` says what a change did.
- `run { calls: [{ tool, <its inputs> }] }` runs one call and gives its full answer. `batch { calls: [step, step] }` runs many calls, one at a time, in order, with a full answer for each. `fast { calls: [step, step] }` does the same and gives one short answer. A step is flat: `{ tool: "pd_pad", sketch: "Sketch", length: 6 }`. `each: [15, 45]` on a step runs it once for each value (`"$each"` in its inputs; `each: "$0.made.faces"` takes an earlier call's list; `each: "0..90 by 15"` is a range, both ends in). If one is refused, the calls before it stay and the rest do not run: the answer says which (done, refused, notRun).
- A number input in mm or deg also takes text that FreeCAD reads as a quantity: `"0.25 in"`, `"2*15 mm"`. readAs says the value it was read as.
- After each change, the answer gives the part's box, bounds, volume and roundHoles as measured. Compare them with the sizes you were given; where they differ, that step made something else.
- Any call can carry `expect`: `{ path: "result.material", equals: "removed" }` (or `contains`, `atLeast`, `atMost`, `exists`; a list of up to 10). The hub reads the path in the call's answer and adds `expected: [{ path, holds, wanted, got }]`, with `expectHeld: false` when one does not hold. A direct call's change stays either way. In a batch, a call whose expect does not hold stops the batch there, as a refusal does.
- A name like `Pad.Face3` is FreeCAD's index of that face. When a call names one that an earlier answer gave, and that object's shape has changed since, the answer adds `namesChanged: [{ name, givenInCall, shapeThen, shapeNow }]`. The call runs as it is; the hub does not remap the name.
- An object can be named by its Name or its Label. When a call names one by its Label (or by a label it had before object_rename), the answer adds `namesRead: [{ given, object, label, by }]`, once in a session for each name and object.
- Shorter answers. A part that is the same as in the last answer of the same tool, for the same body or document, is left out; `sameAsLast` names it. After an undo or an edit in the window, the whole answer comes back and `full` says why. A part over about 400 tokens is held back: `{ held: "h3", size, kind }`, and `get { what: "held.h3" }` reads it. A part named in `what` is always shown.
- Every PartDesign feature's answer gives `roundHoles`: the round holes in the body now (a full cylinder face with material around it; faces on one axis line with one radius are one hole), and `holeRadii`.
- `what` also takes the named sets `"brief"`, `"geometry"` and `"health"`. `whatDefault: ["brief"]` on any call keeps that `what` for later calls until `whatDefault: []`; each answer it narrows says `whatInForce`.
- A face, edge or vertex name from an earlier answer ("Pad.Face6") follows FreeCAD's element map. When the shape changed and FreeCAD now names that face otherwise, the call uses the new name and the answer adds `renamed: [{ input, now, by }]`. When the map has no face for it, the call is refused: read the faces again.
- A long read (a heavy one, one slow here before, or any read with `background: true`) runs as a job: its answer comes back as usual when it ends within 55 s, else a job id — `job_status { job, wait: 25 }` gives the answer when it is done. A client drops a call after about 80 s. While a job reads the document, changes to it are refused until it ends.
- Answers can stay out of the conversation. In a batch, a call with `writeTo` — `{ tool: "sketch_state", sketch: "Sketch", writeTo: "outline.json" }` — writes its whole answer to that file in the session's folder, and the reply keeps only where it is and its keys. A later call takes what it needs from it: `{ "$file": "outline.json", "$at": "loops[1].points" }` anywhere inside its inputs is replaced by that part of the file (a path of keys and list places; a list place is [1], counting from 1) as the call is about to run. `"$2.bodies[1].name"` does the same from the answer of call 2 of the same batch (a list place is [1], counting from 1). A reference that cannot be followed refuses that call and says what is there.
- `batch { build: "end" }` recomputes once for a run of `sketch_add`, `sketch_constrain`, `sketch_edit`, `sketch_offset` and `object_set` calls instead of after each. Their answers say `build: "held"` and leave out what only the rebuilt shape tells (a sketch's wires, open ends and `wiresMeet`); the batch's `builds` carries the one health reading after the recompute. Any other tool builds first and runs as always.
- A long batch (many points, many calls) can live in a file: write the list of `{ tool, <its inputs> }` to a .json in the session's folder and send `batch { path }`.
- Answers are in millimetres, grams and degrees.
- `result` is the first field of a changing tool's answer: one line of what changed and where.

## What is here, by task
| The person wants | Tools | Guide |
|---|---|---|
| A parametric part they can change later | `pd_body_new`, `sketch_new`, `sketch_add`, `pd_pad` … , `param_set` | `model`, `sketch`, `feature`, `param` |
| A table of values, sizes in variants (S/M/L), a CSV in or out | `sheet_set`, `sheet_read`, `sheet_table`, `sheet_import` | `sheet` |
| Lettering, a logo from SVG/DXF, copies of a part | `draft_text`, `draft_outline`, `draft_array` | `draft` |
| A curved panel, a shape through points, a surface made solid | `surface_loft`, `surface_approx`, `surface_fill`, `surface_thicken` | `draft` |
| Will it break, shake or get too hot | `fea_analysis` … `fea_solve`, `fea_modes`, `fea_heat` | `strength` |
| What it weighs, its centre of mass, the gap between two parts | `measure_mass`, `clearance` | `measure` |
| A TechDraw page built piece by piece: sections, details, tolerances, GD&T, title block | `td_page`, `td_view`, `td_section`, `td_dim`, `td_gdt`, `td_export` | `techdraw` |
| A point cloud: read, cropped, a plane / sphere / cylinder / surface fitted through it | `points_import`, `points_crop`, `points_fit`, `points_export` | `points` |
| How far a made part or a scan is from the design, in tolerance or not | `insp_run`, `insp_read`, `view_render { map: "inspection" }`, `insp_export` | `inspection` |
| OpenSCAD: a .scad or .csg in, code run, CSG out, a hull | `scad_import`, `scad_add_element`, `scad_export`, `scad_op` | `start` |
| A robot arm: reach along a path, KUKA KRL out | `robot_create`, `robot_path`, `robot_trajectory`, `robot_simulate`, `robot_export` | `start` |
| A building: walls, windows, doors, slabs, roof, stairs, rooms, levels, quantities, IFC | `bim_wall`, `bim_opening`, `bim_structure`, `bim_roof`, `bim_level`, `bim_schedule`, `bim_export` | `bim` |
| Parts put together, a lid on its box | `asm_create_assembly`, `asm_joint`, `asm_check` | `assembly` |
| Toolpaths and G-code for a mill | `cam_job`, `cam_op`, `cam_simulator`, `cam_post` | `cam` |

## Add-ons
- Add-ons installed beside Agent Link (printing, scans, drawings, electronics …) bring their own tool groups and guides: `tool_groups` and `guide_read` with no topic list them.

## Refusals
Every refusal is `{ error: { code, kind, message } }`. `kind` is fixable (the message names what to change), retry (the error's words name a busy, locked or timed-out state) or stop. By code:

| Code | Means |
|---|---|
| `invalid_input` | An argument is wrong: a type, a value out of range, an unknown field, a name that is not there |
| `invalid_state` | The call is right but not now: no study set up, a parameter bound |
| `not_found` | No body, feature, face, guide or tool by that name. `session_state`, `object_list`, `feature_list` and `tool_groups` give the names there are |
| `unavailable` | Something this computer lacks: a program, the FreeCAD window, a module. The message names what to install or set |
| `failed` | FreeCAD ran it and reported an error: a boolean, a fillet, a mesh, a solve. Nothing was kept |

- A batch stops at the first refusal; what ran before it stays (`rollback: true` takes it all back). The note lists the refused call and the calls that did not run.
- If FreeCAD itself stops (the answer says it was started again), the document was lost. `doc_open` opens what was saved.

## Keeping answers small
- `view_render` pictures at the default size; `inline: false` writes the file only.
- `object_get` with `filter`.
- `batch` gives one answer for many calls.
- In a batch, `writeTo` on a call and `$file` / `"$2.path"` in a later one pass an answer from call to call without it being sent here and back; `batch { writeTo }` keeps a whole run's answers in a file.
- `guide_read` with no topic gives what each guide and section costs. `section` takes a list, and `topic` a list to read several guides in one call.

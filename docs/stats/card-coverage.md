<!-- SPDX-License-Identifier: LGPL-2.1-or-later -->
# Card coverage

Made by scripts/card_coverage.py from agentlink/data/tools.json and examples.json. A row is here when an input has no inputNotes entry or the card has no returns. Example says whether data/examples.json has a written example (every card also gets plain and ready calls made from its schema).

Tools: 398. With every input noted: 398. With returns: 321. With an example: 13.

| Tool | Group | Inputs with no note | Returns | Effects | Example | Card chars |
|---|---|---|---|---|---|---|
| bim_equipment | bim | — | 0 | 0 | no | 533 |
| bim_glue | bim_gaps | — | 0 | 2 | no | 329 |
| bim_ifc_brep | bim_gaps | — | 0 | 0 | no | 281 |
| bim_image_plane | bim_gaps | — | 0 | 2 | no | 650 |
| bim_level | bim | — | 0 | 3 | no | 556 |
| bim_panel_out | bim_gaps | — | 0 | 4 | no | 823 |
| bim_pipe_connector | bim_gaps | — | 0 | 1 | no | 393 |
| bim_reextrude | bim_gaps | — | 0 | 4 | no | 624 |
| bim_remove_shape | bim_gaps | — | 0 | 3 | no | 444 |
| bim_reorder | bim_gaps | — | 0 | 0 | no | 397 |
| bim_rewire | bim_gaps | — | 0 | 1 | no | 241 |
| bim_section | bim | — | 0 | 2 | no | 688 |
| bim_trash | bim_gaps | — | 0 | 2 | no | 522 |
| bim_views | bim_gaps | — | 0 | 3 | no | 553 |
| cam_library | cam | — | 0 | 3 | no | 699 |
| cam_remove | cam | — | 0 | 1 | no | 298 |
| cam_setup | cam | — | 0 | 3 | no | 743 |
| cam_template_export | cam_more | — | 0 | 5 | no | 696 |
| cam_tool | cam | — | 0 | 1 | no | 667 |
| compound_explode | std_more | — | 0 | 2 | no | 330 |
| cookbook_export | porting | — | 0 | 2 | no | 290 |
| cookbook_import | porting | — | 0 | 4 | no | 585 |
| cookbook_show | porting | — | 0 | 3 | no | 551 |
| cookbook_unapprove | porting | — | 0 | 1 | no | 220 |
| draft_from_sketch | draft | — | 0 | 3 | no | 383 |
| fea_clear | strength | — | 0 | 1 | no | 164 |
| fea_mesh_region | strength | — | 0 | 2 | no | 517 |
| feature_list | feature | — | 0 | 4 | no | 415 |
| feature_suppress | feature | — | 0 | 1 | no | 375 |
| fem_add | fem_more | — | 0 | 1 | no | 2165 |
| fem_mesh | fem_more | — | 0 | 0 | no | 1011 |
| gui_unstick | dev | — | 0 | 4 | no | 571 |
| ifc_remove | bim | — | 0 | 3 | no | 314 |
| ifc_save | bim | — | 0 | 0 | no | 326 |
| insp_update | inspection | — | 0 | 2 | no | 809 |
| link_edit | std_more | — | 0 | 6 | no | 1130 |
| meshobj_edit | mesh | — | 0 | 8 | no | 766 |
| meshobj_transform | mesh | — | 0 | 3 | no | 894 |
| note_answer | notes | — | 0 | 2 | no | 327 |
| note_done | notes | — | 0 | 1 | no | 195 |
| param_remove | param | — | 0 | 0 | no | 216 |
| part_chamfer | model | — | 0 | 1 | no | 763 |
| part_compound | model | — | 0 | 2 | no | 632 |
| part_container | std_more | — | 0 | 2 | no | 628 |
| part_defeaturing | model | — | 0 | 4 | no | 756 |
| part_face | model | — | 0 | 1 | no | 286 |
| part_import_curves | std_more | — | 0 | 1 | no | 277 |
| part_offset2d | model | — | 0 | 1 | no | 736 |
| part_ruled | model | — | 0 | 1 | no | 551 |
| points_structure | std_more | — | 0 | 2 | no | 506 |
| sheet_cells | std_more | — | 0 | 3 | no | 527 |
| sheet_clear | sheet | — | 0 | 0 | no | 361 |
| sheet_export | sheet | — | 0 | 3 | no | 502 |
| sheet_format | sheet | — | 0 | 0 | no | 805 |
| sheet_import | sheet | — | 0 | 2 | no | 621 |
| sheet_list | sheet | — | 0 | 3 | no | 288 |
| sheet_table | sheet | — | 0 | 5 | no | 2176 |
| sketch_extend | sketch | — | 0 | 0 | no | 517 |
| sketch_to_bspline | sketch | — | 0 | 2 | no | 341 |
| steps_list | notes | — | 0 | 4 | no | 429 |
| td_arch_view | techdraw | — | 0 | 2 | no | 814 |
| td_area | techdraw | — | 0 | 1 | no | 579 |
| td_balloon | techdraw | — | 0 | 2 | no | 444 |
| td_circle_center_lines | techdraw | — | 0 | 7 | no | 759 |
| td_cosmetic | techdraw | — | 0 | 6 | no | 2356 |
| td_datum | techdraw | — | 0 | 1 | no | 416 |
| td_dim_align | techdraw | — | 0 | 0 | no | 427 |
| td_dim_format | techdraw | — | 0 | 1 | no | 719 |
| td_dimension_repair | techdraw | — | 0 | 0 | no | 289 |
| td_fill_template_fields | techdraw | — | 0 | 3 | no | 827 |
| td_finish | techdraw | — | 0 | 1 | no | 937 |
| td_leader | techdraw | — | 0 | 0 | no | 460 |
| td_lines | techdraw | — | 0 | 2 | no | 1731 |
| td_note | techdraw | — | 0 | 0 | no | 355 |
| td_section_position | techdraw | — | 0 | 2 | no | 237 |
| td_tolerance | techdraw | — | 0 | 0 | no | 706 |
| view_maps | view | — | 0 | 0 | no | 104 |

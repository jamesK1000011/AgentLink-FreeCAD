<!-- SPDX-License-Identifier: LGPL-2.1-or-later -->
# Card lint

Made by scripts/card_lint.py from agentlink/data/tools.json. It reports only; it never changes a card. The rules are in the script's head.

Cards read: 398. personConfirm: 7. undoStep: 290. writesFile: 8.

## personConfirm

| Tool | Finding |
|---|---|
| cookbook_import | takes the person's word, and the card does not name overwrite: true |
| cookbook_unapprove | needs the person's word, and names no input or approval tool to send it |
| feature_remove | takes the person's word, and the card does not name force: true |
| ifc_save | takes the person's word, and the card does not name overwrite: true |
| port_scaffold | takes the person's word, and the card does not name overwrite: true |
| queue_go | needs the person's word, and names no input or approval tool to send it |
| sheet_clear | takes the person's word, and the card does not name force: true |

## undoStep

| Tool | Finding |
|---|---|
| asm_add | changes the document, and the card does not say it is one undo step |
| asm_bom | changes the document, and the card does not say it is one undo step |
| asm_create_assembly | changes the document, and the card does not say it is one undo step |
| asm_create_simulation | changes the document, and the card does not say it is one undo step |
| asm_create_view | changes the document, and the card does not say it is one undo step |
| asm_insert_link | changes the document, and the card does not say it is one undo step |
| asm_joint | changes the document, and the card does not say it is one undo step |
| asm_joint_remove | changes the document, and the card does not say it is one undo step |
| asm_limits | changes the document, and the card does not say it is one undo step |
| asm_new_part | changes the document, and the card does not say it is one undo step |
| asm_pose | changes the document, and the card does not say it is one undo step |
| asm_rigid_group | changes the document, and the card does not say it is one undo step |
| asm_toggle_grounded | changes the document, and the card does not say it is one undo step |
| bim_building | changes the document, and the card does not say it is one undo step |
| bim_component | changes the document, and the card does not say it is one undo step |
| bim_covering | changes the document, and the card does not say it is one undo step |
| bim_curtain_wall | changes the document, and the card does not say it is one undo step |
| bim_edit | changes the document, and the card does not say it is one undo step |
| bim_equipment | changes the document, and the card does not say it is one undo step |
| bim_fence | changes the document, and the card does not say it is one undo step |
| bim_frame | changes the document, and the card does not say it is one undo step |
| bim_glue | changes the document, and the card does not say it is one undo step |
| bim_grid | changes the document, and the card does not say it is one undo step |
| bim_ifc | changes the document, and the card does not say it is one undo step |
| bim_ifc_brep | changes the document, and the card does not say it is one undo step |
| bim_image_plane | changes the document, and the card does not say it is one undo step |
| bim_import | changes the document, and the card does not say it is one undo step |
| bim_level | changes the document, and the card does not say it is one undo step |
| bim_library | changes the document, and the card does not say it is one undo step |
| bim_material | changes the document, and the card does not say it is one undo step |
| bim_member | changes the document, and the card does not say it is one undo step |
| bim_multi_material | changes the document, and the card does not say it is one undo step |
| bim_nest | changes the document, and the card does not say it is one undo step |
| bim_opening | changes the document, and the card does not say it is one undo step |
| bim_panel | changes the document, and the card does not say it is one undo step |
| bim_panel_out | changes the document, and the card does not say it is one undo step |
| bim_pipe | changes the document, and the card does not say it is one undo step |
| bim_pipe_connector | changes the document, and the card does not say it is one undo step |
| bim_rebar | changes the document, and the card does not say it is one undo step |
| bim_reextrude | changes the document, and the card does not say it is one undo step |
| bim_reference | changes the document, and the card does not say it is one undo step |
| bim_remove_shape | changes the document, and the card does not say it is one undo step |
| bim_reorder | changes the document, and the card does not say it is one undo step |
| bim_rewire | changes the document, and the card does not say it is one undo step |
| bim_roof | changes the document, and the card does not say it is one undo step |
| bim_schedule | changes the document, and the card does not say it is one undo step |
| bim_section | changes the document, and the card does not say it is one undo step |
| bim_space | changes the document, and the card does not say it is one undo step |
| bim_stairs | changes the document, and the card does not say it is one undo step |
| bim_structural_system | changes the document, and the card does not say it is one undo step |
| bim_structure | changes the document, and the card does not say it is one undo step |
| bim_trash | changes the document, and the card does not say it is one undo step |
| bim_truss | changes the document, and the card does not say it is one undo step |
| bim_views | changes the document, and the card does not say it is one undo step |
| bim_wall | changes the document, and the card does not say it is one undo step |
| cam_dressup | changes the document, and the card does not say it is one undo step |
| cam_edit | changes the document, and the card does not say it is one undo step |
| cam_job | changes the document, and the card does not say it is one undo step |
| cam_library | changes the document, and the card does not say it is one undo step |
| cam_op | changes the document, and the card does not say it is one undo step |
| cam_path | changes the document, and the card does not say it is one undo step |
| cam_property_bag | changes the document, and the card does not say it is one undo step |
| cam_remove | changes the document, and the card does not say it is one undo step |
| cam_setup | changes the document, and the card does not say it is one undo step |
| cam_tool | changes the document, and the card does not say it is one undo step |
| cam_tool_add | changes the document, and the card does not say it is one undo step |
| cmd_run | changes the document, and the card does not say it is one undo step |
| compound_explode | changes the document, and the card does not say it is one undo step |
| compound_filter | changes the document, and the card does not say it is one undo step |
| cookbook_run | changes the document, and the card does not say it is one undo step |
| doc_merge | changes the document, and the card does not say it is one undo step |
| draft_array | changes the document, and the card does not say it is one undo step |
| draft_clone | changes the document, and the card does not say it is one undo step |
| draft_dimension | changes the document, and the card does not say it is one undo step |
| draft_facebinder | changes the document, and the card does not say it is one undo step |
| draft_fix | changes the document, and the card does not say it is one undo step |
| draft_from_sketch | changes the document, and the card does not say it is one undo step |
| draft_hatch | changes the document, and the card does not say it is one undo step |
| draft_label | changes the document, and the card does not say it is one undo step |
| draft_layer | changes the document, and the card does not say it is one undo step |
| draft_link_array | changes the document, and the card does not say it is one undo step |
| draft_modify | changes the document, and the card does not say it is one undo step |
| draft_outline | changes the document, and the card does not say it is one undo step |
| draft_plane | changes the document, and the card does not say it is one undo step |
| draft_shape | changes the document, and the card does not say it is one undo step |
| draft_shape_2d_view | changes the document, and the card does not say it is one undo step |
| draft_style | changes the document, and the card does not say it is one undo step |
| draft_text | changes the document, and the card does not say it is one undo step |
| draft_to_sketch | changes the document, and the card does not say it is one undo step |
| fea_analysis | changes the document, and the card does not say it is one undo step |
| fea_clear | changes the document, and the card does not say it is one undo step |
| fea_hold | changes the document, and the card does not say it is one undo step |
| fea_load | changes the document, and the card does not say it is one undo step |
| fea_mesh_region | changes the document, and the card does not say it is one undo step |
| fea_native | changes the document, and the card does not say it is one undo step |
| fea_parts | changes the document, and the card does not say it is one undo step |
| fea_solve | changes the document, and the card does not say it is one undo step |
| feature_remove | changes the document, and the card does not say it is one undo step |
| feature_suppress | changes the document, and the card does not say it is one undo step |
| fem_add | changes the document, and the card does not say it is one undo step |
| fem_linearized_stresses | changes the document, and the card does not say it is one undo step |
| fem_mesh | changes the document, and the card does not say it is one undo step |
| import_file | changes the document, and the card does not say it is one undo step |
| insp_run | changes the document, and the card does not say it is one undo step |
| insp_update | changes the document, and the card does not say it is one undo step |
| link_edit | changes the document, and the card does not say it is one undo step |
| link_make | changes the document, and the card does not say it is one undo step |
| material_clear | changes the document, and the card does not say it is one undo step |
| material_set | changes the document, and the card does not say it is one undo step |
| measure_keep | changes the document, and the card does not say it is one undo step |
| menu_run | changes the document, and the card does not say it is one undo step |
| meshobj_boolean | changes the document, and the card does not say it is one undo step |
| meshobj_boundary | changes the document, and the card does not say it is one undo step |
| meshobj_build_regular_solid | changes the document, and the card does not say it is one undo step |
| meshobj_decimating | changes the document, and the card does not say it is one undo step |
| meshobj_from_shape | changes the document, and the card does not say it is one undo step |
| meshobj_merge | changes the document, and the card does not say it is one undo step |
| meshobj_offset | changes the document, and the card does not say it is one undo step |
| meshobj_project | changes the document, and the card does not say it is one undo step |
| meshobj_refine | changes the document, and the card does not say it is one undo step |
| meshobj_sections | changes the document, and the card does not say it is one undo step |
| meshobj_segments | changes the document, and the card does not say it is one undo step |
| meshobj_split | changes the document, and the card does not say it is one undo step |
| meshobj_transform | changes the document, and the card does not say it is one undo step |
| meshobj_trim | changes the document, and the card does not say it is one undo step |
| meshobj_unwrap | changes the document, and the card does not say it is one undo step |
| note_add | changes the document, and the card does not say it is one undo step |
| note_answer | changes the document, and the card does not say it is one undo step |
| note_delete | changes the document, and the card does not say it is one undo step |
| note_done | changes the document, and the card does not say it is one undo step |
| object_align | changes the document, and the card does not say it is one undo step |
| object_appearance | changes the document, and the card does not say it is one undo step |
| object_delete | changes the document, and the card does not say it is one undo step |
| object_duplicate | changes the document, and the card does not say it is one undo step |
| object_freeze | changes the document, and the card does not say it is one undo step |
| object_group | changes the document, and the card does not say it is one undo step |
| object_lay | changes the document, and the card does not say it is one undo step |
| object_rename | changes the document, and the card does not say it is one undo step |
| object_set | changes the document, and the card does not say it is one undo step |
| object_stack | changes the document, and the card does not say it is one undo step |
| param_bind | changes the document, and the card does not say it is one undo step |
| param_remove | changes the document, and the card does not say it is one undo step |
| param_set | changes the document, and the card does not say it is one undo step |
| part_boolean | changes the document, and the card does not say it is one undo step |
| part_chamfer | changes the document, and the card does not say it is one undo step |
| part_compound | changes the document, and the card does not say it is one undo step |
| part_container | changes the document, and the card does not say it is one undo step |
| part_cross_sections | changes the document, and the card does not say it is one undo step |
| part_datum | changes the document, and the card does not say it is one undo step |
| part_defeaturing | changes the document, and the card does not say it is one undo step |
| part_edit_attachment | changes the document, and the card does not say it is one undo step |
| part_extract | changes the document, and the card does not say it is one undo step |
| part_extrude | changes the document, and the card does not say it is one undo step |
| part_face | changes the document, and the card does not say it is one undo step |
| part_fillet | changes the document, and the card does not say it is one undo step |
| part_fix | changes the document, and the card does not say it is one undo step |
| part_from_mesh | changes the document, and the card does not say it is one undo step |
| part_import_curves | changes the document, and the card does not say it is one undo step |
| part_join | changes the document, and the card does not say it is one undo step |
| part_loft | changes the document, and the card does not say it is one undo step |
| part_offset | changes the document, and the card does not say it is one undo step |
| part_offset2d | changes the document, and the card does not say it is one undo step |
| part_primitive | changes the document, and the card does not say it is one undo step |
| part_projection_on_surface | changes the document, and the card does not say it is one undo step |
| part_refine | changes the document, and the card does not say it is one undo step |
| part_revolve | changes the document, and the card does not say it is one undo step |
| part_ruled | changes the document, and the card does not say it is one undo step |
| part_section | changes the document, and the card does not say it is one undo step |
| part_split | changes the document, and the card does not say it is one undo step |
| part_sweep | changes the document, and the card does not say it is one undo step |
| part_thickness | changes the document, and the card does not say it is one undo step |
| part_transform | changes the document, and the card does not say it is one undo step |
| part_wire | changes the document, and the card does not say it is one undo step |
| pd_binder | changes the document, and the card does not say it is one undo step |
| pd_body_new | changes the document, and the card does not say it is one undo step |
| pd_boolean | changes the document, and the card does not say it is one undo step |
| pd_chamfer | changes the document, and the card does not say it is one undo step |
| pd_clone | changes the document, and the card does not say it is one undo step |
| pd_datum | changes the document, and the card does not say it is one undo step |
| pd_datum_plane | changes the document, and the card does not say it is one undo step |
| pd_draft | changes the document, and the card does not say it is one undo step |
| pd_fillet | changes the document, and the card does not say it is one undo step |
| pd_gear | changes the document, and the card does not say it is one undo step |
| pd_groove | changes the document, and the card does not say it is one undo step |
| pd_helix | changes the document, and the card does not say it is one undo step |
| pd_hole | changes the document, and the card does not say it is one undo step |
| pd_linear_pattern | changes the document, and the card does not say it is one undo step |
| pd_loft | changes the document, and the card does not say it is one undo step |
| pd_mirrored | changes the document, and the card does not say it is one undo step |
| pd_move_feature | changes the document, and the card does not say it is one undo step |
| pd_move_feature_in_tree | changes the document, and the card does not say it is one undo step |
| pd_multitransform | changes the document, and the card does not say it is one undo step |
| pd_pad | changes the document, and the card does not say it is one undo step |
| pd_pipe | changes the document, and the card does not say it is one undo step |
| pd_pocket | changes the document, and the card does not say it is one undo step |
| pd_polar_pattern | changes the document, and the card does not say it is one undo step |
| pd_primitive | changes the document, and the card does not say it is one undo step |
| pd_revolution | changes the document, and the card does not say it is one undo step |
| pd_shaft | changes the document, and the card does not say it is one undo step |
| pd_thickness | changes the document, and the card does not say it is one undo step |
| pd_tip | changes the document, and the card does not say it is one undo step |
| points_crop | changes the document, and the card does not say it is one undo step |
| points_fit | changes the document, and the card does not say it is one undo step |
| points_import | changes the document, and the card does not say it is one undo step |
| points_merge | changes the document, and the card does not say it is one undo step |
| points_mesh | changes the document, and the card does not say it is one undo step |
| points_sample | changes the document, and the card does not say it is one undo step |
| points_structure | changes the document, and the card does not say it is one undo step |
| pref_pack | changes the document, and the card does not say it is one undo step |
| pref_set | changes the document, and the card does not say it is one undo step |
| recompute | changes the document, and the card does not say it is one undo step |
| robot_create | changes the document, and the card does not say it is one undo step |
| robot_move | changes the document, and the card does not say it is one undo step |
| robot_path | changes the document, and the card does not say it is one undo step |
| robot_tool | changes the document, and the card does not say it is one undo step |
| robot_trajectory | changes the document, and the card does not say it is one undo step |
| scad_add_element | changes the document, and the card does not say it is one undo step |
| scad_import | changes the document, and the card does not say it is one undo step |
| scad_op | changes the document, and the card does not say it is one undo step |
| scad_tidy | changes the document, and the card does not say it is one undo step |
| sheet_cells | changes the document, and the card does not say it is one undo step |
| sheet_clear | changes the document, and the card does not say it is one undo step |
| sheet_create | changes the document, and the card does not say it is one undo step |
| sheet_format | changes the document, and the card does not say it is one undo step |
| sheet_import | changes the document, and the card does not say it is one undo step |
| sheet_rows | changes the document, and the card does not say it is one undo step |
| sheet_set | changes the document, and the card does not say it is one undo step |
| sheet_table | changes the document, and the card does not say it is one undo step |
| show | changes the document, and the card does not say it is one undo step |
| sketch_add | changes the document, and the card does not say it is one undo step |
| sketch_array | changes the document, and the card does not say it is one undo step |
| sketch_attach | changes the document, and the card does not say it is one undo step |
| sketch_bspline | changes the document, and the card does not say it is one undo step |
| sketch_carbon | changes the document, and the card does not say it is one undo step |
| sketch_constrain | changes the document, and the card does not say it is one undo step |
| sketch_copy | changes the document, and the card does not say it is one undo step |
| sketch_edit | changes the document, and the card does not say it is one undo step |
| sketch_extend | changes the document, and the card does not say it is one undo step |
| sketch_external | changes the document, and the card does not say it is one undo step |
| sketch_join | changes the document, and the card does not say it is one undo step |
| sketch_merge | changes the document, and the card does not say it is one undo step |
| sketch_mirror | changes the document, and the card does not say it is one undo step |
| sketch_new | changes the document, and the card does not say it is one undo step |
| sketch_offset | changes the document, and the card does not say it is one undo step |
| sketch_projection | changes the document, and the card does not say it is one undo step |
| sketch_to_bspline | changes the document, and the card does not say it is one undo step |
| sketch_validate | changes the document, and the card does not say it is one undo step |
| surface_approx | changes the document, and the card does not say it is one undo step |
| surface_blend | changes the document, and the card does not say it is one undo step |
| surface_cut | changes the document, and the card does not say it is one undo step |
| surface_extend | changes the document, and the card does not say it is one undo step |
| surface_fill | changes the document, and the card does not say it is one undo step |
| surface_geom_fill | changes the document, and the card does not say it is one undo step |
| surface_loft | changes the document, and the card does not say it is one undo step |
| surface_polynomial | changes the document, and the card does not say it is one undo step |
| surface_sections | changes the document, and the card does not say it is one undo step |
| surface_sew | changes the document, and the card does not say it is one undo step |
| surface_thicken | changes the document, and the card does not say it is one undo step |
| td_arch_view | changes the document, and the card does not say it is one undo step |
| td_area | changes the document, and the card does not say it is one undo step |
| td_balloon | changes the document, and the card does not say it is one undo step |
| td_circle_center_lines | changes the document, and the card does not say it is one undo step |
| td_cosmetic | changes the document, and the card does not say it is one undo step |
| td_datum | changes the document, and the card does not say it is one undo step |
| td_detail | changes the document, and the card does not say it is one undo step |
| td_dim | changes the document, and the card does not say it is one undo step |
| td_dim_align | changes the document, and the card does not say it is one undo step |
| td_dim_format | changes the document, and the card does not say it is one undo step |
| td_dim_special | changes the document, and the card does not say it is one undo step |
| td_dimension_repair | changes the document, and the card does not say it is one undo step |
| td_dimset | changes the document, and the card does not say it is one undo step |
| td_fill_template_fields | changes the document, and the card does not say it is one undo step |
| td_finish | changes the document, and the card does not say it is one undo step |
| td_gdt | changes the document, and the card does not say it is one undo step |
| td_hatch | changes the document, and the card does not say it is one undo step |
| td_leader | changes the document, and the card does not say it is one undo step |
| td_lines | changes the document, and the card does not say it is one undo step |
| td_note | changes the document, and the card does not say it is one undo step |
| td_page | changes the document, and the card does not say it is one undo step |
| td_projection | changes the document, and the card does not say it is one undo step |
| td_section | changes the document, and the card does not say it is one undo step |
| td_section_position | changes the document, and the card does not say it is one undo step |
| td_spreadsheet_view | changes the document, and the card does not say it is one undo step |
| td_tolerance | changes the document, and the card does not say it is one undo step |
| td_view | changes the document, and the card does not say it is one undo step |
| td_view_more | changes the document, and the card does not say it is one undo step |
| td_weld | changes the document, and the card does not say it is one undo step |
| text_document | changes the document, and the card does not say it is one undo step |
| varset_new | changes the document, and the card does not say it is one undo step |
| varset_set | changes the document, and the card does not say it is one undo step |

## writesFile

| Tool | Finding |
|---|---|
| bim_panel_out | writes a file, and the card does not say where |
| dialog_answer | writes a file, and the card does not say where |
| doc_save_all | writes a file, and the card does not say where |
| export | writes a file, and the card does not say where |
| fea_export | writes a file, and the card does not say where |
| object_appearance | writes a file, and the card does not say where |
| sheet_export | writes a file, and the card does not say where |
| td_export | writes a file, and the card does not say where |

import * as THREE from 'three';
import { OrbitControls } from '/static/vendor/three/OrbitControls.js';
import { CSS2DRenderer, CSS2DObject } from '/static/vendor/three/CSS2DRenderer.js';

const CLICK_TOLERANCE_PX = 6;
const COMPARTMENT_INSET_CM = 0.4;

function css_color(css_variable, fallback_color) {
  const css_value = getComputedStyle(document.documentElement).getPropertyValue(css_variable).trim();
  return new THREE.Color(css_value || fallback_color);
}

/** Footprint after rotation; units turned by 90 or 270 degrees swap width and depth. */
export function placement_footprint(unit_placement) {
  const rotation_quarter = ((Math.round((unit_placement.placement_rotation_deg || 0) / 90) % 4) + 4) % 4;
  const footprint_swapped = rotation_quarter % 2 === 1;
  return {
    footprint_width: footprint_swapped ? unit_placement.placement_depth_cm : unit_placement.placement_width_cm,
    footprint_depth: footprint_swapped ? unit_placement.placement_width_cm : unit_placement.placement_depth_cm,
  };
}

/**
 * Wireframe room with its furniture. Units are line boxes, compartments are
 * outlined on the front face and carry invisible pick planes, so a click on a
 * drawer in 3D opens the same compartment as a click in the 2D sketch.
 *
 * Scene units are centimetres: x along the room width, y up, z away from the back wall.
 */
export class RoomScene {
  constructor(scene_host, scene_options = {}) {
    this.scene_host = scene_host;
    this.on_pick = scene_options.on_pick || (() => {});
    this.on_hover = scene_options.on_hover || (() => {});
    this.scene_pick_targets = [];
    this.scene_pulse_materials = [];

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(50, 1, 1, 20000);
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.label_renderer = new CSS2DRenderer();
    this.label_renderer.domElement.className = 'room3d__labels';
    scene_host.append(this.renderer.domElement, this.label_renderer.domElement);

    this.controls = new OrbitControls(this.camera, this.renderer.domElement);
    this.controls.enableDamping = true;
    this.controls.maxPolarAngle = Math.PI * 0.495; // never look from below the floor

    this.raycaster = new THREE.Raycaster();
    this.pointer_down_at = null;
    this._bind_pointer();

    this.resize_observer = new ResizeObserver(() => this.resize());
    this.resize_observer.observe(scene_host);
    this.resize();

    this.renderer.setAnimationLoop((frame_time) => this._frame(frame_time));
  }

  resize() {
    const host_width = this.scene_host.clientWidth || 1;
    const host_height = this.scene_host.clientHeight || 1;
    this.camera.aspect = host_width / host_height;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(host_width, host_height);
    this.label_renderer.setSize(host_width, host_height);
  }

  _frame(frame_time) {
    const pulse_value = 0.35 + 0.3 * (0.5 + 0.5 * Math.sin(frame_time / 220));
    for (const pulse_material of this.scene_pulse_materials) pulse_material.opacity = pulse_value;
    this.controls.update();
    this.renderer.render(this.scene, this.camera);
    this.label_renderer.render(this.scene, this.camera);
  }

  _pick_at(pointer_event) {
    const canvas_rect = this.renderer.domElement.getBoundingClientRect();
    const pointer_ndc = new THREE.Vector2(
      ((pointer_event.clientX - canvas_rect.left) / canvas_rect.width) * 2 - 1,
      -((pointer_event.clientY - canvas_rect.top) / canvas_rect.height) * 2 + 1,
    );
    this.raycaster.setFromCamera(pointer_ndc, this.camera);
    return this.raycaster.intersectObjects(this.scene_pick_targets, false)[0]?.object.userData || null;
  }

  _bind_pointer() {
    const canvas_node = this.renderer.domElement;
    canvas_node.addEventListener('pointerdown', (pointer_event) => {
      this.pointer_down_at = { x: pointer_event.clientX, y: pointer_event.clientY };
    });
    canvas_node.addEventListener('pointerup', (pointer_event) => {
      if (!this.pointer_down_at) return;
      const moved_px = Math.hypot(pointer_event.clientX - this.pointer_down_at.x, pointer_event.clientY - this.pointer_down_at.y);
      this.pointer_down_at = null;
      // A drag rotates the camera; only a near-stationary press counts as a click.
      if (moved_px > CLICK_TOLERANCE_PX) return;
      const picked_data = this._pick_at(pointer_event);
      if (picked_data) this.on_pick(picked_data);
    });
    canvas_node.addEventListener('pointermove', (pointer_event) => {
      if (pointer_event.buttons) return;
      const hovered_data = this._pick_at(pointer_event);
      canvas_node.style.cursor = hovered_data ? 'pointer' : 'grab';
      this.on_hover(hovered_data);
    });
  }

  _clear() {
    for (const scene_child of [...this.scene.children]) {
      this.scene.remove(scene_child);
      scene_child.traverse((scene_node) => {
        scene_node.geometry?.dispose();
        scene_node.material?.dispose?.();
        if (scene_node.isCSS2DObject) scene_node.element.remove();
      });
    }
    this.scene_pick_targets = [];
    this.scene_pulse_materials = [];
  }

  _label(label_text, label_class) {
    const label_node = document.createElement('div');
    label_node.className = label_class;
    label_node.textContent = label_text;
    return new CSS2DObject(label_node);
  }

  _line_material(line_color) {
    return new THREE.LineBasicMaterial({ color: line_color });
  }

  _room_lines(room, line_color, grid_color) {
    const room_group = new THREE.Group();
    const room_box = new THREE.LineSegments(
      new THREE.EdgesGeometry(new THREE.BoxGeometry(room.room_width_cm, room.room_height_cm, room.room_depth_cm)),
      this._line_material(line_color),
    );
    room_box.position.set(room.room_width_cm / 2, room.room_height_cm / 2, room.room_depth_cm / 2);
    room_group.add(room_box);

    const grid_points = [];
    for (let grid_x = 50; grid_x < room.room_width_cm; grid_x += 50) grid_points.push(grid_x, 0, 0, grid_x, 0, room.room_depth_cm);
    for (let grid_z = 50; grid_z < room.room_depth_cm; grid_z += 50) grid_points.push(0, 0, grid_z, room.room_width_cm, 0, grid_z);
    const grid_geometry = new THREE.BufferGeometry();
    grid_geometry.setAttribute('position', new THREE.Float32BufferAttribute(grid_points, 3));
    room_group.add(new THREE.LineSegments(grid_geometry, this._line_material(grid_color)));

    const back_wall_label = this._label(room.room_name, 'room3d__wall');
    back_wall_label.position.set(room.room_width_cm / 2, room.room_height_cm, 0);
    room_group.add(back_wall_label);
    return room_group;
  }

  unit_center(storage_unit) {
    const unit_placement = storage_unit.unit_placement;
    const { footprint_width, footprint_depth } = placement_footprint(unit_placement);
    return new THREE.Vector3(
      unit_placement.placement_x_cm + footprint_width / 2,
      (unit_placement.placement_z_cm || 0) + unit_placement.placement_height_cm / 2,
      unit_placement.placement_y_cm + footprint_depth / 2,
    );
  }

  _unit_group(storage_unit, highlight_set, scene_colors) {
    const unit_placement = storage_unit.unit_placement;
    const unit_width = unit_placement.placement_width_cm;
    const unit_height = unit_placement.placement_height_cm;
    const unit_depth = unit_placement.placement_depth_cm;
    const unit_is_hit = storage_unit.compartments.some((compartment) => highlight_set.has(compartment.compartment_id));

    const unit_group = new THREE.Group();
    unit_group.position.copy(this.unit_center(storage_unit));
    unit_group.rotation.y = THREE.MathUtils.degToRad(unit_placement.placement_rotation_deg || 0);

    const body_mesh = new THREE.Mesh(
      new THREE.BoxGeometry(unit_width, unit_height, unit_depth),
      new THREE.MeshBasicMaterial({ transparent: true, opacity: 0, depthWrite: false }),
    );
    body_mesh.userData = { pick_unit_id: storage_unit.unit_id, pick_label: storage_unit.unit_name };
    unit_group.add(body_mesh);
    unit_group.add(new THREE.LineSegments(new THREE.EdgesGeometry(body_mesh.geometry), this._line_material(unit_is_hit ? scene_colors.accent : scene_colors.unit)));

    const cell_width = unit_width / storage_unit.unit_columns;
    const cell_height = unit_height / storage_unit.unit_rows;
    const front_z = unit_depth / 2;
    const outline_points = [];
    for (const compartment of storage_unit.compartments) {
      const rect_left = -unit_width / 2 + (compartment.compartment_column - 1) * cell_width + COMPARTMENT_INSET_CM;
      const rect_right = rect_left + compartment.compartment_column_span * cell_width - 2 * COMPARTMENT_INSET_CM;
      const rect_top = unit_height / 2 - (compartment.compartment_row - 1) * cell_height - COMPARTMENT_INSET_CM;
      const rect_bottom = rect_top - compartment.compartment_row_span * cell_height + 2 * COMPARTMENT_INSET_CM;
      outline_points.push(
        rect_left, rect_top, front_z, rect_right, rect_top, front_z,
        rect_right, rect_top, front_z, rect_right, rect_bottom, front_z,
        rect_right, rect_bottom, front_z, rect_left, rect_bottom, front_z,
        rect_left, rect_bottom, front_z, rect_left, rect_top, front_z,
      );

      const compartment_hit = highlight_set.has(compartment.compartment_id);
      const plane_material = new THREE.MeshBasicMaterial({
        color: scene_colors.accent, transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide,
      });
      if (compartment_hit) this.scene_pulse_materials.push(plane_material);
      const pick_plane = new THREE.Mesh(new THREE.PlaneGeometry(rect_right - rect_left, rect_top - rect_bottom), plane_material);
      pick_plane.position.set((rect_left + rect_right) / 2, (rect_top + rect_bottom) / 2, front_z + 0.2);
      pick_plane.userData = {
        pick_unit_id: storage_unit.unit_id,
        pick_compartment_id: compartment.compartment_id,
        pick_label: `${storage_unit.unit_name} › ${compartment.compartment_label}`,
      };
      unit_group.add(pick_plane);
      this.scene_pick_targets.push(pick_plane);

      if (compartment_hit) {
        const hit_label = this._label(compartment.compartment_label, 'room3d__hit');
        hit_label.position.set((rect_left + rect_right) / 2, (rect_top + rect_bottom) / 2, front_z + 1);
        unit_group.add(hit_label);
      }
    }
    // Body last so compartment planes in front of it win the raycast.
    this.scene_pick_targets.push(body_mesh);

    const outline_geometry = new THREE.BufferGeometry();
    outline_geometry.setAttribute('position', new THREE.Float32BufferAttribute(outline_points, 3));
    unit_group.add(new THREE.LineSegments(outline_geometry, this._line_material(scene_colors.compartment)));

    const unit_label = this._label(storage_unit.unit_name, `room3d__unit${unit_is_hit ? ' is-hit' : ''}`);
    unit_label.position.set(0, unit_height / 2 + 6, 0);
    unit_group.add(unit_label);
    return unit_group;
  }

  render(room, placed_units, render_options = {}) {
    this._clear();
    const scene_colors = {
      background: css_color('--c-surface', '#ffffff'),
      room: css_color('--c-muted', '#667085'),
      grid: css_color('--c-line', '#d9dde3'),
      unit: css_color('--c-ink', '#1f2933'),
      compartment: css_color('--c-muted', '#667085'),
      accent: css_color('--c-accent', '#f5a524'),
    };
    this.scene.background = scene_colors.background;
    this.scene.add(this._room_lines(room, scene_colors.room, scene_colors.grid));

    const highlight_set = new Set(render_options.highlight_ids || []);
    for (const storage_unit of placed_units) this.scene.add(this._unit_group(storage_unit, highlight_set, scene_colors));

    const focus_unit = placed_units.find((storage_unit) => storage_unit.unit_id === render_options.focus_unit_id)
      || placed_units.find((storage_unit) => storage_unit.compartments.some((compartment) => highlight_set.has(compartment.compartment_id)));
    if (focus_unit) this.focus_unit(focus_unit);
    else this.overview(room);
  }

  overview(room) {
    const room_center = new THREE.Vector3(room.room_width_cm / 2, room.room_height_cm * 0.3, room.room_depth_cm / 2);
    const view_distance = Math.max(room.room_width_cm, room.room_depth_cm) * 1.3;
    this.controls.target.copy(room_center);
    this.camera.position.set(room.room_width_cm / 2, room.room_height_cm * 1.6, room.room_depth_cm / 2 + view_distance);
    this.controls.update();
  }

  /** Puts the camera in front of the unit, slightly above, so the lit drawer is visible at once. */
  focus_unit(storage_unit) {
    const unit_center = this.unit_center(storage_unit);
    const rotation_rad = THREE.MathUtils.degToRad(storage_unit.unit_placement.placement_rotation_deg || 0);
    const front_direction = new THREE.Vector3(Math.sin(rotation_rad), 0, Math.cos(rotation_rad));
    const view_distance = Math.max(storage_unit.unit_placement.placement_height_cm, storage_unit.unit_placement.placement_width_cm) * 2.2 + 60;
    this.controls.target.copy(unit_center);
    this.camera.position.copy(unit_center).addScaledVector(front_direction, view_distance).add(new THREE.Vector3(view_distance * 0.25, view_distance * 0.35, 0));
    this.controls.update();
  }

  dispose() {
    this.renderer.setAnimationLoop(null);
    this.resize_observer.disconnect();
    this.controls.dispose();
    this._clear();
    this.renderer.dispose();
    this.renderer.domElement.remove();
    this.label_renderer.domElement.remove();
  }
}

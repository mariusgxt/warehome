import { el } from '../dom.js';

/**
 * Shows an STL attachment in a modal with orbit controls. three.js is imported
 * lazily so opening the parts list on a phone does not pull 2 MB of WebGL code.
 */
export class ModelViewer {
  constructor(app_context) {
    this.app_context = app_context;
  }

  async open(model_url, model_title) {
    const [THREE, { OrbitControls }, { STLLoader }] = await Promise.all([
      import('three'),
      import('/static/vendor/three/OrbitControls.js'),
      import('/static/vendor/three/STLLoader.js'),
    ]);
    const viewer_host = el('div', { class: 'model-viewer' });
    const size_node = el('p', { class: 'muted' });
    const dialog_node = el('dialog', { class: 'dialog dialog--wide' },
      el('h2', {}, model_title),
      viewer_host,
      size_node,
      el('div', { class: 'dialog__actions' },
        el('a', { class: 'btn', href: model_url, download: '' }, this.app_context.i18n.t('model.download')),
        el('span', { class: 'spacer' }),
        el('button', { type: 'button', class: 'btn btn--primary', onclick: () => dialog_node.close() }, this.app_context.i18n.t('model.close'))));
    document.body.append(dialog_node);
    dialog_node.showModal();

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    viewer_host.append(renderer.domElement);
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(getComputedStyle(document.documentElement).getPropertyValue('--c-surface').trim() || '#ffffff');
    scene.add(new THREE.HemisphereLight(0xffffff, 0x444444, 2.2));
    const key_light = new THREE.DirectionalLight(0xffffff, 1.6);
    key_light.position.set(1, 2, 1.5);
    scene.add(key_light);
    const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 10000);
    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;

    const model_geometry = new STLLoader().parse(await (await fetch(model_url)).arrayBuffer());
    // STL files from CAD are Z-up; the viewer is Y-up.
    model_geometry.rotateX(-Math.PI / 2);
    model_geometry.computeBoundingBox();
    const model_box = model_geometry.boundingBox;
    const model_size = model_box.getSize(new THREE.Vector3());
    const model_center = model_box.getCenter(new THREE.Vector3());
    const model_mesh = new THREE.Mesh(model_geometry, new THREE.MeshStandardMaterial({ color: 0xb8bec6, metalness: 0.55, roughness: 0.35 }));
    scene.add(model_mesh);
    scene.add(new THREE.LineSegments(new THREE.EdgesGeometry(model_geometry, 25), new THREE.LineBasicMaterial({ color: 0x1f2933 })));
    size_node.textContent = `${model_size.x.toFixed(1)} × ${model_size.z.toFixed(1)} × ${model_size.y.toFixed(1)} mm`;

    const view_radius = Math.max(model_size.x, model_size.y, model_size.z);
    controls.target.copy(model_center);
    camera.position.copy(model_center).add(new THREE.Vector3(view_radius * 1.1, view_radius * 0.9, view_radius * 1.4));

    const resize = () => {
      const host_width = viewer_host.clientWidth || 1;
      const host_height = viewer_host.clientHeight || 1;
      camera.aspect = host_width / host_height;
      camera.updateProjectionMatrix();
      renderer.setSize(host_width, host_height);
    };
    const resize_observer = new ResizeObserver(resize);
    resize_observer.observe(viewer_host);
    resize();
    renderer.setAnimationLoop(() => { controls.update(); renderer.render(scene, camera); });

    dialog_node.addEventListener('close', () => {
      renderer.setAnimationLoop(null);
      resize_observer.disconnect();
      controls.dispose();
      model_geometry.dispose();
      renderer.dispose();
      dialog_node.remove();
    });
  }

  static is_model(attachment) {
    return /\.stl$/i.test(attachment.attachment_filename);
  }
}

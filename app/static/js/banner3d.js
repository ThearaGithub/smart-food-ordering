/* Hero banner: a playable 3D dish on the menu page.
 *
 * Everything is built from primitives at runtime, so the repo ships no model
 * files. Three.js is a pinned CDN ES module loaded by menu.html only, and the
 * banner is decoration: if WebGL, the CDN or JS is missing, the dish photo
 * underneath stays put and the menu works exactly as before.
 *
 * Controls: drag to spin (orbit), dot, or the ‹ › buttons; the dish also advances
 * on its own every CYCLE_MS. `prefers-reduced-motion` stops the spin and the fade
 * but not the advance - a Windows "animations off" setting should not freeze the
 * banner.
 */

import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const host = document.querySelector("[data-hero3d]");

// Each preset carries the real photo of the dish it models, so the banner always
// shows a photograph next to the 3D version.
const PRESETS = [
  { key: "mains", dish: "Grilled chicken rice", photo: "/static/img/dishes/grilled-chicken-rice.jpg" },
  { key: "soup", dish: "Kuy Teav", photo: "/static/img/dishes/kuy-teav.jpg" },
  { key: "snacks", dish: "Fried spring rolls", photo: "/static/img/dishes/fried-spring-rolls.jpg" },
  { key: "dessert", dish: "Mango sticky rice", photo: "/static/img/dishes/mango-sticky-rice.jpg" },
  { key: "drink", dish: "Cambodian iced coffee", photo: "/static/img/dishes/cambodian-iced-coffee.jpg" },
];

const CYCLE_MS = 5500;

if (host) boot(host);

function boot(host) {
  const stage = host.querySelector(".hero3d-stage");
  const hint = host.querySelector("[data-hero3d-hint]");
  const photo = host.querySelector("[data-hero3d-photo]");
  const caption = host.querySelector("[data-hero3d-caption]");
  const dots = [...host.querySelectorAll("[data-hero3d-preset]")];
  const prev = host.querySelector("[data-hero3d-prev]");
  const next = host.querySelector("[data-hero3d-next]");
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
  } catch (err) {
    return;                                    // photo fallback stays visible
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  stage.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 100);
  camera.position.set(0.7, 2.4, 5.2);

  // Soft studio light comes from a pre-filtered room, which is what stops the
  // plate looking like flat plastic.
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.045).texture;

  const key = new THREE.DirectionalLight(0xfff2e0, 2.6);
  key.position.set(3, 6, 4);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.left = -4;
  key.shadow.camera.right = 4;
  key.shadow.camera.top = 4;
  key.shadow.camera.bottom = -4;
  key.shadow.bias = -0.0005;
  scene.add(key);

  const floor = new THREE.Mesh(new THREE.PlaneGeometry(30, 30), new THREE.ShadowMaterial({ opacity: 0.34 }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -0.075;
  floor.receiveShadow = true;
  scene.add(floor);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 0.32, 0);
  controls.enablePan = false;
  controls.enableZoom = false;
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.minPolarAngle = 0.45;
  controls.maxPolarAngle = Math.PI / 2.1;
  controls.autoRotate = !reduced;
  controls.autoRotateSpeed = 0.75;
  controls.update();

  let current = null;
  let index = 0;
  let swapAt = 0;

  const show = (i) => {
    index = ((i % PRESETS.length) + PRESETS.length) % PRESETS.length;
    if (current) {
      scene.remove(current);
      dispose(current);
    }
    current = build(PRESETS[index].key);
    current.scale.setScalar(reduced ? 1 : 0.86);
    scene.add(current);
    grow = reduced ? 1 : 0;                    // animated back up to 1 unless motion is off
    dots.forEach((dot, n) => dot.classList.toggle("on", n === index));

    const preset = PRESETS[index];
    if (photo) {
      photo.src = preset.photo;
      photo.alt = preset.dish;
    }
    if (caption) caption.textContent = preset.dish;
    hint.textContent = `${preset.dish} · drag to spin`;

    // Slide the photo in as the dish changes, so the carousel reads as movement
    // rather than a jump cut.
    if (!reduced && photo && photo.animate) {
      photo.animate(
        [
          { opacity: 0.2, transform: "scale(1.06)" },
          { opacity: 1, transform: "none" },
        ],
        { duration: 480, easing: "cubic-bezier(.2, .8, .2, 1)" },
      );
    }
    swapAt = performance.now() + CYCLE_MS;
  };
  let grow = 1;

  const ready = () => {
    renderer.render(scene, camera);
    stage.classList.add("is-ready");
  };
  show(0);
  ready();

  const resize = () => {
    const w = stage.clientWidth || 1;
    const h = stage.clientHeight || 1;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);

    // Fit the widest dish in the frame for the current aspect, so the plate is
    // never clipped on a tall phone or lost in a wide desktop column.
    const vFov = THREE.MathUtils.degToRad(camera.fov);
    const hFov = 2 * Math.atan(Math.tan(vFov / 2) * camera.aspect);
    const distance = 2.15 / Math.tan(Math.min(vFov, hFov) / 2) * 0.92;
    camera.position
      .sub(controls.target)
      .normalize()
      .multiplyScalar(distance)
      .add(controls.target);
    controls.update();
  };
  new ResizeObserver(resize).observe(stage);
  resize();

  let visible = true;
  new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    if (!visible && current) swapAt = performance.now() + CYCLE_MS;   // don't burn CPU off-screen
  }).observe(stage);

  // Auto-advance keeps going under the cursor; only a drag or keyboard focus pauses it.
  let paused = false;
  stage.addEventListener("pointerdown", () => { paused = true; });
  window.addEventListener("pointerup", () => { paused = false; });
  host.addEventListener("focusin", () => { paused = true; });
  host.addEventListener("focusout", () => { paused = false; });
      dots.forEach((dot, n) => {
      dot.addEventListener("click", () => show(n));
    });

    if (prev) prev.addEventListener("click", () => show(index - 1));
    if (next) next.addEventListener("click", () => show(index + 1));

  // Left/right arrows step the banner while it or its buttons have focus.
  host.addEventListener("keydown", (event) => {
    if (event.key === "ArrowRight") {
      event.preventDefault();
      show(index + 1);
    }
    if (event.key === "ArrowLeft") {
      event.preventDefault();
      show(index - 1);
    }
  });

  // Clicking a dot or arrow restarts the dwell time instead of jumping again a
  // moment later.
  host.addEventListener("click", (event) => {
    if (event.target.closest("[data-hero3d-preset], [data-hero3d-prev], [data-hero3d-next]")) {
      swapAt = performance.now() + CYCLE_MS;
    }
  });

  renderer.setAnimationLoop(() => {
    if (!visible) return;
    if (grow < 1) {
      grow = Math.min(1, grow + 0.045);
      current.scale.setScalar(0.86 + 0.14 * easeOut(grow));
    }
    if (!paused && performance.now() > swapAt) show(index + 1);
    controls.update();
    renderer.render(scene, camera);
  });
}

/* --- compositions -------------------------------------------------------- */

function build(kind) {
  const group = new THREE.Group();
  if (kind === "soup") group.add(...bowl(1.2), ...broth());
  else if (kind === "dessert") group.add(...bowl(1.05), ...scoops());
  else if (kind === "drink") group.add(...glass());
  else {
    group.add(...plate());
    if (kind === "snacks") group.add(...rolls(), ...ramekin(0.6, -0.55));
    else group.add(...rice(), ...grill(), ...ramekin(0.85, 0.62));
  }
  group.traverse((obj) => {
    if (obj.isMesh) {
      obj.castShadow = true;
      obj.receiveShadow = true;
    }
  });
  return group;
}

function mat(color, extra = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.6, metalness: 0, ...extra });
}

function plate() {
  const g = new THREE.Group();
  const body = new THREE.Mesh(new THREE.CylinderGeometry(1.95, 1.8, 0.13, 96), mat(0xf8f4ec, { roughness: 0.34 }));
  const rim = new THREE.Mesh(new THREE.TorusGeometry(1.95, 0.06, 20, 96), mat(0xffffff, { roughness: 0.28 }));
  rim.rotation.x = Math.PI / 2;
  rim.position.y = 0.065;
  const well = new THREE.Mesh(new THREE.CylinderGeometry(1.55, 1.55, 0.05, 80), mat(0xefe7da, { roughness: 0.5 }));
  well.position.y = 0.075;
  g.add(body, rim, well);
  return [g];
}

function rice() {
  // A dome of individual grains reads as rice; a smooth hemisphere reads as an egg.
  const count = 110;
  const grains = new THREE.InstancedMesh(
    new THREE.SphereGeometry(0.062, 7, 5),
    mat(0xfbf4e4, { roughness: 0.92 }),
    count,
  );
  const m = new THREE.Matrix4();
  for (let i = 0; i < count; i += 1) {
    const a = i * 2.39996;
    const r = Math.sqrt((i + 0.5) / count) * 0.74;
    const lift = Math.sqrt(Math.max(0, 1 - (r / 0.8) ** 2)) * 0.4;
    m.makeTranslation(Math.cos(a) * r - 0.52, 0.13 + lift, Math.sin(a) * r * 0.92 + 0.06);
    grains.setMatrixAt(i, m);
  }
  return [grains];
}

function grill() {
  const parts = [];
  const hues = [0x9c3f1a, 0xb04f20, 0x833414, 0xbb6428];
  // A loose stack reads as "grilled meat" better than a flat scatter.
  const spots = [
    [0.15, 0.0, 0.18], [0.62, 0.02, 0.24], [0.34, 0.0, 0.5], [0.8, 0.0, -0.06],
    [0.5, 0.0, -0.24], [0.16, 0.0, -0.38], [0.74, 0.0, 0.5], [0.36, 0.3, 0.16],
    [0.66, 0.28, 0.0], [0.5, 0.32, -0.2], [0.44, 0.55, -0.04],
  ];
  spots.forEach(([x, y, z], i) => {
    const size = 0.26 + (i % 3) * 0.05;
    const chunk = new THREE.Mesh(new THREE.IcosahedronGeometry(size, 0), mat(hues[i % hues.length], { roughness: 0.42, flatShading: true }));
    chunk.position.set(x, 0.28 + y, z);
    chunk.rotation.set(i * 0.7, i * 1.3, i * 0.4);
    chunk.scale.set(1, 0.82, 1 + (i % 3) * 0.12);
    parts.push(chunk);
  });
  parts.push(...greens(6, 1.0));
  return parts;
}

function greens(count, spread) {
  const parts = [];
  for (let i = 0; i < count; i += 1) {
    const leaf = new THREE.Mesh(new THREE.SphereGeometry(0.075, 14, 10), mat(0x4c7a2e, { roughness: 0.55 }));
    leaf.scale.set(1.7, 0.45, 1.1);
    const a = i * 2.1;
    leaf.position.set(Math.cos(a) * spread * 0.55 + 0.42, 0.2 + (i % 2) * 0.1, Math.sin(a) * spread * 0.55);
    leaf.rotation.set(i, i * 1.7, i * 0.6);
    parts.push(leaf);
  }
  return parts;
}

function ramekin(x, z) {
  const g = new THREE.Group();
  const shell = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.24, 0.22, 40, 1, true), mat(0xf3ece0, { roughness: 0.35, side: THREE.DoubleSide }));
  shell.position.y = 0.11;
  const sauce = new THREE.Mesh(new THREE.CircleGeometry(0.26, 32), mat(0x7a3312, { roughness: 0.25 }));
  sauce.rotation.x = -Math.PI / 2;
  sauce.position.y = 0.17;
  g.add(shell, sauce);
  g.position.set(x, 0.11, z);
  return [g];
}

function rolls() {
  const parts = [];
  const colors = [0xd9a457, 0xcb8f42, 0xe0b168];
  for (let i = 0; i < 4; i += 1) {
    const roll = new THREE.Mesh(new THREE.CapsuleGeometry(0.2, 0.72, 10, 24), mat(colors[i % colors.length], { roughness: 0.38 }));
    roll.rotation.z = Math.PI / 2;
    roll.rotation.y = i % 2 ? 0.4 : -0.34;
    roll.position.set(-0.12 + (i % 2) * 0.22, 0.3 + (i % 2) * 0.02, -0.88 + i * 0.58);
    parts.push(roll);
  }
  parts.push(...greens(3, 0.6));
  return parts;
}

function bowl(radius) {
  const p = [
    [0.001, 0], [0.55, 0.02], [0.95, 0.17], [1.25, 0.52],
    [1.35, 0.78], [1.33, 0.82], [1.18, 0.58], [0.9, 0.27], [0.5, 0.13], [0.001, 0.11],
  ].map(([r, y]) => new THREE.Vector2(r * radius, y));
  const mesh = new THREE.Mesh(new THREE.LatheGeometry(p, 80), mat(0xf7f2e9, { roughness: 0.28, side: THREE.DoubleSide }));
  mesh.position.y = 0.13;
  return [mesh];
}

function broth() {
  const parts = [];
  const surface = new THREE.Mesh(new THREE.CircleGeometry(1.0, 56), mat(0xd7a24c, { roughness: 0.3 }));
  surface.rotation.x = -Math.PI / 2;
  surface.position.y = 0.65;
  parts.push(surface);
  for (let i = 0; i < 10; i += 1) {
    const strand = new THREE.Mesh(new THREE.TorusGeometry(0.1 + (i % 3) * 0.04, 0.02, 8, 28), mat(0xf8f1e1, { roughness: 0.75 }));
    strand.rotation.x = -Math.PI / 2 + 0.1 * i;
    strand.position.set(Math.cos(i * 1.9) * 0.55, 0.66, Math.sin(i * 1.9) * 0.55);
    parts.push(strand);
  }
  parts.push(...greens(6, 0.8));
  return parts;
}

function scoops() {
  const parts = [];
  const spots = [[0, 0], [0.42, 0.24], [-0.36, 0.3], [0.05, -0.42]];
  spots.forEach(([x, z], i) => {
    const scoop = new THREE.Mesh(
      new THREE.SphereGeometry(0.4 - i * 0.02, 36, 26),
      mat(i % 2 ? 0xf7ecc4 : 0xf2e2b4, { roughness: 0.85 }),
    );
    scoop.position.set(x * 1.15, 0.62 + i * 0.04, z * 1.15);
    scoop.scale.y = 0.86;
    parts.push(scoop);
  });
  for (let i = 0; i < 6; i += 1) {
    const slice = new THREE.Mesh(new THREE.BoxGeometry(0.38, 0.055, 0.15), mat(0xf0a63a, { roughness: 0.45 }));
    slice.position.set(-0.55 + i * 0.02, 1.0 + i * 0.035, -0.32 + i * 0.11);
    slice.rotation.set(0.15, 0.5 + i * 0.2, 0.25);
    parts.push(slice);
  }
  return parts;
}

function glass() {
  const parts = [];
  const profile = [
    [0.001, 0], [0.6, 0], [0.64, 0.08], [0.7, 1.5], [0.74, 1.58],
  ].map(([r, y]) => new THREE.Vector2(r, y));
  const shell = new THREE.Mesh(
    new THREE.LatheGeometry(profile, 56),
    new THREE.MeshPhysicalMaterial({
      color: 0xffffff, roughness: 0.05, metalness: 0, transparent: true,
      opacity: 0.28, side: THREE.DoubleSide, transmission: 0.35, thickness: 0.4,
    }),
  );
  parts.push(shell);

  const liquid = new THREE.Mesh(new THREE.CylinderGeometry(0.65, 0.58, 1.1, 48), mat(0x8a5222, { roughness: 0.22 }));
  liquid.position.y = 0.6;
  parts.push(liquid);

  for (let i = 0; i < 5; i += 1) {
    const ice = new THREE.Mesh(
      new THREE.BoxGeometry(0.24, 0.24, 0.24),
      mat(0xffffff, { roughness: 0.08, transparent: true, opacity: 0.5 }),
    );
    ice.position.set([-0.25, 0.2, 0.05, -0.15, 0.3][i], 0.85 + (i % 3) * 0.22, [0.15, -0.2, 0.28, -0.05, 0.1][i]);
    ice.rotation.set(i * 0.6, i * 0.9, i * 0.4);
    parts.push(ice);
  }

  const straw = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 2.1, 20), mat(0xe8b53c, { roughness: 0.4 }));
  straw.position.set(0.3, 1.1, 0.12);
  straw.rotation.z = -0.16;
  parts.push(straw);

  const lime = new THREE.Mesh(new THREE.TorusGeometry(0.14, 0.045, 12, 24), mat(0x7fa93f, { roughness: 0.5 }));
  lime.position.set(0.66, 1.52, 0.02);
  lime.rotation.set(Math.PI / 2.2, 0.4, 0);
  parts.push(lime);
  return parts;
}

/* --- helpers ------------------------------------------------------------- */

function easeOut(t) {
  return 1 - (1 - t) * (1 - t);
}

function dispose(object) {
  object.traverse((node) => {
    if (node.geometry) node.geometry.dispose();
    if (node.material) {
      const list = Array.isArray(node.material) ? node.material : [node.material];
      list.forEach((m) => m.dispose());
    }
  });
}

/* Interactive 3D dish viewer.
 *
 * The dish is built from primitives at runtime (no .glb files exist for Khmer
 * food), so the page ships no model assets. Three.js itself comes from a CDN as
 * an ES module, which means this page is the only place that pays for it: the
 * menu, cart and checkout never load it.
 *
 * Nothing here is required to order. If WebGL is missing, or the module fails to
 * load, the <img> fallback underneath stays visible and the page still works.
 */

import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const host = document.querySelector("[data-dish3d]");

function start(host) {
  const stage = host.querySelector(".dish3d-stage");
  const status = host.querySelector(".dish3d-status");
  const category = host.dataset.category || "Mains";
  const name = host.dataset.name || "Dish";

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  } catch (err) {
    status.textContent = "This browser cannot show the 3D view — the photo is shown instead.";
    return;
  }

  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  stage.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(32, 1, 0.1, 100);
  camera.position.set(1.35, 2.6, 4.75);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.target.set(0, 0.42, 0);
  controls.enablePan = false;
  controls.enableDamping = true;
  controls.dampingFactor = 0.06;
  controls.minDistance = 4.2;
  controls.maxDistance = 10;
  controls.minPolarAngle = 0.35;
  controls.maxPolarAngle = Math.PI / 2.15;
  controls.autoRotate = !reduced;
  controls.autoRotateSpeed = 0.9;
  controls.update();

  scene.add(new THREE.HemisphereLight(0xffffff, 0x6b6357, 1.15));
  const key = new THREE.DirectionalLight(0xfff3e2, 2.3);
  key.position.set(3.5, 6.5, 4.5);
  key.castShadow = true;
  key.shadow.mapSize.set(1024, 1024);
  key.shadow.camera.near = 1;
  key.shadow.camera.far = 20;
  key.shadow.camera.left = -4;
  key.shadow.camera.right = 4;
  key.shadow.camera.top = 4;
  key.shadow.camera.bottom = -4;
  key.shadow.bias = -0.0004;
  scene.add(key);
  const fill = new THREE.DirectionalLight(0xdfe9ff, 0.85);
  fill.position.set(-5, 3, -4);
  scene.add(fill);

  // Invisible floor: it only catches the shadow, so the CSS gradient shows through.
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(24, 24), new THREE.ShadowMaterial({ opacity: 0.3 }));
  floor.rotation.x = -Math.PI / 2;
  floor.position.y = -0.074;
  floor.receiveShadow = true;
  scene.add(floor);

  const rng = seeded(name + category);
  const dish = build(category, rng);
  dish.traverse((obj) => {
    if (obj.isMesh) {
      obj.castShadow = true;
      obj.receiveShadow = true;
    }
  });
  scene.add(dish);

  // The photo behind the canvas is hidden only once a frame really rendered,
  // so a failed WebGL context never leaves an empty stage.
  renderer.render(scene, camera);
  stage.classList.add("is-ready");
  status.textContent = reduced ? "Drag to rotate." : "Drag to rotate · auto-spinning";

  const resize = () => {
    const w = stage.clientWidth || 1;
    const h = stage.clientHeight || 1;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h, false);
  };
  new ResizeObserver(resize).observe(stage);
  resize();

  let visible = true;
  new IntersectionObserver(([entry]) => { visible = entry.isIntersecting; }).observe(stage);

  renderer.setAnimationLoop(() => {
    if (!visible) return;
    controls.update();
    renderer.render(scene, camera);
  });
}

/* --- the dishes ---------------------------------------------------------- */

function build(category, rng) {
  const group = new THREE.Group();
  const palette = PALETTE[category] || PALETTE.Mains;

  if (category === "Drinks") {
    group.add(...glassware(palette, rng));
  } else if (category === "Soups") {
    group.add(...bowl(1.2), ...broth(palette, rng));
  } else if (category === "Desserts") {
    group.add(...bowl(1.05), ...scoops(palette, rng));
  } else {
    group.add(...plate());
    if (category === "Snacks") group.add(...rolls(palette, rng));
    else group.add(...riceDome(), ...mound(palette, rng));
  }
  return group;
}

const PALETTE = {
  Mains: { base: [0xb4552a, 0xc4703a, 0x8d3f22], garnish: 0x4f7d32, accent: 0xf4e7c9 },
  Soups: { base: [0xd9a24a, 0xc98d3c], garnish: 0x4f7d32, accent: 0xf3e3c4 },
  Snacks: { base: [0xc98a3f, 0xdca75a], garnish: 0x5d8b3a, accent: 0xf6eddc },
  Desserts: { base: [0xf0dcaa, 0xe8c27a], garnish: 0xef9f2f, accent: 0xfaf1e0 },
  Drinks: { base: [0x8a5a2b, 0xa9743c], garnish: 0xf0c14a, accent: 0xe9dcc4 },
};

function mat(color, extra = {}) {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.55, metalness: 0.02, ...extra });
}

function plate() {
  const g = new THREE.Group();
  const body = new THREE.Mesh(new THREE.CylinderGeometry(1.95, 1.82, 0.14, 72), mat(0xf7f3ec, { roughness: 0.35 }));
  body.position.y = 0;
  const rim = new THREE.Mesh(new THREE.TorusGeometry(1.95, 0.065, 16, 72), mat(0xffffff, { roughness: 0.3 }));
  rim.rotation.x = Math.PI / 2;
  rim.position.y = 0.07;
  const well = new THREE.Mesh(new THREE.CylinderGeometry(1.56, 1.56, 0.06, 64), mat(0xefe8dd, { roughness: 0.5 }));
  well.position.y = 0.08;
  g.add(body, rim, well);
  return [g];
}

function riceDome() {
  const geo = new THREE.SphereGeometry(0.82, 40, 22, 0, Math.PI * 2, 0, Math.PI / 2);
  const mesh = new THREE.Mesh(geo, mat(0xf1e7d3, { roughness: 0.98 }));
  mesh.position.set(-0.52, 0.11, 0.12);
  mesh.scale.set(1, 0.68, 1);
  return [mesh];
}

function mound(palette, rng) {
  const parts = [];
  for (let i = 0; i < 16; i += 1) {
    const color = pick(palette.base, rng);
    const piece = new THREE.Mesh(
      rng() > 0.45
        ? new THREE.DodecahedronGeometry(0.2 + rng() * 0.1, 0)
        : new THREE.BoxGeometry(0.34, 0.16, 0.24),
      mat(color, { roughness: 0.45 }),
    );
    const angle = i * 2.399 + rng() * 0.4;      // golden-angle scatter, no clumping
    const radius = 0.12 + Math.sqrt(i / 16) * 0.72;
    piece.position.set(Math.cos(angle) * radius + 0.42, 0.19 + rng() * 0.2, Math.sin(angle) * radius);
    piece.rotation.set(rng() * Math.PI, rng() * Math.PI, rng() * Math.PI);
    parts.push(piece);
  }
  parts.push(...sprigs(palette.garnish, rng, 3, 0.35));
  return parts;
}

function rolls(palette, rng) {
  const parts = [];
  for (let i = 0; i < 4; i += 1) {
    const roll = new THREE.Mesh(
      new THREE.CapsuleGeometry(0.26, 1.05, 8, 20),
      mat(pick(palette.base, rng), { roughness: 0.4 }),
    );
    roll.rotation.z = Math.PI / 2;
    roll.position.set(0.05, 0.38, -0.75 + i * 0.5);
    roll.rotation.y = 0.12;
    parts.push(roll);
  }
  parts.push(...sprigs(palette.garnish, rng, 4, 0.1));
  return parts;
}

function bowl(radius) {
  const points = [];
  points.push(new THREE.Vector2(0.001, 0));
  points.push(new THREE.Vector2(radius * 0.55, 0.02));
  points.push(new THREE.Vector2(radius * 0.95, 0.18));
  points.push(new THREE.Vector2(radius * 1.25, 0.55));
  points.push(new THREE.Vector2(radius * 1.35, 0.78));
  points.push(new THREE.Vector2(radius * 1.33, 0.82));
  points.push(new THREE.Vector2(radius * 1.18, 0.58));
  points.push(new THREE.Vector2(radius * 0.9, 0.28));
  points.push(new THREE.Vector2(radius * 0.5, 0.14));
  points.push(new THREE.Vector2(0.001, 0.12));
  const geo = new THREE.LatheGeometry(points, 64);
  const mesh = new THREE.Mesh(geo, mat(0xf6f2ea, { roughness: 0.3, side: THREE.DoubleSide }));
  mesh.position.y = 0.14;
  return [mesh];
}

function broth(palette, rng) {
  const parts = [];
  const surface = new THREE.Mesh(new THREE.CircleGeometry(1.02, 56), mat(pick(palette.base, rng), { roughness: 0.35 }));
  surface.rotation.x = -Math.PI / 2;
  surface.position.y = 0.66;
  parts.push(surface);
  for (let i = 0; i < 9; i += 1) {
    const strand = new THREE.Mesh(new THREE.TorusGeometry(0.12 + rng() * 0.1, 0.022, 8, 24), mat(0xf7f1e2, { roughness: 0.7 }));
    strand.rotation.x = -Math.PI / 2 + rng() * 0.4;
    strand.position.set((rng() - 0.5) * 1.3, 0.67, (rng() - 0.5) * 1.3);
    parts.push(strand);
  }
  parts.push(...sprigs(palette.garnish, rng, 6, 0.45, 0.68));
  return parts;
}

function scoops(palette, rng) {
  const parts = [];
  const spots = [[0, 0.55], [0.42, 0.2], [-0.38, 0.28], [0.06, -0.4]];
  spots.forEach(([x, z], i) => {
    const scoop = new THREE.Mesh(
      new THREE.SphereGeometry(0.34 - i * 0.02, 32, 24),
      mat(pick(palette.base, rng), { roughness: 0.75 }),
    );
    scoop.position.set(x, 0.62 + i * 0.05, z);
    scoop.scale.y = 0.85;
    parts.push(scoop);
  });
  for (let i = 0; i < 5; i += 1) {
    const slice = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.06, 0.16), mat(palette.garnish, { roughness: 0.5 }));
    slice.position.set(-0.55 + rng() * 0.35, 0.95 + i * 0.035, -0.1 + rng() * 0.3);
    slice.rotation.set(rng() * 0.3, rng() * Math.PI, 0.2);
    parts.push(slice);
  }
  return parts;
}

function glassware(palette, rng) {
  const parts = [];
  const profile = [
    new THREE.Vector2(0.001, 0),
    new THREE.Vector2(0.62, 0),
    new THREE.Vector2(0.66, 0.08),
    new THREE.Vector2(0.7, 1.55),
    new THREE.Vector2(0.74, 1.62),
  ];
  const glass = new THREE.Mesh(
    new THREE.LatheGeometry(profile, 48),
    new THREE.MeshPhysicalMaterial({
      color: 0xffffff, roughness: 0.08, metalness: 0, transparent: true,
      opacity: 0.32, side: THREE.DoubleSide,
    }),
  );
  parts.push(glass);

  const liquid = new THREE.Mesh(
    new THREE.CylinderGeometry(0.66, 0.6, 1.15, 40),
    mat(pick(palette.base, rng), { roughness: 0.25 }),
  );
  liquid.position.y = 0.62;
  parts.push(liquid);

  for (let i = 0; i < 4; i += 1) {
    const ice = new THREE.Mesh(new THREE.BoxGeometry(0.22, 0.22, 0.22), mat(0xffffff, { roughness: 0.1, transparent: true, opacity: 0.55 }));
    ice.position.set((rng() - 0.5) * 0.55, 0.75 + rng() * 0.5, (rng() - 0.5) * 0.55);
    ice.rotation.set(rng(), rng(), rng());
    parts.push(ice);
  }
  const straw = new THREE.Mesh(new THREE.CylinderGeometry(0.045, 0.045, 2.2, 16), mat(palette.garnish, { roughness: 0.4 }));
  straw.position.set(0.28, 1.15, 0.1);
  straw.rotation.z = -0.18;
  parts.push(straw);
  return parts;
}

function sprigs(color, rng, count, spread, y = 0.3) {
  const parts = [];
  for (let i = 0; i < count; i += 1) {
    const leaf = new THREE.Mesh(new THREE.SphereGeometry(0.07 + rng() * 0.03, 12, 10), mat(color, { roughness: 0.6 }));
    leaf.scale.set(1.6, 0.5, 1);
    leaf.position.set((rng() - 0.5) * spread * 2 + 0.2, y, (rng() - 0.5) * spread * 2);
    leaf.rotation.set(rng() * Math.PI, rng() * Math.PI, rng() * Math.PI);
    parts.push(leaf);
  }
  return parts;
}

/* --- helpers ------------------------------------------------------------- */

function pick(list, rng) {
  return list[Math.floor(rng() * list.length) % list.length];
}

/** Deterministic PRNG so a dish looks the same on every reload. */
function seeded(text) {
  let h = 2166136261;
  for (let i = 0; i < text.length; i += 1) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return () => {
    h += 0x6d2b79f5;
    let t = h;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Run last: PALETTE and the builders are `const`s, so starting before this line
// would hit the temporal dead zone.
if (host) start(host);

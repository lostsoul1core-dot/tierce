import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { VariantId } from '../data/watch';
import { Finish } from './finish';

const RAD = Math.PI / 180;
/** the same camera and pose as the rendered packshots, so photo and model overlap exactly */
const SHOT = { yaw: 24, elevation: 7, width: 80, focal: 125, aspect: 1300 / 1460, target: new THREE.Vector3(9, -2, 0) };
/** centre of the strap loop: the watch turns around it and never leaves the footprint of the photo */
const PIVOT = new THREE.Vector3(0, 0, -27);
const BALANCE = new THREE.Vector3(0, -7.4, 0);

/** The back of the case is almost flat. Normals averaged by the mesh simplifier make it look dented, so they are computed from its shape. */
function levelBack(source: THREE.BufferGeometry): THREE.BufferGeometry {
  const g = source.toNonIndexed(), p = g.getAttribute('position'), n = g.getAttribute('normal');
  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3(), slope = new THREE.Vector3();
  for (let i = 0; i < p.count; i += 3) {
    a.fromBufferAttribute(p, i); b.fromBufferAttribute(p, i + 1).sub(a); c.fromBufferAttribute(p, i + 2).sub(a);
    if (b.cross(c).normalize().z > -0.93) continue;
    for (let k = i; k < i + 3; k++) {
      const y = p.getY(k);
      slope.set(0, -0.02 * Math.max(0, Math.abs(y) - 12) * Math.sign(y), -1).normalize();
      n.setXYZ(k, slope.x, slope.y, slope.z);
    }
  }
  return g;
}

export class Viewer {
  private scene = new THREE.Scene();
  private camera = new THREE.PerspectiveCamera(10, 1, 5, 3000);
  private watch = new THREE.Group();
  private balance = new THREE.Group();
  private finish = new Finish();
  private home = PIVOT.clone().applyEuler(new THREE.Euler(0, -SHOT.yaw * RAD, 0));
  private yaw = SHOT.yaw; private pitch = 0;
  private velocity = 0; private running = false; private greeting = 0; private raf = 0; private time = 0;

  private constructor(private canvas: HTMLCanvasElement, private renderer: THREE.WebGLRenderer) {}

  static async create(canvas: HTMLCanvasElement, urls: { model: string; light: string }, id: VariantId): Promise<Viewer> {
    const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
    const viewer = new Viewer(canvas, renderer);
    await viewer.load(urls);
    viewer.setVariant(id);
    viewer.bind();
    return viewer;
  }

  private async load(urls: { model: string; light: string }): Promise<void> {
    const { renderer, scene, watch } = this;
    renderer.toneMapping = THREE.AgXToneMapping;
    renderer.toneMappingExposure = 1.08;
    this.canvas.style.filter = 'contrast(1.16) saturate(1.12)';
    const [light, gltf] = await Promise.all([new HDRLoader().loadAsync(urls.light), new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).loadAsync(urls.model)]);
    light.mapping = THREE.EquirectangularReflectionMapping;
    scene.environment = light;
    scene.environmentRotation.set(0, Math.PI / 2, 0);

    // undo quantisation, move everything to millimetres and merge by material: ~370 draw calls become ~40
    const still = new Map<string, THREE.BufferGeometry[]>(), beating = new Map<string, THREE.BufferGeometry[]>();
    gltf.scene.updateMatrixWorld(true);
    gltf.scene.traverse((node) => {
      if (!(node instanceof THREE.Mesh)) return;
      let geometry = new THREE.BufferGeometry();
      const source = node.geometry as THREE.BufferGeometry;
      for (const [name, size] of [['position', 3], ['normal', 3], ['color', 3]] as const) {
        const from = source.getAttribute(name), array = new Float32Array(source.getAttribute('position').count * size).fill(1);
        if (from) for (let i = 0; i < from.count; i++) { array[i * 3] = from.getX(i); array[i * 3 + 1] = from.getY(i); array[i * 3 + 2] = from.getZ(i); }
        geometry.setAttribute(name, new THREE.BufferAttribute(array, size));
      }
      geometry.setIndex(source.index ? Array.from(source.index.array) : null);
      geometry.applyMatrix4(node.matrixWorld);
      if ((node.material as THREE.Material).name === 'brS') geometry = levelBack(geometry);
      let part = ''; node.traverseAncestors((a) => { if (a.name.startsWith('G_')) part = a.name; });
      const bucket = part === 'G_balance' ? beating : still, key = (node.material as THREE.Material).name;
      bucket.set(key, [...(bucket.get(key) ?? []), geometry]);
    });
    const add = (bucket: Map<string, THREE.BufferGeometry[]>, parent: THREE.Group, shift?: THREE.Vector3): void => bucket.forEach((list, key) => {
      const merged = mergeGeometries(list), material = this.finish.materials[key];
      if (!merged || !material) return;
      if (shift) merged.translate(-shift.x, -shift.y, -shift.z);
      const mesh = new THREE.Mesh(merged, material);
      if (key.startsWith('glass')) mesh.renderOrder = 2;
      parent.add(mesh);
    });
    add(still, watch);
    this.balance.position.copy(BALANCE);
    add(beating, this.balance, BALANCE);
    watch.add(this.balance);
    scene.add(watch, this.shadow());
    this.resize();
    await renderer.compileAsync(scene, this.camera);
  }

  private shadow(): THREE.Mesh {
    const c = document.createElement('canvas'); c.width = c.height = 128;
    const x = c.getContext('2d') as CanvasRenderingContext2D, g = x.createRadialGradient(64, 64, 4, 64, 64, 62);
    g.addColorStop(0, 'rgba(20,18,16,.62)'); g.addColorStop(.45, 'rgba(20,18,16,.24)'); g.addColorStop(1, 'rgba(20,18,16,0)');
    x.fillStyle = g; x.fillRect(0, 0, 128, 128);
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(92, 92), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, toneMapped: false }));
    mesh.rotation.x = -Math.PI / 2; mesh.position.set(10, -33.6, -16);
    return mesh;
  }

  private resize(): void {
    const { clientWidth: w, clientHeight: h } = this.canvas;
    if (!w || !h) return;
    this.renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2, 2400 / w));
    this.renderer.setSize(w, h, false);
    const cam = this.camera, d = SHOT.width * SHOT.focal / 36, el = SHOT.elevation * RAD;
    cam.aspect = w / h;
    cam.fov = 2 * Math.atan(18 / SHOT.focal / SHOT.aspect) / RAD; // the canvas is wider than the photo, the scale stays the same
    cam.position.set(SHOT.target.x, SHOT.target.y + Math.sin(el) * d, Math.cos(el) * d);
    cam.lookAt(SHOT.target);
    cam.updateProjectionMatrix();
  }

  private bind(): void {
    const c = this.canvas;
    let last: { x: number; y: number } | null = null;
    c.setAttribute('role', 'img');
    c.setAttribute('aria-label', 'Живая 3D-модель часов. Поворачивайте перетаскиванием или стрелками клавиатуры');
    c.addEventListener('pointerdown', (e) => { last = { x: e.clientX, y: e.clientY }; this.velocity = 0; this.greeting = 0; c.setPointerCapture(e.pointerId); });
    c.addEventListener('pointermove', (e) => {
      if (!last) return;
      const k = 180 / (c.parentElement ?? c).clientWidth;
      this.velocity = (e.clientX - last.x) * k;
      this.yaw -= this.velocity;
      if (e.pointerType === 'mouse') this.pitch = Math.max(-38, Math.min(38, this.pitch - (e.clientY - last.y) * k * .6));
      last = { x: e.clientX, y: e.clientY };
    });
    const drop = (): void => { last = null; };
    c.addEventListener('pointerup', drop); c.addEventListener('pointercancel', drop);
    c.addEventListener('keydown', (e) => {
      const step = { ArrowLeft: [6, 0], ArrowRight: [-6, 0], ArrowUp: [0, 5], ArrowDown: [0, -5] }[e.key];
      if (!step) return;
      e.preventDefault();
      this.greeting = 0;
      this.yaw += step[0] as number; this.pitch = Math.max(-38, Math.min(38, this.pitch + (step[1] as number)));
    });
    new ResizeObserver(() => { this.resize(); if (this.running) this.draw(); }).observe(c);
    new IntersectionObserver(([entry]) => { if (this.running) { if (entry?.isIntersecting) this.loop(); else cancelAnimationFrame(this.raf); } }).observe(c);
  }

  private draw(): void {
    this.watch.rotation.set(this.pitch * RAD, -this.yaw * RAD, 0, 'XYZ');
    this.watch.position.copy(PIVOT).applyEuler(this.watch.rotation).negate().add(this.home);
    this.balance.rotation.z = Math.sin(this.time * Math.PI * 2 * 1.2) * 2.4;
    this.renderer.render(this.scene, this.camera);
  }

  private loop = (now = performance.now()): void => {
    cancelAnimationFrame(this.raf);
    this.time = now / 1000;
    this.yaw -= this.velocity; this.velocity *= .93;
    if (this.greeting) this.greet((now - this.greeting) / 1500);
    this.draw();
    this.raf = requestAnimationFrame(this.loop);
  };

  /** a slow first turn shows that this is no longer a photograph */
  private greet(t: number): void {
    const x = Math.min(1, Math.max(0, t));
    this.yaw = SHOT.yaw - 46 * x * x * x * (x * (6 * x - 15) + 10);
    if (x === 1) this.greeting = 0;
  }

  setVariant(id: VariantId): void { this.finish.apply(id); if (this.running) this.draw(); }

  start(): void { this.yaw = SHOT.yaw; this.pitch = 0; this.velocity = 0; this.running = true; this.greeting = matchMedia('(prefers-reduced-motion: reduce)').matches ? 0 : performance.now() + 250; this.resize(); this.loop(); }
  stop(): void { this.running = false; cancelAnimationFrame(this.raf); }
}

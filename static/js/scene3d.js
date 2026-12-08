/**
 * UrbanVerse Real-Time 3D Smart City & Generative AI Engine
 * Built with Three.js (Procedural Generation as Primary Architecture)
 * - Stylized Glass Skyscraper City Island with MeshPhysicalMaterial
 * - Rotating Wind Turbines with 3-blade rotors
 * - Elevated Monorail closed loop with CatmullRomCurve3 and animated train
 * - Floating central AI Chip with glowing neon rings and vertical sine-wave bobbing
 * - Floating teal/green particles and drifting low-poly clouds
 * - Six 3D-to-2D projected glass HTML labels connected by dynamic SVG bezier splines
 * - Mouse parallax camera tracking and viewport visibility pause for 60fps performance
 */

import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

export function init3DScene() {
  const canvas = document.getElementById('hero-3d-canvas');
  const stageWrapper = document.getElementById('hero-stage');
  const loader = document.getElementById('stage-loader');
  const fallback = document.getElementById('hero-fallback');
  const svgLines = document.getElementById('svg-lines');

  if (!canvas || !stageWrapper) return;

  // 1. Accessibility Check: prefers-reduced-motion
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReducedMotion) {
    if (loader) loader.classList.add('hidden');
    if (fallback) fallback.style.display = 'block';
    canvas.style.display = 'none';
    if (svgLines) svgLines.style.display = 'none';
    return;
  }

  // 2. Scene, Camera, Renderer Setup
  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(0xf8fafc, 0.016);

  const width = stageWrapper.clientWidth || 600;
  const height = stageWrapper.clientHeight || 580;

  const camera = new THREE.PerspectiveCamera(42, width / height, 0.1, 1000);
  camera.position.set(14, 18, 22);

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({
      canvas: canvas,
      alpha: true,
      antialias: true,
      powerPreference: 'high-performance',
    });
  } catch (err) {
    console.warn('WebGL context creation failed. Displaying fallback graphic.', err);
    if (loader) loader.classList.add('hidden');
    if (fallback) fallback.style.display = 'block';
    canvas.style.display = 'none';
    return;
  }

  renderer.setSize(width, height);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.15;

  // OrbitControls: Subtle user interaction, zoom disabled
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.05;
  controls.enableZoom = false; // Zoom strictly disabled per spec
  controls.enablePan = false;
  controls.maxPolarAngle = Math.PI / 2.15;
  controls.minPolarAngle = Math.PI / 4.5;
  controls.autoRotate = true;
  controls.autoRotateSpeed = 0.6;
  controls.target.set(0, 3.5, 0);

  // 3. Lighting Rig
  const ambientLight = new THREE.AmbientLight(0xffffff, 1.2);
  scene.add(ambientLight);

  const mainSun = new THREE.DirectionalLight(0xffffff, 2.0);
  mainSun.position.set(20, 35, 15);
  mainSun.castShadow = true;
  mainSun.shadow.mapSize.width = 1024;
  mainSun.shadow.mapSize.height = 1024;
  mainSun.shadow.camera.near = 5;
  mainSun.shadow.camera.far = 70;
  mainSun.shadow.camera.left = -18;
  mainSun.shadow.camera.right = 18;
  mainSun.shadow.camera.top = 18;
  mainSun.shadow.camera.bottom = -18;
  mainSun.shadow.bias = -0.0005;
  scene.add(mainSun);

  const accentLight = new THREE.DirectionalLight(0x14e0b4, 1.4);
  accentLight.position.set(-15, 15, -10);
  scene.add(accentLight);

  const groundFillLight = new THREE.DirectionalLight(0x84e03a, 0.7);
  groundFillLight.position.set(0, -10, 10);
  scene.add(groundFillLight);

  // 4. Procedural City Generation (Primary Architecture)
  const cityGroup = new THREE.Group();
  scene.add(cityGroup);

  // 4a. Island Terrain Base & Water Lake
  const islandGeo = new THREE.CylinderGeometry(13.5, 14.5, 1.2, 48);
  const islandMat = new THREE.MeshStandardMaterial({
    color: 0xedf8f1,
    roughness: 0.85,
    metalness: 0.1,
  });
  const islandMesh = new THREE.Mesh(islandGeo, islandMat);
  islandMesh.position.y = -0.6;
  islandMesh.receiveShadow = true;
  cityGroup.add(islandMesh);

  // Grid lines on Island
  const gridHelper = new THREE.GridHelper(26, 26, 0x16a34a, 0xd1fae5);
  gridHelper.position.y = 0.02;
  cityGroup.add(gridHelper);

  // Curved Lake in City
  const lakeShape = new THREE.Shape();
  lakeShape.moveTo(-4, -1);
  lakeShape.bezierCurveTo(-5, 3, -1, 5, 2, 4);
  lakeShape.bezierCurveTo(4, 3, 5, 0, 3, -3);
  lakeShape.bezierCurveTo(1, -5, -3, -4, -4, -1);
  const lakeGeo = new THREE.ShapeGeometry(lakeShape);
  const lakeMat = new THREE.MeshPhysicalMaterial({
    color: 0x0ea5e9,
    transmission: 0.6,
    opacity: 0.9,
    transparent: true,
    roughness: 0.1,
    metalness: 0.1,
  });
  const lakeMesh = new THREE.Mesh(lakeGeo, lakeMat);
  lakeMesh.rotation.x = -Math.PI / 2;
  lakeMesh.position.set(-3.5, 0.05, 3.5);
  cityGroup.add(lakeMesh);

  // 4b. Procedural Glass Skyscrapers
  const glassMaterials = [
    new THREE.MeshPhysicalMaterial({
      color: 0x0b2a5b,
      transmission: 0.45,
      opacity: 0.85,
      transparent: true,
      roughness: 0.15,
      metalness: 0.2,
      clearcoat: 1.0,
      clearcoatRoughness: 0.1,
    }),
    new THREE.MeshPhysicalMaterial({
      color: 0x16a34a,
      transmission: 0.5,
      opacity: 0.85,
      transparent: true,
      roughness: 0.15,
      metalness: 0.15,
      clearcoat: 1.0,
      clearcoatRoughness: 0.1,
    }),
    new THREE.MeshPhysicalMaterial({
      color: 0x14e0b4,
      transmission: 0.55,
      opacity: 0.85,
      transparent: true,
      roughness: 0.1,
      metalness: 0.3,
      clearcoat: 1.0,
    }),
    new THREE.MeshStandardMaterial({
      color: 0x1e293b,
      roughness: 0.3,
      metalness: 0.7,
    }),
  ];

  const windowGlowMat = new THREE.MeshBasicMaterial({ color: 0x84e03a });

  // Grid coordinates for skyscraper footprints (leaving center clear for AI chip)
  const buildingLayouts = [
    { x: -5, z: -5, w: 2.2, d: 2.2, h: 8.5, mat: 0 },
    { x: -2.5, z: -6, w: 1.8, d: 1.8, h: 6.2, mat: 1 },
    { x: -6, z: -2, w: 2.0, d: 2.4, h: 5.5, mat: 2 },
    { x: -5.5, z: 1.5, w: 1.9, d: 1.9, h: 4.8, mat: 3 },
    { x: 5, z: -5, w: 2.4, d: 2.0, h: 9.2, mat: 1 },
    { x: 6, z: -2, w: 1.8, d: 1.8, h: 7.0, mat: 0 },
    { x: 2.5, z: -6.5, w: 1.7, d: 1.7, h: 5.0, mat: 2 },
    { x: 5.5, z: 2.5, w: 2.2, d: 2.2, h: 6.4, mat: 3 },
    { x: 3.5, z: 5.5, w: 1.9, d: 1.9, h: 4.2, mat: 0 },
    { x: -2, z: 6.5, w: 2.1, d: 1.7, h: 4.0, mat: 1 },
    { x: -7, z: -6, w: 1.5, d: 1.5, h: 4.5, mat: 2 },
    { x: 7, z: -4.5, w: 1.6, d: 1.6, h: 5.5, mat: 0 },
  ];

  buildingLayouts.forEach(b => {
    const bldgGeo = new THREE.BoxGeometry(b.w, b.h, b.d);
    const bldgMesh = new THREE.Mesh(bldgGeo, glassMaterials[b.mat]);
    bldgMesh.position.set(b.x, b.h / 2, b.z);
    bldgMesh.castShadow = true;
    bldgMesh.receiveShadow = true;
    cityGroup.add(bldgMesh);

    // Glowing window bands
    const bandCount = Math.floor(b.h / 1.4);
    for (let k = 1; k < bandCount; k++) {
      const bandGeo = new THREE.BoxGeometry(b.w * 1.01, 0.12, b.d * 1.01);
      const bandMesh = new THREE.Mesh(bandGeo, windowGlowMat);
      bandMesh.position.set(b.x, k * 1.4, b.z);
      cityGroup.add(bandMesh);
    }

    // Modern architectural roof spire on select towers
    if (b.h > 6.5) {
      const spireGeo = new THREE.ConeGeometry(0.2, 1.8, 8);
      const spireMat = new THREE.MeshStandardMaterial({ color: 0x84e03a, metalness: 0.9, roughness: 0.1 });
      const spireMesh = new THREE.Mesh(spireGeo, spireMat);
      spireMesh.position.set(b.x, b.h + 0.9, b.z);
      cityGroup.add(spireMesh);
    }
  });

  // 4c. Eco Park Trees (Cones and Spheres)
  const treeTrunkMat = new THREE.MeshStandardMaterial({ color: 0x78350f, roughness: 0.9 });
  const treeFoliageMat1 = new THREE.MeshStandardMaterial({ color: 0x16a34a, roughness: 0.6 });
  const treeFoliageMat2 = new THREE.MeshStandardMaterial({ color: 0x84e03a, roughness: 0.6 });

  const treeLocations = [
    [-1.5, 2.5], [-2.2, 1.8], [-3.8, 1.0], [0.5, 4.5], [1.2, 3.2],
    [2.8, 2.2], [-5.5, -0.5], [4.5, -0.5], [0.8, -4.2], [-1.0, -4.0]
  ];

  treeLocations.forEach((pos, idx) => {
    const trunkGeo = new THREE.CylinderGeometry(0.08, 0.12, 0.6, 6);
    const trunk = new THREE.Mesh(trunkGeo, treeTrunkMat);
    trunk.position.set(pos[0], 0.3, pos[1]);
    cityGroup.add(trunk);

    const foliageMat = idx % 2 === 0 ? treeFoliageMat1 : treeFoliageMat2;
    if (idx % 3 === 0) {
      // Pine cone tree
      const coneGeo = new THREE.ConeGeometry(0.45, 1.1, 7);
      const cone = new THREE.Mesh(coneGeo, foliageMat);
      cone.position.set(pos[0], 0.9, pos[1]);
      cone.castShadow = true;
      cityGroup.add(cone);
    } else {
      // Rounded sphere canopy
      const sphereGeo = new THREE.SphereGeometry(0.42, 8, 8);
      const sphere = new THREE.Mesh(sphereGeo, foliageMat);
      sphere.position.set(pos[0], 0.8, pos[1]);
      sphere.castShadow = true;
      cityGroup.add(sphere);
    }
  });

  // 4d. Animated Wind Turbines (Rotor as separate rotating mesh)
  const turbineRotors = [];
  const turbinePositions = [
    { x: -9.5, z: 3.5, h: 4.5 },
    { x: -8.0, z: 6.5, h: 4.2 },
    { x: 9.0, z: -7.0, h: 4.8 }
  ];

  const turbineMat = new THREE.MeshStandardMaterial({ color: 0xffffff, metalness: 0.4, roughness: 0.3 });
  const rotorBladeMat = new THREE.MeshStandardMaterial({ color: 0x84e03a, metalness: 0.5, roughness: 0.2 });

  turbinePositions.forEach(tp => {
    // Mast
    const mastGeo = new THREE.CylinderGeometry(0.1, 0.22, tp.h, 12);
    const mast = new THREE.Mesh(mastGeo, turbineMat);
    mast.position.set(tp.x, tp.h / 2, tp.z);
    mast.castShadow = true;
    cityGroup.add(mast);

    // Nacelle hub
    const nacelleGeo = new THREE.BoxGeometry(0.35, 0.3, 0.6);
    const nacelle = new THREE.Mesh(nacelleGeo, turbineMat);
    nacelle.position.set(tp.x, tp.h, tp.z);
    cityGroup.add(nacelle);

    // 3-Blade Rotor Group (rotates on Z/X axis)
    const rotorGroup = new THREE.Group();
    rotorGroup.name = 'rotor';
    rotorGroup.position.set(tp.x, tp.h, tp.z + 0.32);

    for (let b = 0; b < 3; b++) {
      const angle = (b * Math.PI * 2) / 3;
      const bladeGeo = new THREE.BoxGeometry(0.1, 1.8, 0.04);
      bladeGeo.translate(0, 0.9, 0); // Rotate around base
      const blade = new THREE.Mesh(bladeGeo, rotorBladeMat);
      blade.rotation.z = angle;
      rotorGroup.add(blade);
    }
    cityGroup.add(rotorGroup);
    turbineRotors.push(rotorGroup);
  });

  // 4e. Elevated Monorail Track & Animated Train (CatmullRomCurve3 Loop)
  const curvePoints = [
    new THREE.Vector3(-8, 2.2, -6),
    new THREE.Vector3(-4, 2.2, -8),
    new THREE.Vector3(4, 2.2, -7.5),
    new THREE.Vector3(8, 2.2, -4),
    new THREE.Vector3(8.5, 2.2, 3),
    new THREE.Vector3(5, 2.2, 7.5),
    new THREE.Vector3(-3, 2.2, 8),
    new THREE.Vector3(-8.5, 2.2, 2),
  ];

  const monorailCurve = new THREE.CatmullRomCurve3(curvePoints, true, 'centripetal');

  // Track Tube
  const trackGeo = new THREE.TubeGeometry(monorailCurve, 120, 0.12, 8, true);
  const trackMat = new THREE.MeshStandardMaterial({ color: 0x0b2a5b, metalness: 0.8, roughness: 0.2 });
  const trackMesh = new THREE.Mesh(trackGeo, trackMat);
  cityGroup.add(trackMesh);

  // Elevated Pillars
  for (let p = 0; p < curvePoints.length; p++) {
    const pt = curvePoints[p];
    const pillarGeo = new THREE.CylinderGeometry(0.12, 0.16, pt.y, 8);
    const pillar = new THREE.Mesh(pillarGeo, trackMat);
    pillar.position.set(pt.x, pt.y / 2, pt.z);
    cityGroup.add(pillar);
  }

  // Aerodynamic Monorail Train (Separate mesh named "train")
  const trainGroup = new THREE.Group();
  trainGroup.name = 'train';

  // 3-Car Sleek Train
  for (let c = 0; c < 3; c++) {
    const carGeo = new THREE.BoxGeometry(0.48, 0.38, 1.1);
    const carMat = new THREE.MeshPhysicalMaterial({
      color: 0x16a34a,
      clearcoat: 1.0,
      metalness: 0.6,
      roughness: 0.2,
    });
    const car = new THREE.Mesh(carGeo, carMat);
    car.position.z = -c * 1.25;
    car.castShadow = true;

    // Glowing front/side window light
    const carWindowGeo = new THREE.BoxGeometry(0.5, 0.14, 0.9);
    const carWindow = new THREE.Mesh(carWindowGeo, windowGlowMat);
    carWindow.position.z = -c * 1.25;
    car.add(carWindow);

    trainGroup.add(car);
  }
  cityGroup.add(trainGroup);

  // 4f. Central Floating Generative AI Chip (Hero Focal Point)
  const aiChipGroup = new THREE.Group();
  aiChipGroup.name = 'ai-chip';
  aiChipGroup.position.set(0, 5.2, 0); // Elevated in center above the city
  scene.add(aiChipGroup);

  // Main Rounded Cube Chip
  const chipSize = 2.4;
  const chipGeo = new THREE.BoxGeometry(chipSize, 0.45, chipSize);
  const chipMat = new THREE.MeshStandardMaterial({
    color: 0x071a38,
    metalness: 0.85,
    roughness: 0.2,
  });
  const chipMesh = new THREE.Mesh(chipGeo, chipMat);
  chipMesh.castShadow = true;
  aiChipGroup.add(chipMesh);

  // Glowing Edge Trim
  const edgeGeo = new THREE.BoxGeometry(chipSize * 1.04, 0.15, chipSize * 1.04);
  const edgeMat = new THREE.MeshBasicMaterial({ color: 0x14e0b4 });
  const edgeMesh = new THREE.Mesh(edgeGeo, edgeMat);
  aiChipGroup.add(edgeMesh);

  // Top Silicon Core with glowing "AI" symbol
  const coreGeo = new THREE.CylinderGeometry(0.85, 0.85, 0.52, 24);
  const coreMat = new THREE.MeshStandardMaterial({
    color: 0x16a34a,
    emissive: 0x15803d,
    emissiveIntensity: 0.6,
    metalness: 0.6,
    roughness: 0.2,
  });
  const coreMesh = new THREE.Mesh(coreGeo, coreMat);
  aiChipGroup.add(coreMesh);

  // Pulsing Concentric Neon Orbit Rings
  const ringGeo1 = new THREE.TorusGeometry(2.3, 0.04, 16, 64);
  const ringMat1 = new THREE.MeshBasicMaterial({ color: 0x14e0b4, transparent: true, opacity: 0.8 });
  const ringMesh1 = new THREE.Mesh(ringGeo1, ringMat1);
  ringMesh1.rotation.x = Math.PI / 2.3;
  aiChipGroup.add(ringMesh1);

  const ringGeo2 = new THREE.TorusGeometry(3.0, 0.03, 16, 64);
  const ringMat2 = new THREE.MeshBasicMaterial({ color: 0x84e03a, transparent: true, opacity: 0.6 });
  const ringMesh2 = new THREE.Mesh(ringGeo2, ringMat2);
  ringMesh2.rotation.y = Math.PI / 3;
  aiChipGroup.add(ringMesh2);

  // 4g. Floating Ambient Teal/Green Particles
  const particleCount = 140;
  const particleGeo = new THREE.BufferGeometry();
  const particlePositions = new Float32Array(particleCount * 3);
  const particleColors = new Float32Array(particleCount * 3);

  for (let i = 0; i < particleCount; i++) {
    particlePositions[i * 3] = (Math.random() - 0.5) * 36;
    particlePositions[i * 3 + 1] = 1 + Math.random() * 18;
    particlePositions[i * 3 + 2] = (Math.random() - 0.5) * 36;

    // Green or teal
    const isTeal = Math.random() > 0.5;
    particleColors[i * 3] = isTeal ? 0.08 : 0.52;
    particleColors[i * 3 + 1] = isTeal ? 0.88 : 0.88;
    particleColors[i * 3 + 2] = isTeal ? 0.71 : 0.23;
  }

  particleGeo.setAttribute('position', new THREE.BufferAttribute(particlePositions, 3));
  particleGeo.setAttribute('color', new THREE.BufferAttribute(particleColors, 3));

  const particleMat = new THREE.PointsMaterial({
    size: 0.18,
    vertexColors: true,
    transparent: true,
    opacity: 0.85,
  });
  const particleSystem = new THREE.Points(particleGeo, particleMat);
  scene.add(particleSystem);

  // 4h. Drifting Low-Poly Geometric Clouds
  const cloudsGroup = new THREE.Group();
  scene.add(cloudsGroup);

  const cloudMat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    transparent: true,
    opacity: 0.75,
    roughness: 0.3,
  });

  const cloudConfigs = [
    { x: -14, y: 14, z: -10, scale: 1.4 },
    { x: 12, y: 16, z: 8, scale: 1.8 },
    { x: -8, y: 12, z: 12, scale: 1.2 },
    { x: 14, y: 13, z: -12, scale: 1.5 },
  ];

  cloudConfigs.forEach(cfg => {
    const cloudCluster = new THREE.Group();
    for (let c = 0; c < 4; c++) {
      const puffGeo = new THREE.DodecahedronGeometry(0.9 + Math.random() * 0.4, 1);
      const puff = new THREE.Mesh(puffGeo, cloudMat);
      puff.position.set((c - 1.5) * 0.9, Math.random() * 0.4, Math.random() * 0.6);
      cloudCluster.add(puff);
    }
    cloudCluster.position.set(cfg.x, cfg.y, cfg.z);
    cloudCluster.scale.setScalar(cfg.scale);
    cloudsGroup.add(cloudCluster);
  });

  // 5. Six 3D Anchor Points for Projected Glass HTML Labels
  // Positioned symmetrically around the elevated central AI chip and urban nodes
  const label3DAnchors = [
    new THREE.Vector3(-3.8, 6.4, -2.5), // 0: City Planning
    new THREE.Vector3(3.6, 6.2, -2.8),  // 1: Infrastructure
    new THREE.Vector3(-4.6, 4.8, 2.2),  // 2: Urban Analytics
    new THREE.Vector3(4.5, 4.9, 1.8),   // 3: Data Insights
    new THREE.Vector3(-2.8, 3.2, 4.2),  // 4: Sustainability
    new THREE.Vector3(2.6, 3.4, 4.4),   // 5: AI Recommendations
  ];

  const htmlLabels = [
    document.getElementById('label-0'),
    document.getElementById('label-1'),
    document.getElementById('label-2'),
    document.getElementById('label-3'),
    document.getElementById('label-4'),
    document.getElementById('label-5'),
  ];

  const svgLinePaths = [
    document.getElementById('line-0'),
    document.getElementById('line-1'),
    document.getElementById('line-2'),
    document.getElementById('line-3'),
    document.getElementById('line-4'),
    document.getElementById('line-5'),
  ];

  // Helper: Project 3D vector to 2D screen coordinate in stageWrapper
  const tempVec = new THREE.Vector3();
  const chipCenterVec = new THREE.Vector3();

  function projectToScreen(vec, targetX, targetY) {
    tempVec.copy(vec);
    tempVec.project(camera);

    const x = (tempVec.x * 0.5 + 0.5) * stageWrapper.clientWidth;
    const y = (-tempVec.y * 0.5 + 0.5) * stageWrapper.clientHeight;
    return { x, y, visible: tempVec.z < 1.0 };
  }

  // 6. Mouse Parallax Camera Tracking
  let mouseX = 0;
  let mouseY = 0;
  let targetCamOffsetX = 0;
  let targetCamOffsetY = 0;

  window.addEventListener('mousemove', (e) => {
    const normX = (e.clientX / window.innerWidth) * 2 - 1;
    const normY = (e.clientY / window.innerHeight) * 2 - 1;
    targetCamOffsetX = normX * 2.2;
    targetCamOffsetY = -normY * 1.6;
  }, { passive: true });

  // 7. Performance & Lifecycle Optimization: Pause when off-screen
  let isRenderingActive = true;
  let trainProgress = 0;

  const stageObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      isRenderingActive = entry.isIntersecting && !document.hidden;
    });
  }, { threshold: 0.05 });

  stageObserver.observe(stageWrapper);

  document.addEventListener('visibilitychange', () => {
    isRenderingActive = !document.hidden;
  });

  // Handle Resize
  function onWindowResize() {
    if (!stageWrapper || !renderer || !camera) return;
    const w = stageWrapper.clientWidth;
    const h = stageWrapper.clientHeight;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setSize(w, h);
  }
  window.addEventListener('resize', onWindowResize, { passive: true });

  // Dismiss loader
  setTimeout(() => {
    if (loader) loader.classList.add('hidden');
  }, 400);

  // 8. Main Render Loop (Target 60 FPS)
  const clock = new THREE.Clock();

  function animate() {
    requestAnimationFrame(animate);

    if (!isRenderingActive) return;

    const delta = clock.getDelta();
    const elapsedTime = clock.getElapsedTime();

    // 8a. Rotate Wind Turbines
    for (let t = 0; t < turbineRotors.length; t++) {
      turbineRotors[t].rotation.z += delta * 2.8;
    }

    // 8b. Animate Monorail Train along Curve
    trainProgress = (trainProgress + delta * 0.06) % 1.0;
    const trainPos = monorailCurve.getPointAt(trainProgress);
    const trainTangent = monorailCurve.getTangentAt(trainProgress);
    trainGroup.position.copy(trainPos);
    // Align train orientation along path
    const lookTarget = trainPos.clone().add(trainTangent);
    trainGroup.lookAt(lookTarget);

    // 8c. Central AI Chip: Vertical Bobbing & Rotation
    aiChipGroup.position.y = 5.2 + Math.sin(elapsedTime * 2.0) * 0.22;
    aiChipGroup.rotation.y += delta * 0.45;

    ringMesh1.rotation.z += delta * 0.6;
    ringMesh2.rotation.x += delta * 0.5;

    // 8d. Drifting Clouds
    for (let c = 0; c < cloudsGroup.children.length; c++) {
      const cloud = cloudsGroup.children[c];
      cloud.position.x += delta * 0.35;
      if (cloud.position.x > 22) cloud.position.x = -22;
    }

    // 8e. Particles Gentle Oscillation
    particleSystem.rotation.y = elapsedTime * 0.03;

    // 8f. Smooth Mouse Parallax Camera Drift
    camera.position.x += (14 + targetCamOffsetX - camera.position.x) * 0.04;
    camera.position.y += (18 + targetCamOffsetY - camera.position.y) * 0.04;

    controls.update();
    renderer.render(scene, camera);

    // 8g. Project 3D-to-2D Glass Labels & Render SVG Splines
    chipCenterVec.copy(aiChipGroup.position);
    const chipScreen = projectToScreen(chipCenterVec);

    for (let i = 0; i < 6; i++) {
      const anchor = label3DAnchors[i];
      // Add subtle harmonic float to anchors
      const floatingAnchor = anchor.clone();
      floatingAnchor.y += Math.sin(elapsedTime * 2.5 + i * 1.05) * 0.12;

      const screenPos = projectToScreen(floatingAnchor);
      const label = htmlLabels[i];
      const spline = svgLinePaths[i];

      if (label) {
        if (screenPos.visible && screenPos.x > -50 && screenPos.x < stageWrapper.clientWidth + 50) {
          label.style.left = `${screenPos.x.toFixed(1)}px`;
          label.style.top = `${screenPos.y.toFixed(1)}px`;
          label.style.opacity = '1';
        } else {
          label.style.opacity = '0';
        }
      }

      // Draw curved spline from central chip to label anchor
      if (spline && chipScreen.visible && screenPos.visible) {
        const midX = (chipScreen.x + screenPos.x) / 2;
        const midY = (chipScreen.y + screenPos.y) / 2 - 20; // Slight upward arch
        spline.setAttribute('d', `M ${chipScreen.x.toFixed(1)} ${chipScreen.y.toFixed(1)} Q ${midX.toFixed(1)} ${midY.toFixed(1)} ${screenPos.x.toFixed(1)} ${screenPos.y.toFixed(1)}`);
        spline.style.opacity = '1';
      } else if (spline) {
        spline.style.opacity = '0';
      }
    }
  }

  animate();
}


/**
 * UrbanVerse - Realistic Falling Autumn Leaves Animation Engine
 * High-performance HTML5 Canvas physics simulation:
 * - Four botanical leaf species (Oak, Maple, Elm, Beech)
 * - Authentic dry autumn color spectrum (golden yellow, orange, rustic brown, dark amber)
 * - 3D tumbling (cosine scale flip), natural aerodynamic wind sway, and planar rotation
 * - Seamless recycling (object pooling), responsive density, and zero DOM overhead
 * - Fully non-intrusive (pointer-events: none, transparent canvas, behind content)
 */

(function () {
  'use strict';

  // 1. Accessibility Check
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReducedMotion) {
    return; // Respect reduced motion preferences
  }

  // 2. Setup or Acquire Canvas
  let canvas = document.getElementById('falling-leaves-canvas');
  if (!canvas) {
    canvas = document.createElement('canvas');
    canvas.id = 'falling-leaves-canvas';
    canvas.setAttribute('aria-hidden', 'true');
    // Prepend as very first child in body so it rests at the lowest stacking order
    document.body.insertBefore(canvas, document.body.firstChild);
  }

  const ctx = canvas.getContext('2d');
  if (!ctx) return;

  let width = (canvas.width = window.innerWidth);
  let height = (canvas.height = window.innerHeight);

  // 3. Dry Autumn Leaf Palettes
  // Each palette defines: main body gradient, underside shade for 3D flip, and central vein tint
  const LEAF_PALETTES = [
    // Golden Yellow
    {
      type: 'golden',
      topGrad: ['#F59E0B', '#D97706'],
      underGrad: ['#B45309', '#92400E'],
      vein: '#78350F',
    },
    // Warm Autumn Orange
    {
      type: 'orange',
      topGrad: ['#F97316', '#EA580C'],
      underGrad: ['#C2410C', '#9A3412'],
      vein: '#7C2D12',
    },
    // Rustic Brown / Chestnut
    {
      type: 'brown',
      topGrad: ['#854D0E', '#713F12'],
      underGrad: ['#59310D', '#452309'],
      vein: '#3E1F07',
    },
    // Dark Amber / Russet
    {
      type: 'dark-amber',
      topGrad: ['#991B1B', '#7C2D12'],
      underGrad: ['#691B1B', '#541C0F'],
      vein: '#450A0A',
    },
    // Rich Ochre
    {
      type: 'ochre',
      topGrad: ['#EAB308', '#CA8A04'],
      underGrad: ['#A16207', '#854D0E'],
      vein: '#593208',
    },
  ];

  const LEAF_TYPES = ['oak', 'maple', 'elm', 'beech'];

  // 4. Responsive Leaf Population
  function getOptimalLeafCount() {
    if (window.innerWidth < 768) return 28;
    if (window.innerWidth < 1200) return 48;
    return 68;
  }

  // 5. Leaf Instance Constructor / Recycler
  function createLeaf(isInitial = false) {
    const palette = LEAF_PALETTES[Math.floor(Math.random() * LEAF_PALETTES.length)];
    const shapeType = LEAF_TYPES[Math.floor(Math.random() * LEAF_TYPES.length)];
    // Delicate, authentic dry autumn leaves (9px - 18px)
    const size = 9 + Math.random() * 9;

    return {
      x: Math.random() * width,
      // On initial load, spread leaves across the full viewport so they are immediately visible falling
      y: isInitial ? Math.random() * height - 20 : -20 - Math.random() * 70,
      size: size,
      palette: palette,
      shape: shapeType,

      // Vertical falling physics (fluid, natural falling pace)
      vy: 1.3 + Math.random() * 1.6,

      // Aerodynamic horizontal flutter & wind swaying
      swayAmplitude: 1.4 + Math.random() * 2.2,
      swaySpeed: 0.016 + Math.random() * 0.022,
      swayPhase: Math.random() * Math.PI * 2,

      // 2D Rotation (spinning in falling plane)
      rotation: Math.random() * Math.PI * 2,
      rotationSpeed: (Math.random() - 0.5) * 0.024,

      // 3D Tumbling (flipping around lateral axis)
      flipAngle: Math.random() * Math.PI * 2,
      flipSpeed: 0.022 + Math.random() * 0.032,

      // Individual base opacity
      baseOpacity: 0.65 + Math.random() * 0.3,
    };
  }

  // 6. Path Drawing Functions for Botanical Varieties
  function drawOakLeaf(c, s) {
    c.beginPath();
    c.moveTo(0, -s);
    // Left lobed margin
    c.bezierCurveTo(-s * 0.45, -s * 0.75, -s * 0.65, -s * 0.45, -s * 0.35, -s * 0.25);
    c.bezierCurveTo(-s * 0.75, -s * 0.15, -s * 0.75, s * 0.2, -s * 0.35, s * 0.35);
    c.bezierCurveTo(-s * 0.65, s * 0.55, -s * 0.4, s * 0.85, 0, s);
    // Right lobed margin
    c.bezierCurveTo(s * 0.4, s * 0.85, s * 0.65, s * 0.55, s * 0.35, s * 0.35);
    c.bezierCurveTo(s * 0.75, s * 0.2, s * 0.75, -s * 0.15, s * 0.35, -s * 0.25);
    c.bezierCurveTo(s * 0.65, -s * 0.45, s * 0.45, -s * 0.75, 0, -s);
    c.closePath();
  }

  function drawMapleLeaf(c, s) {
    c.beginPath();
    c.moveTo(0, -s);
    c.lineTo(-s * 0.2, -s * 0.5);
    c.lineTo(-s * 0.45, -s * 0.65);
    c.lineTo(-s * 0.3, -s * 0.3);
    c.lineTo(-s * 0.8, -s * 0.1);
    c.lineTo(-s * 0.5, s * 0.15);
    c.lineTo(-s * 0.65, s * 0.45);
    c.lineTo(-s * 0.2, s * 0.45);
    c.lineTo(0, s);
    c.lineTo(s * 0.2, s * 0.45);
    c.lineTo(s * 0.65, s * 0.45);
    c.lineTo(s * 0.5, s * 0.15);
    c.lineTo(s * 0.8, -s * 0.1);
    c.lineTo(s * 0.3, -s * 0.3);
    c.lineTo(s * 0.45, -s * 0.65);
    c.lineTo(s * 0.2, -s * 0.5);
    c.closePath();
  }

  function drawElmLeaf(c, s) {
    c.beginPath();
    c.moveTo(0, -s);
    c.bezierCurveTo(-s * 0.6, -s * 0.4, -s * 0.65, s * 0.4, 0, s);
    c.bezierCurveTo(s * 0.65, s * 0.4, s * 0.6, -s * 0.4, 0, -s);
    c.closePath();
  }

  function drawBeechLeaf(c, s) {
    c.beginPath();
    c.moveTo(0, -s * 1.1);
    c.bezierCurveTo(-s * 0.4, -s * 0.3, -s * 0.25, s * 0.5, 0, s * 0.95);
    c.bezierCurveTo(s * 0.25, s * 0.5, s * 0.4, -s * 0.3, 0, -s * 1.1);
    c.closePath();
  }

  // Draw Central Stem & Secondary Ribs
  function drawLeafVeins(c, s, veinColor) {
    c.beginPath();
    c.moveTo(0, -s * 0.85);
    c.lineTo(0, s * 1.1); // Stem extends slightly past leaf base
    c.strokeStyle = veinColor;
    c.lineWidth = Math.max(0.6, s * 0.04);
    c.stroke();

    // Subtle angled ribs
    const ribCount = 3;
    const step = (s * 1.3) / (ribCount + 1);
    c.lineWidth = Math.max(0.4, s * 0.025);
    c.beginPath();
    for (let i = 1; i <= ribCount; i++) {
      const yRib = -s * 0.6 + i * step;
      const xLen = s * 0.28 * (1 - Math.abs(yRib) / s);
      c.moveTo(0, yRib);
      c.lineTo(-xLen, yRib - s * 0.1);
      c.moveTo(0, yRib);
      c.lineTo(xLen, yRib - s * 0.1);
    }
    c.stroke();
  }

  // 7. Initialize Falling Leaves Population
  const leafCount = getOptimalLeafCount();
  const leaves = [];
  for (let i = 0; i < leafCount; i++) {
    leaves.push(createLeaf(true));
  }

  // 8. Global Environmental Wind Oscillation
  let windTime = 0;
  let animationFrameId = null;
  let isRunning = true;

  // 9. Main Animation Loop
  function render(timestamp) {
    if (!isRunning) return;

    ctx.clearRect(0, 0, width, height);

    windTime += 0.01;
    // Ambient natural breeze drifting gently back and forth
    const ambientWind = Math.sin(windTime * 0.7) * 0.85 + Math.cos(windTime * 0.35) * 0.45;

    // Render Continuously Falling Leaves
    for (let i = 0; i < leaves.length; i++) {
      const leaf = leaves[i];

      // Update Physics: Every leaf is actively moving and falling
      leaf.y += leaf.vy;
      leaf.swayPhase += leaf.swaySpeed;
      leaf.x += Math.sin(leaf.swayPhase) * leaf.swayAmplitude + ambientWind;
      leaf.rotation += leaf.rotationSpeed;
      leaf.flipAngle += leaf.flipSpeed;

      // 3D Flip Scale factor: ranges between -1 and +1
      const flipScale = Math.cos(leaf.flipAngle);
      const isUnderside = flipScale < 0;

      // Recycle leaf when it falls beyond screen bottom or lateral bounds (never gets stuck)
      if (leaf.y > height + 25 || leaf.x < -60 || leaf.x > width + 60) {
        Object.assign(leaf, createLeaf(false));
      }

      // Draw Falling Leaf on Canvas
      ctx.save();
      ctx.translate(leaf.x, leaf.y);
      ctx.rotate(leaf.rotation);
      ctx.scale(flipScale, 1);
      ctx.globalAlpha = leaf.baseOpacity;

      // Shading Gradient
      const gradColors = isUnderside ? leaf.palette.underGrad : leaf.palette.topGrad;
      const gradient = ctx.createLinearGradient(0, -leaf.size, 0, leaf.size);
      gradient.addColorStop(0, gradColors[0]);
      gradient.addColorStop(1, gradColors[1]);

      ctx.fillStyle = gradient;

      // Draw Selected Leaf Shape
      if (leaf.shape === 'oak') {
        drawOakLeaf(ctx, leaf.size);
      } else if (leaf.shape === 'maple') {
        drawMapleLeaf(ctx, leaf.size);
      } else if (leaf.shape === 'beech') {
        drawBeechLeaf(ctx, leaf.size);
      } else {
        drawElmLeaf(ctx, leaf.size);
      }

      ctx.fill();

      // Draw Spine & Ribs
      drawLeafVeins(ctx, leaf.size, leaf.palette.vein);

      ctx.restore();
    }

    animationFrameId = requestAnimationFrame(render);
  }

  // 10. Start Animation
  animationFrameId = requestAnimationFrame(render);

  // 11. Responsive Resize Handler
  function handleResize() {
    width = canvas.width = window.innerWidth;
    height = canvas.height = window.innerHeight;

    // Adjust population dynamically
    const targetCount = getOptimalLeafCount();
    while (leaves.length < targetCount) {
      leaves.push(createLeaf(false));
    }
    while (leaves.length > targetCount) {
      leaves.pop();
    }
  }

  window.addEventListener('resize', handleResize, { passive: true });

  // 12. Visibility Management (Pause on hidden tab)
  document.addEventListener('visibilitychange', () => {
    if (document.hidden) {
      isRunning = false;
      if (animationFrameId) cancelAnimationFrame(animationFrameId);
    } else {
      isRunning = true;
      animationFrameId = requestAnimationFrame(render);
    }
  });
})();


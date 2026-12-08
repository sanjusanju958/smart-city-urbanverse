/**
 * UrbanVerse Vanilla 3D Tilt Engine
 * Implements smooth perspective(1000px) mouse tilt, 3D layer depth, and moving glare highlight.
 * Zero external libraries.
 */

export function init3DTilt() {
  const cards = document.querySelectorAll('[data-tilt]');
  if (!cards.length) return;

  const MAX_TILT = 12; // Maximum tilt rotation angle in degrees
  const PERSPECTIVE = 1000; // Perspective depth in pixels

  cards.forEach(card => {
    const glare = card.querySelector('.card-glare');

    let isHovering = false;
    let targetRotateX = 0;
    let targetRotateY = 0;
    let currentRotateX = 0;
    let currentRotateY = 0;
    let animFrame = null;

    function updateCardTransform() {
      if (!isHovering) {
        // Smoothly interpolate back to zero
        currentRotateX += (0 - currentRotateX) * 0.12;
        currentRotateY += (0 - currentRotateY) * 0.12;

        if (Math.abs(currentRotateX) < 0.05 && Math.abs(currentRotateY) < 0.05) {
          currentRotateX = 0;
          currentRotateY = 0;
          card.style.transform = `perspective(${PERSPECTIVE}px) rotateX(0deg) rotateY(0deg) scale3d(1, 1, 1)`;
          if (glare) glare.style.opacity = '0';
          cancelAnimationFrame(animFrame);
          return;
        }
      } else {
        // Interpolate toward target mouse angle
        currentRotateX += (targetRotateX - currentRotateX) * 0.18;
        currentRotateY += (targetRotateY - currentRotateY) * 0.18;
      }

      card.style.transform = `perspective(${PERSPECTIVE}px) rotateX(${currentRotateX.toFixed(2)}deg) rotateY(${currentRotateY.toFixed(2)}deg) scale3d(1.02, 1.02, 1.02)`;

      animFrame = requestAnimationFrame(updateCardTransform);
    }

    card.addEventListener('mouseenter', () => {
      isHovering = true;
      if (glare) glare.style.opacity = '1';
      cancelAnimationFrame(animFrame);
      animFrame = requestAnimationFrame(updateCardTransform);
    });

    card.addEventListener('mousemove', (e) => {
      const rect = card.getBoundingClientRect();
      const clientX = e.clientX - rect.left;
      const clientY = e.clientY - rect.top;

      const normX = (clientX / rect.width) * 2 - 1; // -1 to +1
      const normY = (clientY / rect.height) * 2 - 1; // -1 to +1

      targetRotateY = normX * MAX_TILT;
      targetRotateX = -normY * MAX_TILT;

      // Update Glare Position
      if (glare) {
        const glareX = (clientX / rect.width) * 100;
        const glareY = (clientY / rect.height) * 100;
        glare.style.background = `radial-gradient(circle at ${glareX}% ${glareY}%, rgba(255, 255, 255, 0.45) 0%, rgba(255, 255, 255, 0) 65%)`;
      }
    });

    card.addEventListener('mouseleave', () => {
      isHovering = false;
      targetRotateX = 0;
      targetRotateY = 0;
    });
  });
}


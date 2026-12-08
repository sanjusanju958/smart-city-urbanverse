/**
 * UrbanVerse Numeric Count-Up Engine
 * Smoothly animates numbers on viewport intersection with cubic ease-out.
 */

export function initCountUp() {
  const statElements = document.querySelectorAll('.stat-counter[data-target]');
  if (!statElements.length) return;

  const observerOptions = {
    threshold: 0.35,
    rootMargin: '0px 0px -50px 0px'
  };

  const observer = new IntersectionObserver((entries, obs) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        animateStatCounter(entry.target);
        obs.unobserve(entry.target);
      }
    });
  }, observerOptions);

  statElements.forEach(el => observer.observe(el));
}

function animateStatCounter(element) {
  const target = parseInt(element.getAttribute('data-target'), 10) || 0;
  const duration = 1800; // milliseconds
  const startTime = performance.now();

  function step(currentTime) {
    const elapsed = currentTime - startTime;
    const progress = Math.min(elapsed / duration, 1);

    // Cubic Ease-Out
    const easeProgress = 1 - Math.pow(1 - progress, 3);
    const currentValue = Math.floor(easeProgress * target);

    element.textContent = currentValue.toLocaleString();

    if (progress < 1) {
      requestAnimationFrame(step);
    } else {
      element.textContent = target.toLocaleString();
    }
  }

  requestAnimationFrame(step);
}


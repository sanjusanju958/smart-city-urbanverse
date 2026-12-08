/**
 * UrbanVerse GSAP & ScrollTrigger Animation Engine
 * Handles word-by-word hero reveals, entrance timelines, and scroll-driven parallax.
 */

export function initGSAPAnimations() {
  if (typeof gsap === 'undefined') {
    console.warn('GSAP library not detected. Falling back to default CSS states.');
    // Fallback: reveal words immediately
    document.querySelectorAll('.hero-word').forEach(w => {
      w.style.opacity = '1';
      w.style.transform = 'none';
    });
    return;
  }

  // Register ScrollTrigger if available
  if (typeof ScrollTrigger !== 'undefined') {
    gsap.registerPlugin(ScrollTrigger);
  }

  // Respect reduced motion preference
  const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (prefersReducedMotion) {
    document.querySelectorAll('.hero-word').forEach(w => {
      w.style.opacity = '1';
      w.style.transform = 'none';
    });
    return;
  }

  // Guard: only initialize landing page hero animations if hero elements exist
  if (!document.querySelector('#hero-stage') && !document.querySelector('.hero-word') && !document.querySelector('.hero-badge-pill')) {
    return;
  }

  // 1. Initial Page Load Entrance Timeline
  const tl = gsap.timeline({ defaults: { ease: 'power3.out' } });

  tl.from('.site-navbar', {
    y: -40,
    opacity: 0,
    duration: 0.7,
  })
  .from('.hero-badge-pill', {
    y: 15,
    opacity: 0,
    duration: 0.5,
  }, '-=0.4')
  .to('.hero-word', {
    opacity: 1,
    y: 0,
    duration: 0.6,
    stagger: 0.05,
  }, '-=0.3')
  .from('.hero-paragraph', {
    y: 20,
    opacity: 0,
    duration: 0.6,
  }, '-=0.3')
  .from('.hero-btn-group', {
    y: 20,
    opacity: 0,
    duration: 0.5,
  }, '-=0.4')
  .from('#hero-stage', {
    scale: 0.95,
    opacity: 0,
    duration: 0.8,
  }, '-=0.6');

  // 2. ScrollTrigger Scroll-Driven Animations
  if (typeof ScrollTrigger !== 'undefined') {
    // Stats Bar Card Reveal
    gsap.from('.stats-card', {
      scrollTrigger: {
        trigger: '.stats-bar-wrapper',
        start: 'top 85%',
        toggleActions: 'play none none none',
      },
      y: 35,
      opacity: 0,
      duration: 0.8,
      ease: 'power2.out',
    });

    // Workspaces Section Cards Stagger
    gsap.from('.workspace-card-wrapper', {
      scrollTrigger: {
        trigger: '.workspaces-grid',
        start: 'top 80%',
        toggleActions: 'play none none none',
      },
      y: 45,
      opacity: 0,
      duration: 0.75,
      stagger: 0.14,
      ease: 'power3.out',
    });

    // Feature Columns Reveal
    gsap.from('.feature-col', {
      scrollTrigger: {
        trigger: '.features-grid',
        start: 'top 80%',
        toggleActions: 'play none none none',
      },
      y: 30,
      opacity: 0,
      duration: 0.6,
      stagger: 0.1,
      ease: 'power2.out',
    });

    // CTA Banner Skyline Parallax
    gsap.to('#cta-skyline', {
      scrollTrigger: {
        trigger: '#cta-banner',
        start: 'top bottom',
        end: 'bottom top',
        scrub: 1.2,
      },
      y: -40,
      ease: 'none',
    });
  }
}


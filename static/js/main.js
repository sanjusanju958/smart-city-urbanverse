/**
 * UrbanVerse - Main ES Module Entrypoint
 * Coordinates 3D procedural scene, GSAP animations, vanilla 3D card tilt,
 * viewport count-up counters, sticky navbar, mobile drawer, and scroll-spy.
 */

import { init3DScene } from './scene3d.js';
import { init3DTilt } from './tilt.js';
import { initCountUp } from './countup.js';
import { initGSAPAnimations } from './animations.js';

function initApp() {
  // 1. Initialize Lucide Icons
  if (window.lucide && typeof window.lucide.createIcons === 'function') {
    window.lucide.createIcons();
  }

  // 2. Initialize GSAP Entrance & Scroll Animations
  try {
    initGSAPAnimations();
  } catch (err) {
    console.warn('GSAP Animation initialization failed:', err);
  }

  // 3. Initialize 3D Procedural Smart City Scene
  try {
    init3DScene();
  } catch (err) {
    console.warn('3D Scene initialization failed:', err);
  }

  // 4. Initialize Vanilla 3D Card Perspective Tilt
  try {
    init3DTilt();
  } catch (err) {
    console.warn('3D Tilt initialization failed:', err);
  }

  // 5. Initialize Viewport Count-Up Counters
  try {
    initCountUp();
  } catch (err) {
    console.warn('Count-Up initialization failed:', err);
  }

  // 6. Sticky Navbar State Handler
  const navbar = document.getElementById('site-navbar');
  if (navbar) {
    const handleScroll = () => {
      if (window.scrollY > 20) {
        navbar.classList.add('scrolled');
      } else {
        navbar.classList.remove('scrolled');
      }
    };
    window.addEventListener('scroll', handleScroll, { passive: true });
    handleScroll(); // Initial check
  }

  // 7. Mobile Drawer Navigation Controller
  const drawerToggle = document.getElementById('drawer-toggle');
  const drawerClose = document.getElementById('drawer-close');
  const mobileDrawer = document.getElementById('mobile-drawer');
  const drawerBackdrop = document.getElementById('drawer-backdrop');

  function openDrawer() {
    if (mobileDrawer && drawerBackdrop) {
      mobileDrawer.classList.add('open');
      drawerBackdrop.classList.add('active');
      document.body.style.overflow = 'hidden';
      if (drawerToggle) drawerToggle.setAttribute('aria-expanded', 'true');
    }
  }

  function closeDrawer() {
    if (mobileDrawer && drawerBackdrop) {
      mobileDrawer.classList.remove('open');
      drawerBackdrop.classList.remove('active');
      document.body.style.overflow = '';
      if (drawerToggle) drawerToggle.setAttribute('aria-expanded', 'false');
    }
  }

  if (drawerToggle) drawerToggle.addEventListener('click', openDrawer);
  if (drawerClose) drawerClose.addEventListener('click', closeDrawer);
  if (drawerBackdrop) drawerBackdrop.addEventListener('click', closeDrawer);

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && mobileDrawer && mobileDrawer.classList.contains('open')) {
      closeDrawer();
    }
  });

  // 8. Smooth Scrolling for Internal Anchor Links
  const internalLinks = document.querySelectorAll('a[href^="#"]');
  internalLinks.forEach((link) => {
    link.addEventListener('click', (e) => {
      const targetId = link.getAttribute('href');
      if (targetId && targetId !== '#') {
        const targetElement = document.querySelector(targetId);
        if (targetElement) {
          e.preventDefault();
          closeDrawer();
          
          const navbarHeight = navbar ? navbar.offsetHeight : 0;
          const elementPosition = targetElement.getBoundingClientRect().top + window.scrollY;
          const offsetPosition = elementPosition - navbarHeight;

          window.scrollTo({
            top: offsetPosition,
            behavior: 'smooth'
          });

          if (history.pushState) {
            history.pushState(null, null, targetId);
          }
        }
      }
    });
  });

  // 9. Active Scroll-Spy with IntersectionObserver
  const sectionIds = ['home', 'about', 'workspaces', 'features', 'technology'];
  const sections = sectionIds
    .map((id) => document.getElementById(id))
    .filter((el) => el !== null);

  if (sections.length > 0 && 'IntersectionObserver' in window) {
    const desktopLinks = document.querySelectorAll('.nav-menu .nav-link');
    const drawerLinks = document.querySelectorAll('.drawer-menu .drawer-link');

    const updateActiveNav = (currentId) => {
      desktopLinks.forEach((link) => {
        if (link.getAttribute('href') === `#${currentId}`) {
          link.classList.add('active');
        } else {
          link.classList.remove('active');
        }
      });

      drawerLinks.forEach((link) => {
        if (link.getAttribute('href') === `#${currentId}`) {
          link.classList.add('active');
        } else {
          link.classList.remove('active');
        }
      });
    };

    const spyObserver = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            updateActiveNav(entry.target.id);
          }
        });
      },
      {
        rootMargin: '-30% 0px -50% 0px',
        threshold: 0.1,
      }
    );

    sections.forEach((sec) => spyObserver.observe(sec));
  }
}

// Start application when DOM is ready
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', initApp);
} else {
  initApp();
}

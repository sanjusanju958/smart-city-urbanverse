/**
 * UrbanVerse - Full-Screen Logout Loading -> 3D Logo Landing Sequence
 * Vanilla JS + GSAP 3.12 (GPU-accelerated, responsive, accessible)
 */

(function () {
    'use strict';

    document.addEventListener('DOMContentLoaded', initLoginIntro);

    function initLoginIntro() {
        const container = document.getElementById('login-intro-container');
        if (!container) return;

        const loader = document.getElementById('logout-fullscreen-loader');
        const loginCard = document.getElementById('login-glass-card');
        const isFullIntro = container.getAttribute('data-play-full') === 'true' && loader !== null;
        const isReducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

        // Clean up URL query param so refresh will not replay full animation
        if (window.history && window.history.replaceState) {
            const url = new URL(window.location.href);
            if (url.searchParams.has('logged_out')) {
                url.searchParams.delete('logged_out');
                window.history.replaceState({}, document.title, url.pathname + (url.search ? url.search : ''));
            }
        }

        // Initialize background particles on canvases
        initCanvasParticles('particles-bg-canvas');
        if (isFullIntro) {
            initCanvasParticles('loader-particles-canvas');
        }

        // 1. Accessibility: reduced motion skip
        if (isReducedMotion) {
            skipToFinalState(loader, loginCard);
            focusEmailInput();
            return;
        }

        // 2. Fallback if GSAP is not available
        if (!window.gsap) {
            console.warn('[UrbanVerse] GSAP library unavailable; applying fallback layout.');
            skipToFinalState(loader, loginCard);
            focusEmailInput();
            return;
        }

        // Run the appropriate animation sequence
        if (isFullIntro) {
            runFullScreenLogoutSequence(loader, loginCard);
        } else {
            runInstantCardAppearance(loader, loginCard);
        }

        // Setup demo accounts 1-click fill
        setupDemoPillClicks();

        // Setup global logout link transitions
        setupLogoutTransitions();
    }

    /**
     * Full-screen 3D Logo Landing Sequence (~2.4s)
     * Plays full screen loading screen on logout, then lands directly into login page.
     */
    function runFullScreenLogoutSequence(loader, loginCard) {
        if (!loader || !loginCard) return;

        const logoWrapper = document.getElementById('logo-3d-wrapper');
        const emblemLayer = document.getElementById('logo-layer-emblem');
        const wordmarkLayer = document.getElementById('logo-layer-wordmark');
        const taglineLayer = document.getElementById('logo-layer-tagline');
        const shadow = document.getElementById('landing-shadow');
        const ripple = document.getElementById('landing-ripple');
        const progressBar = document.getElementById('loader-progress-bar');
        const statusTitle = document.getElementById('loader-status-title');
        const statusSubtitle = document.getElementById('loader-status-subtitle');

        // Initial DOM display states
        loader.style.display = 'flex';
        loader.style.opacity = '1';
        gsap.set(loginCard, { opacity: 0, scale: 0.94, y: 16 });
        gsap.set(shadow, { opacity: 0, scale: 0.1 });
        gsap.set(ripple, { opacity: 0, scale: 0.1 });

        // Initial 3D logo in distant space: translateZ -1500px, scale 0.2, rotateY 180deg, rotateX 25deg
        gsap.set(logoWrapper, {
            transformPerspective: 1200,
            transformOrigin: '50% 50%',
            z: -1500,
            scale: 0.22,
            opacity: 0,
            rotationY: 180,
            rotationX: 25,
            y: -50,
        });

        gsap.set(wordmarkLayer, { opacity: 0, y: 18 });
        gsap.set(taglineLayer, { opacity: 0, y: 10 });
        if (progressBar) progressBar.style.width = '0%';

        const tl = gsap.timeline({
            defaults: { ease: 'power2.out' },
            onComplete: () => {
                // Smoothly fade out full-screen loader and reveal login card
                transitionToLoginCard(loader, loginCard);
            }
        });

        window.loginIntroTimeline = tl;
        window.urbanverseIntro = {
            timeline: tl,
            skip: () => skipToFinalState(loader, loginCard),
            focusEmail: focusEmailInput
        };

        // 1. Logo approaches from deep space with 3D spin (0.0s -> 1.3s)
        tl.to(logoWrapper, {
            opacity: 1,
            duration: 0.45,
            ease: 'power1.in'
        }, 0)
        .to(logoWrapper, {
            z: 0,
            scale: 1,
            rotationY: 0,
            rotationX: 0,
            y: 0,
            duration: 1.3,
            ease: 'back.out(1.4)'
        }, 0)
        // Shadow expands as logo approaches ground
        .to(shadow, {
            opacity: 0.45,
            scale: 1,
            duration: 0.75,
            ease: 'power2.out'
        }, 0.65)
        // Progress bar fills in sync with loading
        .to(progressBar, {
            width: '100%',
            duration: 1.9,
            ease: 'power1.inOut'
        }, 0);

        // 2. Logo lands in center: soft squash and settle (1.28s -> 1.6s)
        tl.to(logoWrapper, {
            scaleY: 0.94,
            scaleX: 1.05,
            y: 6,
            duration: 0.14,
            ease: 'power1.in'
        }, 1.28)
        .to(logoWrapper, {
            scaleY: 1.02,
            scaleX: 0.98,
            y: -3,
            duration: 0.16,
            ease: 'power1.out'
        }, 1.42)
        .to(logoWrapper, {
            scaleY: 1,
            scaleX: 1,
            y: 0,
            duration: 0.20,
            ease: 'power2.out'
        }, 1.58);

        // 3. Ground Ripple & Sparks Burst at moment of impact (1.30s)
        tl.call(() => {
            triggerSparksBurst();
        }, null, 1.30);

        tl.fromTo(ripple, {
            scale: 0.2,
            opacity: 0.95
        }, {
            scale: 2.3,
            opacity: 0,
            duration: 0.75,
            ease: 'power1.out'
        }, 1.30);

        // 4. Logo layers animate: wordmark slides up, tagline reveals
        tl.to(wordmarkLayer, {
            opacity: 1,
            y: 0,
            duration: 0.45,
            ease: 'back.out(1.2)'
        }, 1.45)
        .to(taglineLayer, {
            opacity: 1,
            y: 0,
            duration: 0.40,
            ease: 'power2.out'
        }, 1.65);

        // 5. Update status text just before landing into login
        tl.call(() => {
            if (statusSubtitle) {
                statusSubtitle.textContent = 'Welcome back! Ready to sign in...';
                statusSubtitle.style.color = '#10B981';
            }
        }, null, 1.85);

        // Settle pause before transition
        tl.to({}, { duration: 0.45 });
    }

    /**
     * Seamless transition from full-screen loader to centered login card
     */
    function transitionToLoginCard(loader, loginCard) {
        if (!loader || !loginCard) return;

        // Fade out loader with a soft scale
        gsap.to(loader, {
            opacity: 0,
            scale: 1.04,
            duration: 0.45,
            ease: 'power2.inOut',
            onComplete: () => {
                loader.style.display = 'none';
                loader.style.pointerEvents = 'none';
            }
        });

        // Fade in and settle login card
        gsap.to(loginCard, {
            opacity: 1,
            scale: 1,
            y: 0,
            duration: 0.5,
            ease: 'back.out(1.2)',
            onComplete: () => {
                focusEmailInput();
            }
        });
    }

    /**
     * Instant card appearance for normal visits and page refreshes
     */
    function runInstantCardAppearance(loader, loginCard) {
        if (loader) {
            loader.style.display = 'none';
            loader.style.pointerEvents = 'none';
        }
        if (loginCard) {
            gsap.set(loginCard, { opacity: 1, scale: 1, y: 0 });
        }
        focusEmailInput();
    }

    /**
     * Radial sparks burst upon logo landing
     */
    function triggerSparksBurst() {
        const container = document.getElementById('landing-sparks');
        if (!container) return;
        container.innerHTML = '';

        const sparkColors = ['#10B981', '#14B8A6', '#0284C7', '#F59E0B', '#34D399'];
        const count = window.innerWidth <= 480 ? 8 : 16;

        for (let i = 0; i < count; i++) {
            const spark = document.createElement('div');
            spark.className = 'spark-particle';
            const color = sparkColors[Math.floor(Math.random() * sparkColors.length)];
            const size = Math.random() * 4 + 3;
            spark.style.backgroundColor = color;
            spark.style.width = `${size}px`;
            spark.style.height = `${size}px`;
            container.appendChild(spark);

            const angle = (i / count) * Math.PI * 2 + (Math.random() * 0.4 - 0.2);
            const distance = Math.random() * 55 + 40;
            const targetX = Math.cos(angle) * distance;
            const targetY = Math.sin(angle) * (distance * 0.55);

            gsap.fromTo(spark, {
                x: 0,
                y: 0,
                scale: 1,
                opacity: 1
            }, {
                x: targetX,
                y: targetY,
                scale: 0.2,
                opacity: 0,
                duration: 0.55 + Math.random() * 0.2,
                ease: 'power2.out',
                onComplete: () => spark.remove()
            });
        }
    }

    /**
     * Immediate state for reduced motion or non-GSAP fallback
     */
    function skipToFinalState(loader, loginCard) {
        if (loader) {
            loader.style.display = 'none';
            loader.style.pointerEvents = 'none';
        }
        if (loginCard) {
            loginCard.style.opacity = '1';
            loginCard.style.transform = 'none';
        }
    }

    /**
     * Auto-focus email field
     */
    function focusEmailInput() {
        const emailInput = document.getElementById('id_email') ||
            document.querySelector('input[type="email"]') ||
            document.querySelector('input[name="username_or_email"]');
        if (emailInput) {
            setTimeout(() => {
                emailInput.focus();
            }, 60);
        }
    }

    /**
     * 1-Click Demo Accounts Fill
     */
    function setupDemoPillClicks() {
        const pills = document.querySelectorAll('.btn-demo-pill');
        const emailInput = document.getElementById('id_email') || document.querySelector('input[name="email"]') || document.querySelector('input[name="username_or_email"]');
        const passInput = document.getElementById('id_password') || document.querySelector('input[type="password"]');

        pills.forEach(pill => {
            pill.addEventListener('click', () => {
                const email = pill.getAttribute('data-email');
                const pass = pill.getAttribute('data-pass');
                if (emailInput && email) {
                    emailInput.value = email;
                    emailInput.dispatchEvent(new Event('input', { bubbles: true }));
                }
                if (passInput && pass) {
                    passInput.value = pass;
                    passInput.dispatchEvent(new Event('input', { bubbles: true }));
                }

                // Visual feedback pulse on the pill
                if (window.gsap) {
                    gsap.fromTo(pill, { scale: 0.94 }, { scale: 1, duration: 0.25, ease: 'back.out(2)' });
                }
            });
        });
    }

    /**
     * Faint floating green/teal background particles on target canvas
     */
    function initCanvasParticles(canvasId) {
        const canvas = document.getElementById(canvasId);
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        if (!ctx) return;

        let width = canvas.width = window.innerWidth;
        let height = canvas.height = window.innerHeight;

        window.addEventListener('resize', () => {
            width = canvas.width = window.innerWidth;
            height = canvas.height = window.innerHeight;
        });

        const colors = [
            'rgba(16, 185, 129, 0.28)', // Mint
            'rgba(20, 224, 180, 0.25)', // Teal
            'rgba(2, 132, 199, 0.20)',  // Sky
            'rgba(245, 158, 11, 0.18)'  // Amber leaf spark
        ];

        const particleCount = width <= 480 ? 14 : 28;
        const particles = [];

        for (let i = 0; i < particleCount; i++) {
            particles.push({
                x: Math.random() * width,
                y: Math.random() * height,
                radius: Math.random() * 3 + 1.5,
                color: colors[Math.floor(Math.random() * colors.length)],
                vx: (Math.random() - 0.5) * 0.45,
                vy: -Math.random() * 0.55 - 0.2, // Gentle upward drift
                alpha: Math.random() * 0.7 + 0.3,
                pulseSpeed: Math.random() * 0.02 + 0.01
            });
        }

        let animationFrameId;
        function renderParticles() {
            ctx.clearRect(0, 0, width, height);

            particles.forEach(p => {
                p.x += p.vx;
                p.y += p.vy;
                p.alpha += Math.sin(Date.now() * p.pulseSpeed * 0.001) * 0.01;

                if (p.y < -10) p.y = height + 10;
                if (p.x < -10) p.x = width + 10;
                if (p.x > width + 10) p.x = -10;

                ctx.beginPath();
                ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
                ctx.fillStyle = p.color;
                ctx.fill();
            });

            animationFrameId = requestAnimationFrame(renderParticles);
        }

        renderParticles();
    }

    /**
     * Global Logout Link Transition Overlay
     */
    function setupLogoutTransitions() {
        const logoutLinks = document.querySelectorAll('a[href*="logout"], a[href*="signout"]');
        if (!logoutLinks.length) return;

        logoutLinks.forEach(link => {
            link.addEventListener('click', function (e) {
                // If it's standard navigation, allow default but trigger quick visual transition
                const href = this.getAttribute('href');
                if (!href || href === '#' || href.startsWith('javascript:')) return;

                e.preventDefault();
                let overlay = document.querySelector('.logout-transition-overlay');
                if (!overlay) {
                    overlay = document.createElement('div');
                    overlay.className = 'logout-transition-overlay';
                    overlay.innerHTML = '<img src="/static/assets/logo-full.webp" class="logout-logo-shrink" alt="UrbanVerse">';
                    document.body.appendChild(overlay);
                }

                requestAnimationFrame(() => {
                    overlay.classList.add('active');
                    setTimeout(() => {
                        window.location.href = href;
                    }, 280);
                });
            });
        });
    }

})();

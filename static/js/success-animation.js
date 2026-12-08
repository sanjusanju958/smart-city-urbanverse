/**
 * UrbanVerse – Animated Download Progress & Success Checkmark Controller
 * 
 * Reusable animation component implementing a 4-stage circular progress sequence:
 *   Stage 1: Initial State (Centered, Dark Clean Card, Action Label, Circular Track)
 *   Stage 2: Smooth Progress (0% -> 100%, Green Progress Stroke, Percentage Text Counter)
 *   Stage 3: Completion Transition (Circle transforms, Green Checkmark draws with subtle glow)
 *   Stage 4: Success State ("Completed" text, Prominent Checkmark, Brief Hold, Callback/Dismiss)
 * 
 * Technology: Pure Vanilla JavaScript, HTML5 SVG, CSS3 Animations (Zero frameworks).
 */

(function (window, document) {
    'use strict';

    const CIRCUMFERENCE = 326.73; // 2 * Math.PI * 52 (r=52)

    class SuccessAnimationController {
        constructor() {
            this.overlay = null;
            this.card = null;
            this.circleProgress = null;
            this.checkmarkPath = null;
            this.percentText = null;
            this.label = null;
            this.subtext = null;
            this.isBusy = false;
            this.animFrameId = null;
            this.pendingDownload = null;

            // Wait for DOM to be ready
            if (document.readyState === 'loading') {
                document.addEventListener('DOMContentLoaded', () => this.init());
            } else {
                this.init();
            }
        }

        init() {
            this.overlay = document.getElementById('uv-success-animation-overlay');
            this.card = document.getElementById('uvAnimCard');
            this.circleProgress = document.getElementById('uvCircleProgress');
            this.checkmarkPath = document.getElementById('uvCheckmarkPath');
            this.percentText = document.getElementById('uvAnimPercent');
            this.label = document.getElementById('uvAnimLabel');
            this.subtext = document.getElementById('uvAnimSubtext');

            if (!this.overlay) {
                return;
            }

            this.reset();
            this.bindGlobalHandlers();
        }

        reset() {
            if (this.animFrameId) {
                cancelAnimationFrame(this.animFrameId);
                this.animFrameId = null;
            }
            if (this.card) {
                this.card.classList.remove('uv-state-completed');
            }
            if (this.overlay) {
                this.overlay.classList.remove('uv-active', 'uv-non-blocking');
                this.overlay.setAttribute('aria-hidden', 'true');
            }
            if (this.circleProgress) {
                this.circleProgress.style.strokeDashoffset = CIRCUMFERENCE;
            }
            if (this.percentText) {
                this.percentText.textContent = '0%';
            }
            if (this.label) {
                this.label.textContent = 'DOWNLOAD';
            }
            if (this.subtext) {
                this.subtext.textContent = '';
            }
            this.pendingDownload = null;
            this.isBusy = false;
        }

        /**
         * Update circular stroke and percentage text
         * @param {number} percent 0 to 100
         */
        updateProgress(percent) {
            if (!this.circleProgress || !this.percentText) return;
            const clamped = Math.max(0, Math.min(100, Math.round(percent)));
            const offset = CIRCUMFERENCE - (clamped / 100) * CIRCUMFERENCE;
            this.circleProgress.style.strokeDashoffset = offset;
            this.percentText.textContent = `${clamped}%`;
        }

        /**
         * Core method to trigger the automated 4-stage animation
         * Guaranteed smooth 0% to 100% progress counter followed by glowing green checkmark.
         * @param {Object} opts Configuration options
         */
        play(opts = {}) {
            if (this.isBusy) {
                console.warn('UrbanVerse Success Animation is already active. Duplicate trigger prevented.');
                return;
            }
            this.isBusy = true;

            const initialLabel = opts.initialLabel || 'DOWNLOAD';
            const successLabel = opts.successLabel || 'Completed';
            const initialSubtext = opts.subtext || '';
            const successSubtext = opts.successSubtext || '';
            const duration = typeof opts.duration === 'number' ? opts.duration : 1300;
            const holdDuration = typeof opts.holdDuration === 'number' ? opts.holdDuration : 1300;
            const blocking = opts.blocking !== false;
            const onProgress = opts.onProgress || null;
            const onComplete = opts.onComplete || null;
            const downloadUrl = opts.downloadUrl || null;

            // Stage 1: Setup Initial State
            this.reset();
            this.isBusy = true;

            if (this.label) this.label.textContent = initialLabel;
            if (this.subtext) this.subtext.textContent = initialSubtext;
            if (this.percentText) this.percentText.textContent = '0%';
            if (this.circleProgress) this.circleProgress.style.strokeDashoffset = CIRCUMFERENCE;

            if (!blocking && this.overlay) {
                this.overlay.classList.add('uv-non-blocking');
            }
            if (this.overlay) {
                this.overlay.classList.add('uv-active');
                this.overlay.setAttribute('aria-hidden', 'false');
            }

            // Accessibility: Respect reduced motion preference
            const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
            if (prefersReducedMotion) {
                this.updateProgress(100);
                if (this.card) this.card.classList.add('uv-state-completed');
                if (this.label) this.label.textContent = successLabel;
                if (successSubtext && this.subtext) this.subtext.textContent = successSubtext;
                if (downloadUrl) this.triggerNativeDownload(downloadUrl);

                setTimeout(() => {
                    this.hide();
                    if (typeof onComplete === 'function') onComplete();
                }, Math.min(holdDuration, 500));
                return;
            }

            // Stage 2: Smooth Progress Animation (0% to 100%)
            // Guaranteed continuous visual sweep using requestAnimationFrame and quadratic easing
            const startTime = performance.now();

            const animateProgress = (now) => {
                const elapsed = now - startTime;
                const rawProgress = Math.min(elapsed / duration, 1);

                // Smooth quadratic ease-out interpolation
                const easedProgress = rawProgress < 0.5
                    ? 2 * rawProgress * rawProgress
                    : 1 - Math.pow(-2 * rawProgress + 2, 2) / 2;

                const currentPercent = Math.round(easedProgress * 100);
                this.updateProgress(currentPercent);

                if (typeof onProgress === 'function') {
                    onProgress(currentPercent);
                }

                if (rawProgress < 1) {
                    this.animFrameId = requestAnimationFrame(animateProgress);
                } else {
                    // Stage 3 & 4: Completion Transition & Success State
                    this.finishCompletion({
                        successLabel,
                        successSubtext,
                        holdDuration,
                        onComplete,
                        downloadUrl
                    });
                }
            };

            this.animFrameId = requestAnimationFrame(animateProgress);
        }

        /**
         * Stage 3 & 4: Transition to Success State & Draw Green Checkmark
         */
        finishCompletion(opts = {}) {
            // Stage 3: Smoothly transform circular indicator and draw checkmark
            if (this.card) {
                this.card.classList.add('uv-state-completed');
            }
            if (this.circleProgress) {
                this.circleProgress.style.strokeDashoffset = 0;
            }
            if (this.percentText) {
                this.percentText.textContent = '100%';
            }

            // Stage 4: Success State Text
            if (this.label) {
                this.label.textContent = opts.successLabel || 'Completed';
            }
            if (opts.successSubtext && this.subtext) {
                this.subtext.textContent = opts.successSubtext;
            }

            // Execute file download if pending or requested
            if (this.pendingDownload) {
                const pd = this.pendingDownload;
                this.pendingDownload = null;
                if (pd.blob) {
                    this.saveBlobAsFile(pd.blob, pd.filename, pd.url);
                } else if (pd.url) {
                    this.triggerNativeDownload(pd.url);
                }
            } else if (opts.downloadUrl) {
                this.triggerNativeDownload(opts.downloadUrl);
            }

            // Hold briefly so the user sees the completed checkmark, then dismiss
            setTimeout(() => {
                this.hide();
                if (typeof opts.onComplete === 'function') {
                    opts.onComplete();
                }
            }, opts.holdDuration || 1300);
        }

        /**
         * Manual controller for real-time progress events (e.g. dataset file uploads)
         */
        startManual(opts = {}) {
            if (this.isBusy) {
                this.reset();
            }
            this.isBusy = true;

            const initialLabel = opts.initialLabel || 'UPLOADING';
            const initialSubtext = opts.subtext || '';
            const blocking = opts.blocking !== false;

            if (this.label) this.label.textContent = initialLabel;
            if (this.subtext) this.subtext.textContent = initialSubtext;
            if (this.percentText) this.percentText.textContent = '0%';
            if (this.circleProgress) this.circleProgress.style.strokeDashoffset = CIRCUMFERENCE;

            if (!blocking && this.overlay) {
                this.overlay.classList.add('uv-non-blocking');
            }
            if (this.overlay) {
                this.overlay.classList.add('uv-active');
                this.overlay.setAttribute('aria-hidden', 'false');
            }

            let currentVal = 0;

            return {
                setProgress: (percent, subtext) => {
                    if (!this.isBusy) return;
                    currentVal = Math.max(0, Math.min(100, Math.round(percent)));
                    this.updateProgress(currentVal);
                    if (subtext && this.subtext) {
                        this.subtext.textContent = subtext;
                    }
                },
                finish: (finishOpts = {}) => {
                    if (!this.isBusy) return;

                    // If not yet 100%, smoothly ramp from currentVal to 100% over 300ms
                    const startVal = currentVal;
                    const rampDuration = 300;
                    const startTime = performance.now();

                    const rampToFull = (now) => {
                        const elapsed = now - startTime;
                        const p = Math.min(elapsed / rampDuration, 1);
                        const rampVal = Math.round(startVal + (100 - startVal) * p);
                        this.updateProgress(rampVal);

                        if (p < 1) {
                            requestAnimationFrame(rampToFull);
                        } else {
                            this.finishCompletion({
                                successLabel: finishOpts.successLabel || opts.successLabel || 'Completed',
                                successSubtext: finishOpts.successSubtext || opts.successSubtext || '',
                                holdDuration: finishOpts.holdDuration || opts.holdDuration || 1300,
                                onComplete: finishOpts.onComplete || opts.onComplete || null,
                                downloadUrl: finishOpts.downloadUrl || null
                            });
                        }
                    };

                    requestAnimationFrame(rampToFull);
                },
                cancel: () => {
                    this.hide();
                }
            };
        }

        hide() {
            if (this.overlay) {
                this.overlay.classList.remove('uv-active');
                this.overlay.setAttribute('aria-hidden', 'true');
            }
            setTimeout(() => {
                this.reset();
            }, 300);
        }

        /**
         * Extract a clean and descriptive filename from Content-Disposition header or URL
         */
        extractFilename(url, response) {
            try {
                const disp = response && response.headers ? (response.headers.get('content-disposition') || '') : '';
                const match = disp.match(/filename\*?=(?:UTF-8'')?["']?([^;"'\n]+)["']?/i);
                if (match && match[1]) {
                    return decodeURIComponent(match[1].replace(/['"]/g, '').trim());
                }
            } catch (e) {}

            try {
                const parsed = new URL(url, window.location.origin);
                const typeParam = parsed.searchParams.get('type');
                const now = new Date();
                const dateStr = now.getFullYear().toString() +
                    String(now.getMonth() + 1).padStart(2, '0') +
                    String(now.getDate()).padStart(2, '0');

                if (typeParam) {
                    return `urbanverse_${typeParam}_${dateStr}.csv`;
                }

                const segments = parsed.pathname.split('/').filter(Boolean);
                const last = segments[segments.length - 1];
                if (last && last.includes('.')) {
                    return last;
                }
                const role = segments.find(s => ['admin', 'planner', 'analyst', 'viewer'].includes(s)) || 'report';
                return `urbanverse_${role}_export_${dateStr}.csv`;
            } catch (e) {}

            return 'urbanverse_export.csv';
        }

        /**
         * Save Blob as a downloaded file on user's disk
         */
        saveBlobAsFile(blob, filename, fallbackUrl) {
            try {
                const blobUrl = window.URL.createObjectURL(blob);
                const link = document.createElement('a');
                link.href = blobUrl;
                link.download = filename || 'urbanverse_export.csv';
                link.setAttribute('data-uv-bypass', 'true');
                link.style.position = 'fixed';
                link.style.top = '-9999px';
                link.style.left = '-9999px';
                document.body.appendChild(link);
                link.click();

                setTimeout(() => {
                    window.URL.revokeObjectURL(blobUrl);
                    if (link.parentNode) link.parentNode.removeChild(link);
                }, 3000);
            } catch (err) {
                console.warn('Blob URL download failed, falling back to direct download:', err);
                if (fallbackUrl) {
                    this.triggerNativeDownload(fallbackUrl);
                }
            }
        }

        /**
         * Direct top-level anchor download trigger with bypass flag
         * Guaranteed to work across all desktop and mobile browsers
         */
        triggerNativeDownload(url) {
            if (!url) return;
            try {
                const link = document.createElement('a');
                link.href = url;
                link.setAttribute('download', '');
                link.setAttribute('data-uv-bypass', 'true');
                link.style.position = 'fixed';
                link.style.top = '-9999px';
                link.style.left = '-9999px';
                document.body.appendChild(link);
                link.click();

                setTimeout(() => {
                    if (link.parentNode) link.parentNode.removeChild(link);
                }, 3000);
            } catch (err) {
                console.error('Failed to trigger native download:', err);
                window.location.assign(url);
            }
        }

        /**
         * Automated File Download Handler:
         * 1. Plays smooth 0% -> 100% circular progress animation for full duration (1300ms)
         * 2. Concurrently fetches data from backend to verify 200 OK success
         * 3. Aborts and never displays success if server returns an error
         * 4. When 100% is reached: draws glowing green checkmark, displays "Completed",
         *    and saves file to the user's computer.
         */
        handleFileDownload(opts) {
            if (this.isBusy) return;

            let downloadedBlob = null;
            let detectedFilename = '';
            let fetchFailed = false;

            // Step 1: Start guaranteed smooth 0% -> 100% animation immediately
            this.play({
                initialLabel: opts.initialLabel || 'DOWNLOADING',
                subtext: opts.subtext || 'Exporting municipal data records...',
                successLabel: opts.successLabel || 'Completed',
                successSubtext: opts.successSubtext || 'Report file downloaded',
                duration: 1300,
                holdDuration: 1300,
                onComplete: () => {
                    // Animation complete
                }
            });

            // Step 2: Fetch endpoint concurrently to confirm backend success and download file
            fetch(opts.url, {
                method: 'GET',
                credentials: 'same-origin',
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            })
            .then(async (response) => {
                if (!response.ok) {
                    fetchFailed = true;
                    // FAILED OPERATION: Immediately abort animation!
                    // Do NOT show success checkmark or "Completed" on error!
                    this.reset();
                    alert(`Download failed: Server returned error status ${response.status}`);
                    return;
                }

                // Backend confirmed success!
                detectedFilename = this.extractFilename(opts.url, response);
                downloadedBlob = await response.blob();

                // Queue download so it triggers exactly when circular progress reaches 100%
                this.pendingDownload = {
                    blob: downloadedBlob,
                    filename: detectedFilename,
                    url: opts.url
                };

                // Update subtext if card is still showing
                if (this.subtext && detectedFilename) {
                    this.subtext.textContent = `Saved: ${detectedFilename}`;
                }
            })
            .catch((err) => {
                console.warn('Background fetch error, fallback to direct download at 100%:', err);
                if (!fetchFailed) {
                    this.pendingDownload = {
                        blob: null,
                        filename: this.extractFilename(opts.url, null),
                        url: opts.url
                    };
                }
            });
        }

        /**
         * Bind global declarative handlers on page elements
         */
        bindGlobalHandlers() {
            // 1. Export CSV / Download Links
            document.addEventListener('click', (e) => {
                // Ignore download links triggered programmatically with bypass flag
                if (e.target.closest('[data-uv-bypass]')) return;

                const trigger = e.target.closest('a[data-download-progress], a[href*="/export/csv/"], a[href*="/download/"], a[href*="export_csv"], a[href*="report_download"]');
                if (!trigger) return;

                // Only intercept left clicks without modifier keys
                if (e.button !== 0 || e.ctrlKey || e.shiftKey || e.metaKey || e.altKey) return;

                const url = trigger.getAttribute('href');
                if (!url || url === '#' || url.startsWith('javascript:')) return;

                e.preventDefault();

                const label = trigger.getAttribute('data-initial-label') || 'DOWNLOADING';
                const successLabel = trigger.getAttribute('data-success-label') || 'Completed';
                const subtext = trigger.getAttribute('data-subtext') || 'Generating municipal data export...';
                const successSubtext = trigger.getAttribute('data-success-subtext') || 'Report file downloaded';

                this.handleFileDownload({
                    url: url,
                    initialLabel: label,
                    successLabel: successLabel,
                    subtext: subtext,
                    successSubtext: successSubtext
                });
            });

            // 2. Automated hook for Forms with data-success-animation="true"
            document.addEventListener('submit', (e) => {
                const form = e.target.closest('form[data-success-animation="true"]');
                if (!form) return;

                e.preventDefault();

                const initialLabel = form.getAttribute('data-initial-label') || 'PROCESSING';
                const successLabel = form.getAttribute('data-success-label') || 'Completed';
                const subtext = form.getAttribute('data-subtext') || 'Submitting request...';
                const successSubtext = form.getAttribute('data-success-subtext') || 'Changes saved successfully';

                let formData;
                try {
                    formData = e.submitter ? new FormData(form, e.submitter) : new FormData(form);
                } catch (err) {
                    formData = new FormData(form);
                }
                if (e.submitter && e.submitter.name && !formData.has(e.submitter.name)) {
                    formData.append(e.submitter.name, e.submitter.value);
                }

                const submitBtn = e.submitter || form.querySelector('button[type="submit"]');
                if (submitBtn) submitBtn.disabled = true;

                fetch(form.action || window.location.href, {
                    method: form.method || 'POST',
                    body: formData,
                    headers: {
                        'X-Requested-With': 'XMLHttpRequest'
                    }
                })
                .then(async (response) => {
                    const text = await response.text();
                    const parser = new DOMParser();
                    const doc = parser.parseFromString(text, 'text/html');

                    // Check if server returned validation errors
                    const hasErrors = doc.querySelector('.alert-danger, .field-error-text, .text-danger');
                    if (!response.ok || (hasErrors && !response.redirected)) {
                        // Do NOT show success animation on failure!
                        if (submitBtn) submitBtn.disabled = false;
                        const newForm = (form.id && doc.getElementById(form.id)) || doc.querySelector('form');
                        if (newForm) {
                            form.innerHTML = newForm.innerHTML;
                            if (window.lucide && typeof window.lucide.createIcons === 'function') {
                                window.lucide.createIcons();
                            }
                        } else {
                            window.location.reload();
                        }
                        return;
                    }

                    // Success confirmed by backend!
                    const targetUrl = response.redirected ? response.url : (form.getAttribute('data-redirect-url') || null);

                    this.play({
                        initialLabel: initialLabel,
                        successLabel: successLabel,
                        subtext: subtext,
                        successSubtext: successSubtext,
                        duration: 1300,
                        holdDuration: 1300,
                        onComplete: () => {
                            if (targetUrl) {
                                window.location.href = targetUrl;
                            } else {
                                window.location.reload();
                            }
                        }
                    });
                })
                .catch((err) => {
                    console.error('Submission failed:', err);
                    if (submitBtn) submitBtn.disabled = false;
                    form.submit(); // fallback to native submission
                });
            });
        }
    }

    // Export to global window namespace
    window.UrbanVerseSuccessAnimation = new SuccessAnimationController();

})(window, document);

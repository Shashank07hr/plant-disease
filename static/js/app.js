// static/js/app.js

document.addEventListener('DOMContentLoaded', function () {

    const fileInput        = document.getElementById('leaf-image');
    const previewImg       = document.getElementById('preview-img');
    const previewContainer = document.getElementById('preview-container');
    const uploadPrompt     = document.getElementById('upload-prompt');
    const loadingOverlay   = document.getElementById('loading-overlay');
    const analyzeBtn       = document.getElementById('analyze-btn');
    const form             = document.getElementById('upload-form');

    // ── Show preview when file selected ──────────────────
    if (fileInput) {
        fileInput.addEventListener('change', function () {
            const file = this.files[0];
            if (!file) return;

            const reader = new FileReader();
            reader.onload = function (e) {
                previewImg.src                 = e.target.result;
                previewContainer.style.display = 'flex';
                uploadPrompt.style.display     = 'none';
            };
            reader.readAsDataURL(file);
        });
    }

    // ── Drag and drop ─────────────────────────────────────
    const dropZone = document.getElementById('drop-zone');
    if (dropZone) {
        dropZone.addEventListener('dragover', function (e) {
            e.preventDefault();
            dropZone.classList.add('dragover');
        });
        dropZone.addEventListener('dragleave', function (e) {
            e.preventDefault();
            dropZone.classList.remove('dragover');
        });
        dropZone.addEventListener('drop', function (e) {
            e.preventDefault();
            dropZone.classList.remove('dragover');
            const file = e.dataTransfer.files[0];
            if (!file || !file.type.startsWith('image/')) {
                alert('Please drop a valid image file.');
                return;
            }
            try {
                const dt    = new DataTransfer();
                dt.items.add(file);
                fileInput.files = dt.files;
            } catch (err) {
                console.warn('DataTransfer error:', err);
            }
            const reader = new FileReader();
            reader.onload = function (e) {
                previewImg.src                 = e.target.result;
                previewContainer.style.display = 'flex';
                uploadPrompt.style.display     = 'none';
            };
            reader.readAsDataURL(file);
        });
    }

    // ── Show loader on submit ─────────────────────────────
    if (form) {
        form.addEventListener('submit', function (e) {
            if (!fileInput || fileInput.files.length === 0) {
                e.preventDefault();
                alert('Please select a leaf image first.');
                return;
            }
            if (loadingOverlay) loadingOverlay.classList.add('active');
            if (analyzeBtn)     analyzeBtn.disabled = true;
        });
    }

    // ── Confidence meter animation ────────────────────────
    const meterFill = document.querySelector('.meter-fill');
    if (meterFill) {
        const targetWidth          = meterFill.style.width;
        meterFill.style.width      = '0';
        meterFill.style.transition = 'width 1.2s ease';
        setTimeout(function () {
            meterFill.style.width = targetWidth;
        }, 300);
    }

    // ── Auto dismiss messages ─────────────────────────────
    setTimeout(function () {
        const container = document.getElementById('messages-container');
        if (container) {
            container.style.transition = 'opacity 0.6s';
            container.style.opacity    = '0';
            setTimeout(function () { container.remove(); }, 600);
        }
    }, 4000);

    // ── User dropdown ─────────────────────────────────────
    const userBtn      = document.getElementById('user-menu-btn');
    const userDropdown = document.getElementById('user-dropdown');
    if (userBtn && userDropdown) {
        userBtn.addEventListener('click', function (e) {
            e.stopPropagation();
            userDropdown.classList.toggle('open');
        });
        document.addEventListener('click', function () {
            userDropdown.classList.remove('open');
        });
    }

    // ── Mobile hamburger ──────────────────────────────────
    const hamburger  = document.getElementById('nav-hamburger');
    const mobileMenu = document.getElementById('mobile-menu');
    if (hamburger && mobileMenu) {
        hamburger.addEventListener('click', function () {
            hamburger.classList.toggle('open');
            mobileMenu.classList.toggle('open');
        });
    }

});
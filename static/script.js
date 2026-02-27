document.addEventListener('DOMContentLoaded', () => {
    // 1. Dark Theme Toggle
    const themeToggle = document.getElementById('themeToggle');
    const darkIcon = document.querySelector('.dark-icon');
    const lightIcon = document.querySelector('.light-icon');

    if (themeToggle) {
        // Initial setup based on localStorage or data-bs-theme attribute
        if (document.documentElement.getAttribute('data-bs-theme') === 'dark') {
            darkIcon.classList.add('d-none');
            lightIcon.classList.remove('d-none');
        }

        themeToggle.addEventListener('click', () => {
            const currentTheme = document.documentElement.getAttribute('data-bs-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            
            document.documentElement.setAttribute('data-bs-theme', newTheme);
            localStorage.setItem('theme', newTheme);
            
            // Toggle icons
            darkIcon.classList.toggle('d-none');
            lightIcon.classList.toggle('d-none');
        });
    }

    // 2. Auto-dismiss flash messages after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });

    // 3. Initialize any tooltips
    const tooltipTriggerList = document.querySelectorAll('[data-bs-toggle="tooltip"]');
    const tooltipList = [...tooltipTriggerList].map(tooltipTriggerEl => new bootstrap.Tooltip(tooltipTriggerEl));
});

// Utility function to show spinners during AI calls
function showSpinner(buttonId, text = 'Processing...') {
    const btn = document.getElementById(buttonId);
    if (!btn) return;
    
    // Store original text
    btn.dataset.originalText = btn.innerHTML;
    
    // Disable and show spinner
    btn.disabled = true;
    btn.innerHTML = `
        <span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>
        ${text}
    `;
}

function hideSpinner(buttonId) {
    const btn = document.getElementById(buttonId);
    if (!btn || !btn.dataset.originalText) return;
    
    // Restore and enable
    btn.innerHTML = btn.dataset.originalText;
    btn.disabled = false;
}

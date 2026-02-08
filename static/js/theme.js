/**
 * GESTÃO INTEGRADA 3.0 - Theme Manager
 * Sistema centralizado de gerenciamento de temas
 */

class ThemeManager {
    constructor() {
        this.html = document.documentElement;
        this.storageKey = 'gestao-theme';
        this.currentTheme = 'dark';
        this.themeToggleButtons = [];
        this.init();
    }

    init() {
        // Carrega tema salvo ou detecta preferência do sistema
        const savedTheme = localStorage.getItem(this.storageKey);
        const systemPrefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        
        this.currentTheme = savedTheme || (systemPrefersDark ? 'dark' : 'light');
        this.applyTheme(this.currentTheme);

        // Observa mudanças na preferência do sistema
        window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', (e) => {
            if (!localStorage.getItem(this.storageKey)) {
                this.setTheme(e.matches ? 'dark' : 'light');
            }
        });

        // Auto-registra botões de toggle
        document.querySelectorAll('[data-theme-toggle]').forEach(btn => {
            this.registerToggleButton(btn);
        });

        console.log('🎨 Theme Manager initialized:', this.currentTheme);
    }

    applyTheme(theme) {
        if (theme === 'dark') {
            this.html.classList.add('dark');
        } else {
            this.html.classList.remove('dark');
        }
        this.updateToggleButtons();
        this.dispatchThemeChange(theme);
    }

    setTheme(theme) {
        this.currentTheme = theme;
        localStorage.setItem(this.storageKey, theme);
        this.applyTheme(theme);
    }

    toggle() {
        const newTheme = this.currentTheme === 'dark' ? 'light' : 'dark';
        this.setTheme(newTheme);
        return newTheme;
    }

    registerToggleButton(button) {
        this.themeToggleButtons.push(button);
        button.addEventListener('click', () => this.toggle());
        this.updateButtonState(button);
    }

    updateToggleButtons() {
        this.themeToggleButtons.forEach(btn => this.updateButtonState(btn));
    }

    updateButtonState(button) {
        const icon = button.querySelector('i, .theme-icon');
        if (icon) {
            if (this.currentTheme === 'dark') {
                icon.className = icon.className.replace('fa-moon', 'fa-sun');
                icon.classList.remove('text-slate-600');
                icon.classList.add('text-yellow-400');
            } else {
                icon.className = icon.className.replace('fa-sun', 'fa-moon');
                icon.classList.remove('text-yellow-400');
                icon.classList.add('text-slate-600');
            }
        }
    }

    dispatchThemeChange(theme) {
        window.dispatchEvent(new CustomEvent('themechange', { detail: { theme } }));
    }

    isDark() {
        return this.currentTheme === 'dark';
    }

    isLight() {
        return this.currentTheme === 'light';
    }

    getTheme() {
        return this.currentTheme;
    }
}

// Inicializa o gerenciador de temas globalmente
window.themeManager = new ThemeManager();

// Função helper para compatibilidade
function toggleTheme() {
    return window.themeManager.toggle();
}

/**
 * 3D Card Tilt Effect
 * Adiciona efeito de inclinação 3D em cards
 */
class Card3DTilt {
    constructor(element, options = {}) {
        this.element = element;
        this.options = {
            maxTilt: options.maxTilt || 10,
            perspective: options.perspective || 1000,
            scale: options.scale || 1.02,
            speed: options.speed || 400,
            glare: options.glare !== false,
            maxGlare: options.maxGlare || 0.2,
            ...options
        };
        
        this.init();
    }

    init() {
        this.element.style.transformStyle = 'preserve-3d';
        this.element.style.transition = `transform ${this.options.speed}ms ease-out`;
        
        if (this.options.glare) {
            this.createGlareElement();
        }

        this.bindEvents();
    }

    createGlareElement() {
        this.glareElement = document.createElement('div');
        this.glareElement.className = 'card-tilt-glare';
        this.glareElement.style.cssText = `
            position: absolute;
            inset: 0;
            pointer-events: none;
            background: linear-gradient(
                135deg,
                rgba(255,255,255,0) 0%,
                rgba(255,255,255,0) 40%,
                rgba(255,255,255,${this.options.maxGlare}) 50%,
                rgba(255,255,255,0) 60%,
                rgba(255,255,255,0) 100%
            );
            opacity: 0;
            transition: opacity ${this.options.speed}ms ease-out;
            border-radius: inherit;
        `;
        this.element.style.position = 'relative';
        this.element.style.overflow = 'hidden';
        this.element.appendChild(this.glareElement);
    }

    bindEvents() {
        this.element.addEventListener('mouseenter', () => this.onEnter());
        this.element.addEventListener('mousemove', (e) => this.onMove(e));
        this.element.addEventListener('mouseleave', () => this.onLeave());
    }

    onEnter() {
        this.element.style.transition = 'none';
        if (this.glareElement) {
            this.glareElement.style.opacity = '1';
        }
    }

    onMove(e) {
        const rect = this.element.getBoundingClientRect();
        const centerX = rect.left + rect.width / 2;
        const centerY = rect.top + rect.height / 2;
        
        const mouseX = e.clientX - centerX;
        const mouseY = e.clientY - centerY;
        
        const rotateX = (mouseY / (rect.height / 2)) * -this.options.maxTilt;
        const rotateY = (mouseX / (rect.width / 2)) * this.options.maxTilt;
        
        this.element.style.transform = `
            perspective(${this.options.perspective}px)
            rotateX(${rotateX}deg)
            rotateY(${rotateY}deg)
            scale(${this.options.scale})
        `;

        if (this.glareElement) {
            const glareX = (mouseX / rect.width) * 100 + 50;
            const glareY = (mouseY / rect.height) * 100 + 50;
            this.glareElement.style.background = `
                radial-gradient(
                    circle at ${glareX}% ${glareY}%,
                    rgba(255,255,255,${this.options.maxGlare}) 0%,
                    rgba(255,255,255,0) 80%
                )
            `;
        }
    }

    onLeave() {
        this.element.style.transition = `transform ${this.options.speed}ms ease-out`;
        this.element.style.transform = `
            perspective(${this.options.perspective}px)
            rotateX(0deg)
            rotateY(0deg)
            scale(1)
        `;
        
        if (this.glareElement) {
            this.glareElement.style.opacity = '0';
        }
    }
}

// Auto-inicializa cards com data-tilt
document.addEventListener('DOMContentLoaded', () => {
    document.querySelectorAll('[data-tilt]').forEach(el => {
        new Card3DTilt(el);
    });
});

/**
 * Animated Counter
 */
function animateCounter(element, target, duration = 1000) {
    const start = parseInt(element.textContent.replace(/[^\d]/g, '')) || 0;
    const startTime = performance.now();
    
    function update(currentTime) {
        const elapsed = currentTime - startTime;
        const progress = Math.min(elapsed / duration, 1);
        
        // Easing function (ease-out-cubic)
        const easeOut = 1 - Math.pow(1 - progress, 3);
        
        const current = Math.round(start + (target - start) * easeOut);
        element.textContent = current.toLocaleString('pt-BR');
        
        if (progress < 1) {
            requestAnimationFrame(update);
        }
    }
    
    requestAnimationFrame(update);
}

/**
 * Toast Notifications
 */
class ToastManager {
    constructor() {
        this.container = null;
        this.init();
    }

    init() {
        this.container = document.createElement('div');
        this.container.id = 'toast-container';
        this.container.style.cssText = `
            position: fixed;
            top: 6rem;
            right: 1.5rem;
            z-index: 9999;
            display: flex;
            flex-direction: column;
            gap: 0.75rem;
            pointer-events: none;
        `;
        document.body.appendChild(this.container);
    }

    show(message, type = 'info', duration = 4000) {
        const toast = document.createElement('div');
        
        const colors = {
            success: { bg: 'rgba(16, 185, 129, 0.15)', border: '#10b981', icon: 'fa-check-circle' },
            error: { bg: 'rgba(239, 68, 68, 0.15)', border: '#ef4444', icon: 'fa-times-circle' },
            warning: { bg: 'rgba(245, 158, 11, 0.15)', border: '#f59e0b', icon: 'fa-exclamation-triangle' },
            info: { bg: 'rgba(59, 130, 246, 0.15)', border: '#3b82f6', icon: 'fa-info-circle' }
        };

        const color = colors[type] || colors.info;

        toast.innerHTML = `
            <div style="display: flex; align-items: center; gap: 0.75rem;">
                <i class="fas ${color.icon}" style="color: ${color.border}; font-size: 1.25rem;"></i>
                <span style="flex: 1;">${message}</span>
                <button onclick="this.closest('.toast').remove()" style="
                    background: none; border: none; color: inherit; 
                    cursor: pointer; opacity: 0.5; font-size: 1rem;
                    transition: opacity 0.2s;
                " onmouseover="this.style.opacity=1" onmouseout="this.style.opacity=0.5">
                    <i class="fas fa-times"></i>
                </button>
            </div>
            <div class="toast-progress" style="
                position: absolute; bottom: 0; left: 0; right: 0; height: 3px;
                background: ${color.border}; border-radius: 0 0 0.75rem 0.75rem;
                transform-origin: left; animation: toast-progress ${duration}ms linear forwards;
            "></div>
        `;

        toast.className = 'toast';
        toast.style.cssText = `
            position: relative;
            padding: 1rem 1.25rem;
            background: ${color.bg};
            border: 1px solid ${color.border}30;
            border-left: 4px solid ${color.border};
            border-radius: 0.75rem;
            color: var(--text-primary);
            font-size: 0.875rem;
            font-weight: 500;
            backdrop-filter: blur(20px);
            box-shadow: 0 10px 40px -10px rgba(0,0,0,0.3);
            pointer-events: auto;
            animation: toast-in 0.4s cubic-bezier(0.34, 1.56, 0.64, 1) forwards;
            overflow: hidden;
        `;

        // Add keyframes if not exists
        if (!document.querySelector('#toast-keyframes')) {
            const style = document.createElement('style');
            style.id = 'toast-keyframes';
            style.textContent = `
                @keyframes toast-in {
                    from { opacity: 0; transform: translateX(100%); }
                    to { opacity: 1; transform: translateX(0); }
                }
                @keyframes toast-out {
                    from { opacity: 1; transform: translateX(0); }
                    to { opacity: 0; transform: translateX(100%); }
                }
                @keyframes toast-progress {
                    from { transform: scaleX(1); }
                    to { transform: scaleX(0); }
                }
            `;
            document.head.appendChild(style);
        }

        this.container.appendChild(toast);

        setTimeout(() => {
            toast.style.animation = 'toast-out 0.3s ease-in forwards';
            setTimeout(() => toast.remove(), 300);
        }, duration);

        return toast;
    }

    success(message, duration) { return this.show(message, 'success', duration); }
    error(message, duration) { return this.show(message, 'error', duration); }
    warning(message, duration) { return this.show(message, 'warning', duration); }
    info(message, duration) { return this.show(message, 'info', duration); }
}

window.toast = new ToastManager();

/**
 * Modal Manager
 */
class ModalManager {
    constructor() {
        this.activeModal = null;
    }

    open(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.classList.add('active');
            this.activeModal = modal;
            document.body.style.overflow = 'hidden';

            // Close on backdrop click
            modal.addEventListener('click', (e) => {
                if (e.target === modal) this.close(modalId);
            });

            // Close on ESC
            document.addEventListener('keydown', this.escHandler = (e) => {
                if (e.key === 'Escape') this.close(modalId);
            });
        }
    }

    close(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.classList.remove('active');
            this.activeModal = null;
            document.body.style.overflow = '';
            document.removeEventListener('keydown', this.escHandler);
        }
    }
}

window.modalManager = new ModalManager();

/**
 * Form Validator
 */
class FormValidator {
    static validate(form) {
        const inputs = form.querySelectorAll('[required], [data-validate]');
        let isValid = true;
        const errors = [];

        inputs.forEach(input => {
            const value = input.value.trim();
            const fieldName = input.dataset.label || input.name || 'Campo';

            // Remove previous error state
            input.classList.remove('error');
            
            // Required check
            if (input.hasAttribute('required') && !value) {
                errors.push(`${fieldName} é obrigatório`);
                input.classList.add('error');
                isValid = false;
                return;
            }

            // Type validations
            const validate = input.dataset.validate;
            if (validate && value) {
                switch (validate) {
                    case 'email':
                        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
                            errors.push(`${fieldName} deve ser um e-mail válido`);
                            input.classList.add('error');
                            isValid = false;
                        }
                        break;
                    case 'number':
                        if (isNaN(value)) {
                            errors.push(`${fieldName} deve ser um número`);
                            input.classList.add('error');
                            isValid = false;
                        }
                        break;
                    case 'min':
                        const min = parseInt(input.dataset.min);
                        if (value.length < min) {
                            errors.push(`${fieldName} deve ter pelo menos ${min} caracteres`);
                            input.classList.add('error');
                            isValid = false;
                        }
                        break;
                }
            }
        });

        return { isValid, errors };
    }
}

window.FormValidator = FormValidator;

/**
 * API Helper
 */
class ApiHelper {
    static async request(url, options = {}) {
        const defaultOptions = {
            headers: {
                'Content-Type': 'application/json',
            },
            credentials: 'same-origin'
        };

        try {
            const response = await fetch(url, { ...defaultOptions, ...options });
            
            if (response.status === 401) {
                window.location.href = '/login';
                return;
            }
            
            if (response.status === 403) {
                toast.error('Acesso não autorizado');
                return;
            }

            const data = await response.json();
            
            if (!response.ok) {
                throw new Error(data.error || 'Erro na requisição');
            }

            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    }

    static get(url) {
        return this.request(url, { method: 'GET' });
    }

    static post(url, body) {
        return this.request(url, { method: 'POST', body: JSON.stringify(body) });
    }

    static put(url, body) {
        return this.request(url, { method: 'PUT', body: JSON.stringify(body) });
    }

    static delete(url) {
        return this.request(url, { method: 'DELETE' });
    }
}

window.api = ApiHelper;

/**
 * Utility: Format Number
 */
function formatNumber(num) {
    return new Intl.NumberFormat('pt-BR').format(num);
}

/**
 * Utility: Format Date
 */
function formatDate(dateStr) {
    if (!dateStr) return '-';
    const parts = dateStr.split('-');
    if (parts.length === 3) {
        return `${parts[2]}/${parts[1]}/${parts[0]}`;
    }
    return dateStr;
}

/**
 * Utility: Debounce
 */
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
                timeout = setTimeout(later, wait);
    };
}

/**
 * Utility: Throttle
 */
function throttle(func, limit) {
    let inThrottle;
    return function(...args) {
        if (!inThrottle) {
            func.apply(this, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// Export utilities
window.utils = {
    formatNumber,
    formatDate,
    debounce,
    throttle,
    animateCounter
};

console.log('🚀 Gestão 3.0 Theme System Loaded');
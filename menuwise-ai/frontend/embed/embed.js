// ============================================
// MENUWISE AI - WEBSITE EMBED SCRIPT
// ============================================

(function() {
    'use strict';

    const CONFIG = {
        restaurantId: null,
        apiBase: 'https://api.menuwise.ai',
        theme: 'light',
        primaryColor: '#2563EB',
        showPrices: true,
        showDietaryTags: true,
        allowOrdering: true
    };

    let menuItems = [];
    let cart = [];

    window.MenuWiseEmbed = {
        init: function(options) {
            Object.assign(CONFIG, options);
            
            if (!CONFIG.restaurantId) {
                console.error('MenuWise Embed: restaurantId is required');
                return;
            }

            this.loadMenu();
        },

        loadMenu: function() {
            const container = document.getElementById('menuwise-embed');
            if (!container) {
                console.error('MenuWise Embed: container #menuwise-embed not found');
                return;
            }

            container.innerHTML = `
                <div style="text-align:center;padding:40px;color:${CONFIG.theme === 'dark' ? '#94A3B8' : '#6B7280'};">
                    <div style="display:inline-block;width:30px;height:30px;border:3px solid ${CONFIG.theme === 'dark' ? '#334155' : '#E2E8F0'};border-top-color:${CONFIG.primaryColor};border-radius:50%;animation:spin 0.6s linear infinite;"></div>
                    <p style="margin-top:12px;">Loading menu...</p>
                </div>
                <style>
                    @keyframes spin { to { transform: rotate(360deg); } }
                </style>
            `;

            fetch(`${CONFIG.apiBase}/api/menu/public/${CONFIG.restaurantId}`)
                .then(response => {
                    if (!response.ok) throw new Error('Failed to fetch menu');
                    return response.json();
                })
                .then(data => {
                    menuItems = data;
                    this.renderMenu(container);
                })
                .catch(error => {
                    console.error('MenuWise Embed error:', error);
                    container.innerHTML = `
                        <div style="text-align:center;padding:40px;color:${CONFIG.theme === 'dark' ? '#94A3B8' : '#6B7280'};">
                            <p>Unable to load menu. Please try again later.</p>
                        </div>
                    `;
                });
        },

        renderMenu: function(container) {
            const isDark = CONFIG.theme === 'dark';
            const bgColor = isDark ? '#1E293B' : '#FFFFFF';
            const textColor = isDark ? '#F1F5F9' : '#0F172A';
            const textSecondary = isDark ? '#94A3B8' : '#475569';
            const borderColor = isDark ? '#334155' : '#E2E8F0';
            const cardBg = isDark ? '#0F172A' : '#FFFFFF';

            let html = `
                <style>
                    .menuwise-container {
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                        max-width: 1200px;
                        margin: 0 auto;
                        padding: 20px;
                        color: ${textColor};
                        background: ${bgColor};
                    }
                    .menuwise-header { text-align: center; margin-bottom: 30px; }
                    .menuwise-header h2 { font-size: 28px; font-weight: 700; color: ${textColor}; margin-bottom: 8px; }
                    .menuwise-header p { color: ${textSecondary}; font-size: 16px; }
                    .menuwise-grid {
                        display: grid;
                        grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
                        gap: 20px;
                    }
                    .menuwise-item {
                        background: ${cardBg};
                        border-radius: 12px;
                        padding: 20px;
                        border: 1px solid ${borderColor};
                        transition: transform 0.3s ease, box-shadow 0.3s ease;
                        position: relative;
                    }
                    .menuwise-item:hover {
                        transform: translateY(-4px);
                        box-shadow: 0 4px 20px rgba(0,0,0,${isDark ? '0.3' : '0.1'});
                    }
                    .menuwise-item-header {
                        display: flex;
                        justify-content: space-between;
                        align-items: flex-start;
                        margin-bottom: 8px;
                    }
                    .menuwise-item-name {
                        font-weight: 700;
                        font-size: 17px;
                        color: ${textColor};
                    }
                    .menuwise-item-price {
                        font-weight: 700;
                        color: ${CONFIG.primaryColor};
                        font-size: 18px;
                    }
                    .menuwise-item-description {
                        color: ${textSecondary};
                        font-size: 14px;
                        margin-bottom: 12px;
                        line-height: 1.5;
                    }
                    .menuwise-item-tags {
                        display: flex;
                        flex-wrap: wrap;
                        gap: 6px;
                        margin-bottom: 12px;
                    }
                    .menuwise-tag {
                        padding: 2px 10px;
                        border-radius: 12px;
                        font-size: 11px;
                        font-weight: 600;
                        background: ${isDark ? '#1E293B' : '#F3F4F6'};
                        color: ${textSecondary};
                    }
                    .menuwise-tag.vegetarian { background: #D1FAE5; color: #065F46; }
                    .menuwise-tag.gluten-free { background: #FEF3C7; color: #92400E; }
                    .menuwise-tag.vegan { background: #D1FAE5; color: #065F46; }
                    .menuwise-tag.spicy { background: #FEE2E2; color: #991B1B; }
                    .menuwise-tag.signature { background: ${CONFIG.primaryColor}20; color: ${CONFIG.primaryColor}; }
                    .menuwise-btn {
                        background: ${CONFIG.primaryColor};
                        color: white;
                        border: none;
                        border-radius: 8px;
                        padding: 8px 20px;
                        font-weight: 600;
                        font-size: 14px;
                        cursor: pointer;
                        transition: background 0.3s;
                        width: 100%;
                        margin-top: 8px;
                    }
                    .menuwise-btn:hover { opacity: 0.9; }
                    .menuwise-btn:disabled { opacity: 0.5; cursor: not-allowed; }
                    .menuwise-unavailable { opacity: 0.5; }
                    .menuwise-unavailable .menuwise-btn { background: #9CA3AF; cursor: not-allowed; }
                    .menuwise-badge-out {
                        position: absolute;
                        top: 12px;
                        right: 12px;
                        background: #EF4444;
                        color: white;
                        padding: 2px 12px;
                        border-radius: 12px;
                        font-size: 10px;
                        font-weight: 700;
                        text-transform: uppercase;
                    }
                    .menuwise-cart {
                        position: fixed;
                        bottom: 20px;
                        right: 20px;
                        background: ${CONFIG.primaryColor};
                        color: white;
                        padding: 16px 24px;
                        border-radius: 50px;
                        box-shadow: 0 4px 20px rgba(0,0,0,0.2);
                        display: none;
                        align-items: center;
                        gap: 12px;
                        z-index: 9999;
                        cursor: pointer;
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                    }
                    .menuwise-cart.visible { display: flex; }
                    .menuwise-cart .count {
                        background: white;
                        color: ${CONFIG.primaryColor};
                        border-radius: 50%;
                        width: 28px;
                        height: 28px;
                        display: flex;
                        align-items: center;
                        justify-content: center;
                        font-weight: 700;
                        font-size: 14px;
                    }
                    .menuwise-cart .total { font-weight: 700; font-size: 16px; }
                    .menuwise-toast {
                        position: fixed;
                        top: 20px;
                        left: 50%;
                        transform: translateX(-50%) translateY(-100px);
                        background: ${isDark ? '#1E293B' : '#0F172A'};
                        color: white;
                        padding: 14px 24px;
                        border-radius: 12px;
                        box-shadow: 0 4px 20px rgba(0,0,0,0.2);
                        z-index: 10000;
                        transition: transform 0.4s ease;
                        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
                        font-weight: 500;
                        font-size: 14px;
                        max-width: 90%;
                        text-align: center;
                    }
                    .menuwise-toast.visible { transform: translateX(-50%) translateY(0); }
                    @media (max-width: 600px) {
                        .menuwise-grid { grid-template-columns: 1fr; }
                    }
                </style>
                <div class="menuwise-container">
                    <div class="menuwise-header">
                        <h2>🍽️ Our Menu</h2>
                        <p>Hand-crafted dishes using seasonal ingredients</p>
                    </div>
                    <div class="menuwise-grid">
            `;

            menuItems.forEach(item => {
                const available = item.is_available !== false;
                const tags = item.dietary_tags || [];
                const inCart = cart.find(c => c.id === item.id);
                
                html += `
                    <div class="menuwise-item ${!available ? 'menuwise-unavailable' : ''}" style="${item.is_signature ? 'border-left:4px solid ' + CONFIG.primaryColor + ';' : ''}">
                        ${!available ? '<span class="menuwise-badge-out">Out of Stock</span>' : ''}
                        ${item.is_signature ? '<span style="position:absolute;top:12px;right:12px;background:' + CONFIG.primaryColor + ';color:white;padding:2px 12px;border-radius:12px;font-size:10px;font-weight:700;">⭐ Signature</span>' : ''}
                        <div class="menuwise-item-header">
                            <span class="menuwise-item-name">${this.escapeHTML(item.name)}</span>
                            ${CONFIG.showPrices ? `<span class="menuwise-item-price">$${Number(item.price).toFixed(2)}</span>` : ''}
                        </div>
                        <div class="menuwise-item-description">${this.escapeHTML(item.description || '')}</div>
                        ${CONFIG.showDietaryTags ? `
                            <div class="menuwise-item-tags">
                                <span class="menuwise-tag">${this.escapeHTML(item.category || 'main')}</span>
                                ${tags.map(t => `<span class="menuwise-tag ${t.toLowerCase().replace('-', '')}">${this.escapeHTML(t)}</span>`).join('')}
                                <span class="menuwise-tag">⏱️ ${item.prep_time_minutes || 15}m</span>
                            </div>
                        ` : ''}
                        ${CONFIG.allowOrdering ? `
                            <button class="menuwise-btn" onclick="window.MenuWiseEmbed.addToCart('${item.id}')" ${!available ? 'disabled' : ''}>
                                ${inCart ? `✅ Added (${inCart.qty})` : '🛒 Add to Order'}
                            </button>
                        ` : ''}
                    </div>
                `;
            });

            html += `
                    </div>
                </div>
                <div class="menuwise-cart" id="menuwiseCart">
                    <i class="fas fa-shopping-cart"></i>
                    <span class="count" id="menuwiseCartCount">0</span>
                    <span>|</span>
                    <span class="total" id="menuwiseCartTotal">$0.00</span>
                    <span style="background:rgba(255,255,255,0.2);padding:4px 12px;border-radius:4px;font-weight:600;">Checkout</span>
                </div>
                <div id="menuwiseToast" class="menuwise-toast"></div>
            `;

            container.innerHTML = html;

            const cartEl = document.getElementById('menuwiseCart');
            if (cartEl) {
                cartEl.addEventListener('click', () => {
                    if (cart.length === 0) {
                        this.showToast('Your cart is empty!', 'error');
                        return;
                    }
                    const total = cart.reduce((s, i) => s + (i.price * i.qty), 0);
                    const items = cart.map(i => `${i.name} x${i.qty}`).join(', ');
                    this.showToast(`Order placed! Total: $${total.toFixed(2)}. Items: ${items}`, 'success');
                    cart = [];
                    this.updateCartUI();
                    this.renderMenu(container);
                });
            }

            this.updateCartUI();
        },

        addToCart: function(itemId) {
            const item = menuItems.find(i => i.id === itemId);
            if (!item) return;
            if (!item.is_available) {
                this.showToast('Sorry, this item is out of stock.', 'error');
                return;
            }

            const existing = cart.find(c => c.id === itemId);
            if (existing) {
                existing.qty += 1;
            } else {
                cart.push({ ...item, qty: 1 });
            }

            this.updateCartUI();
            this.showToast(`Added ${item.name}! 🍽️`, 'success');
            
            const container = document.getElementById('menuwise-embed');
            if (container) this.renderMenu(container);
        },

        updateCartUI: function() {
            const totalItems = cart.reduce((s, i) => s + i.qty, 0);
            const totalPrice = cart.reduce((s, i) => s + (i.price * i.qty), 0);
            
            const countEl = document.getElementById('menuwiseCartCount');
            const totalEl = document.getElementById('menuwiseCartTotal');
            const cartEl = document.getElementById('menuwiseCart');
            
            if (countEl) countEl.textContent = totalItems;
            if (totalEl) totalEl.textContent = '$' + totalPrice.toFixed(2);
            if (cartEl) {
                cartEl.classList.toggle('visible', totalItems > 0);
            }
        },

        showToast: function(message, type = 'success') {
            const toast = document.getElementById('menuwiseToast');
            if (!toast) return;
            
            toast.textContent = message;
            toast.className = 'menuwise-toast visible';
            toast.style.borderLeft = type === 'success' ? '4px solid #10B981' : '4px solid #EF4444';
            
            clearTimeout(this.toastTimeout);
            this.toastTimeout = setTimeout(() => {
                toast.classList.remove('visible');
            }, 3000);
        },

        escapeHTML: function(str) {
            if (!str) return '';
            const div = document.createElement('div');
            div.textContent = str;
            return div.innerHTML;
        }
    };

    document.addEventListener('DOMContentLoaded', function() {
        const container = document.getElementById('menuwise-embed');
        if (container) {
            const restaurantId = container.dataset.restaurantId;
            const apiBase = container.dataset.apiBase || 'https://api.menuwise.ai';
            const theme = container.dataset.theme || 'light';
            const primaryColor = container.dataset.primaryColor || '#2563EB';
            
            if (restaurantId) {
                window.MenuWiseEmbed.init({
                    restaurantId: restaurantId,
                    apiBase: apiBase,
                    theme: theme,
                    primaryColor: primaryColor
                });
            }
        }
    });

})();
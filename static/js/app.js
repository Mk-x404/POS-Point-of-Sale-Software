/**
 * Mechanical Parts POS — Ultra-Fast SPA Controller
 * F2 = open checkout, F3 = confirm sale.
 * Optimistic UI, Pakistan timezone (Asia/Karachi).
 * No receipt popup — toast only. Thermal print in background.
 */
const POS = {
    state: {
        products: [],
        categories: [],
        cart: [],
        searchQuery: '',
        prodPage: 1,
        prodPerPage: 25,
        prodSearch: '',
        prodCatFilter: '',
        prodSort: 'name',
        checkoutInProgress: false,
        dashboardOffset: JSON.parse(localStorage.getItem('dashboard_offset')) || {
            today_revenue: 0, today_profit: 0, today_transactions: 0,
            total_profit: 0, top_products_today: [], reset_timestamp: null
        }
    },

    init() {
        this.cacheDOM();
        this.initTheme();
        this.initEventListeners();
        this.checkAuth();
        console.log("Unix Software developed by Muhib Khan — System Initialized");
    },

    cacheDOM() {
        this.dom = {
            sections: document.querySelectorAll('.view-section'),
            navLinks: document.querySelectorAll('.nav-link'),
            productGrid: document.getElementById('product-grid'),
            cartContainer: document.getElementById('cart-items-container'),
            cartSubtotal: document.getElementById('cart-subtotal'),
            searchInput: document.getElementById('product-search'),
            checkoutModal: new bootstrap.Modal(document.getElementById('checkoutModal')),
            toastContainer: document.querySelector('.toast-container')
        };
    },
    currentUser: null,

    // --- AUTH ---
    async checkAuth() {
        try {
            const res = await this.apiCall('/api/me');
            if (res.success) {
                this.onLoginSuccess(res.data);
            } else {
                this.showLoginOverlay();
            }
        } catch (e) {
            this.showLoginOverlay();
        }
    },

    showLoginOverlay() {
        document.getElementById('login-overlay').classList.remove('fade-out');
        document.getElementById('login-overlay').classList.remove('d-none');
    },

    hideLoginOverlay() {
        const overlay = document.getElementById('login-overlay');
        overlay.classList.add('fade-out');
        setTimeout(() => overlay.classList.add('d-none'), 300);
    },

    async login(e) {
        e.preventDefault();
        const username = document.getElementById('login-username').value;
        const password = document.getElementById('login-password').value;
        const btn = e.target.querySelector('button');
        
        try {
            btn.disabled = true;
            btn.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
            const res = await this.apiCall('/api/login', 'POST', { username, password });
            this.onLoginSuccess(res.data);
            this.toast("Welcome back, " + res.data.username, "success");
        } catch (err) {
            this.toast(err.message, "danger");
        } finally {
            btn.disabled = false;
            btn.innerText = 'LOGIN';
        }
    },

    onLoginSuccess(user) {
        this.currentUser = user;
        document.getElementById('current-user-name').innerText = user.username;
        this.hideLoginOverlay();
        
        // Role-based UI
        if (user.role === 'admin') {
            document.querySelectorAll('.admin-only').forEach(el => el.classList.remove('d-none'));
        } else {
            document.querySelectorAll('.admin-only').forEach(el => el.classList.add('d-none'));
            if (this.currentSection === 'dashboard') this.showSection('billing');
        }

        // Load data after login
        this.loadProducts();
        this.loadCategories();
        this.showSection('billing');
    },

    async logout() {
        try {
            await this.apiCall('/api/logout', 'POST');
            location.reload();
        } catch (e) {
            location.reload();
        }
    },

    // --- THEME ---
    initTheme() {
        const theme = localStorage.getItem('pos-theme') || 'dark';
        if (theme === 'light') {
            document.documentElement.classList.add('light-mode');
            const icon = document.getElementById('theme-icon');
            if (icon) icon.className = 'fas fa-sun';
        }
    },

    toggleTheme() {
        const isLight = document.documentElement.classList.toggle('light-mode');
        const theme = isLight ? 'light' : 'dark';
        localStorage.setItem('pos-theme', theme);
        const icon = document.getElementById('theme-icon');
        if (icon) icon.className = isLight ? 'fas fa-sun' : 'fas fa-moon';
        this.toast(`${theme.charAt(0).toUpperCase() + theme.slice(1)} mode enabled`, "info");
    },

    initEventListeners() {
        // Search
        document.getElementById('product-search').addEventListener('input', (e) => {
            this.state.searchQuery = e.target.value;
            this.renderProducts();
        });

        document.getElementById('product-search').addEventListener('keydown', (e) => {
            if (e.key === 'Enter') {
                e.preventDefault();
                const q = this.state.searchQuery.toLowerCase();
                if (!q) return;
                
                // Try to find exact match or first result
                const filtered = this.state.products.filter(p =>
                    (p.barcode || '') === q ||
                    (p.name || '').toLowerCase() === q
                );
                
                const target = filtered.length === 1 ? filtered[0] : 
                               this.state.products.find(p => p.name.toLowerCase().includes(q) || p.barcode === q);
                
                if (target) {
                    this.addToCart(target.id);
                    document.getElementById('product-search').value = '';
                    this.state.searchQuery = '';
                    this.renderProducts();
                }
            }
        });

        // Shortcuts
        window.addEventListener('keydown', (e) => {
            if (e.key === 'F1') {
                e.preventDefault();
                document.getElementById('product-search').focus();
            }
            if (e.key === 'F2') {
                e.preventDefault();
                this.openCheckoutModal();
            }
            if (e.key === 'F3' && this.state.cart.length > 0) {
                e.preventDefault();
                this.processCheckout();
            }
            if (e.key === 'F4') {
                e.preventDefault();
                this.newSale();
            }
            if (e.key === 'Escape') {
                const modal = bootstrap.Modal.getInstance(document.getElementById('checkoutModal'));
                if (modal) modal.hide();
            }
        });

        document.getElementById('login-form').addEventListener('submit', (e) => this.login(e));
        // Checkout discount recalc
        document.getElementById('discount-percent').addEventListener('input', () => this.recalcCheckout());

        // Products section controls
        document.getElementById('prod-search').addEventListener('input', this.debounce(e => {
            this.state.prodSearch = e.target.value;
            this.state.prodPage = 1;
            this.renderProductTable();
        }, 80));
        document.getElementById('prod-cat-filter').addEventListener('change', e => {
            this.state.prodCatFilter = e.target.value;
            this.state.prodPage = 1;
            this.renderProductTable();
        });
        document.getElementById('prod-sort').addEventListener('change', e => {
            this.state.prodSort = e.target.value;
            this.state.prodPage = 1;
            this.renderProductTable();
        });
    },

    async loadProducts() {
        try {
            const pRes = await this.apiCall('/api/products');
            this.state.products = pRes.data || [];
            this.renderProducts();
        } catch (err) {
            this.toast("Failed to load products: " + err.message, "danger");
        }
    },

    async loadCategories() {
        try {
            const cRes = await this.apiCall('/api/categories');
            this.state.categories = cRes.data || [];
            this.populateCatFilter();
        } catch (err) {
            this.toast("Failed to load categories: " + err.message, "danger");
        }
    },

    // ---- API (non-blocking) ----
    async apiCall(url, method = 'GET', body = null) {
        const csrf = document.querySelector('meta[name="csrf-token"]')?.content;
        const opts = { method, headers: { 'Content-Type': 'application/json' } };
        if (csrf) opts.headers['X-CSRFToken'] = csrf;
        if (body) opts.body = JSON.stringify(body);
        const res = await fetch(url, opts);
        if (res.status === 403) throw new Error("Security token expired. Please refresh.");
        const json = await res.json();
        if (!json.success) {
            const err = new Error(json.error || 'Server error');
            err.status = res.status;
            throw err;
        }
        return json;
    },

    // ---- Navigation ----
    showSection(name) {
        this.dom.sections.forEach(s => s.classList.add('d-none'));
        this.dom.navLinks.forEach(l => l.classList.remove('active'));
        document.getElementById('section-' + name)?.classList.remove('d-none');
        document.querySelector(`[onclick="POS.showSection('${name}')"]`)?.classList.add('active');
        this.currentSection = name;
        if (name === 'dashboard') this.loadDashboard();
        if (name === 'sales') this.loadSalesHistory();
        if (name === 'products') { this.loadProducts().then(() => this.renderProductTable()); }
        if (name === 'categories') { this.loadCategories().then(() => this.renderCategories()); }
    },

    // ---- Pakistan time ----
    pktTime(isoStr) {
        try { return new Date(isoStr).toLocaleString('en-PK', { timeZone: 'Asia/Karachi', hour12: true }); }
        catch { return isoStr; }
    },
    pktNow() { return new Date().toLocaleString('en-PK', { timeZone: 'Asia/Karachi', hour12: true }); },

    // ---- Billing Product Grid (DocumentFragment for perf) ----
    renderProducts() {
        const q = this.state.searchQuery.toLowerCase();
        const filtered = this.state.products.filter(p =>
            (p.name || '').toLowerCase().includes(q) ||
            (p.brand || '').toLowerCase().includes(q) ||
            (p.model_number || '').toLowerCase().includes(q) ||
            (p.barcode || '').includes(q)
        );
        if (!filtered.length) {
            this.dom.productGrid.innerHTML = '<div class="col-12 text-center text-muted py-5"><i class="fas fa-search fa-2x mb-2 opacity-50"></i><p>No products found</p></div>';
            return;
        }
        const frag = document.createDocumentFragment();
        filtered.forEach(p => {
            const col = document.createElement('div');
            col.className = 'col';
            col.innerHTML = `
                <div class="card product-card h-100" onclick="POS.cardRipple(event, ${p.id})">
                    <div class="card-body">
                        <div class="d-flex justify-content-between mb-2">
                            <span class="stock-badge ${this.stockClass(p.quantity)}">Stock: ${p.quantity}</span>
                            <span class="fw-bold text-primary">PKR ${p.sell_price.toLocaleString()}</span>
                        </div>
                        <h6 class="card-title fw-bold mb-0">${p.name}</h6>
                        <p class="text-muted small mb-0">${p.brand || ''}${p.model_number ? ' · ' + p.model_number : ''}</p>
                    </div>
                </div>`;
            frag.appendChild(col);
        });
        this.dom.productGrid.innerHTML = '';
        this.dom.productGrid.appendChild(frag);
    },

    stockClass(qty) {
        if (qty <= 0) return 'stock-out';
        if (qty <= 5) return 'stock-low';
        return 'stock-ok';
    },

    // ---- Products Table ----
    populateCatFilter() {
        const sel = document.getElementById('prod-cat-filter');
        sel.innerHTML = '<option value="">All Categories</option>' +
            this.state.categories.map(c => `<option value="${c.id}">${c.name}</option>`).join('');
    },

    renderProductTable() {
        const q = this.state.prodSearch.toLowerCase();
        const catId = this.state.prodCatFilter;
        let list = this.state.products.filter(p => {
            const matchS = !q || (p.name || '').toLowerCase().includes(q) || (p.brand || '').toLowerCase().includes(q) || (p.model_number || '').toLowerCase().includes(q) || (p.barcode || '').includes(q);
            const matchC = !catId || p.category_id == catId;
            return matchS && matchC;
        });
        const s = this.state.prodSort;
        list.sort((a, b) => (s === 'name' || s === 'brand') ? (a[s] || '').localeCompare(b[s] || '') : (a[s] || 0) - (b[s] || 0));

        document.getElementById('prod-count').textContent = `${list.length} products`;

        const total = list.length, pp = this.state.prodPerPage;
        const pages = Math.ceil(total / pp) || 1;
        if (this.state.prodPage > pages) this.state.prodPage = pages;
        const start = (this.state.prodPage - 1) * pp;
        const pageItems = list.slice(start, start + pp);

        document.getElementById('products-table-body').innerHTML = pageItems.map(p => `
            <tr>
                <td class="fw-semibold">${p.name}</td>
                <td>${p.brand || ''}</td>
                <td><code>${p.model_number || ''}</code></td>
                <td><span class="badge bg-light text-dark">${p.category_name || ''}</span></td>
                <td class="text-end">PKR ${(p.buy_price || 0).toLocaleString()}</td>
                <td class="text-end">PKR ${(p.sell_price || 0).toLocaleString()}</td>
                <td class="text-center"><span class="stock-badge ${this.stockClass(p.quantity)}">${p.quantity}</span></td>
                <td class="text-center">
                    <button class="btn btn-sm btn-outline-primary me-1" onclick="POS.editProduct(${p.id})" title="Edit"><i class="fas fa-edit"></i></button>
                    <button class="btn btn-sm btn-outline-danger" onclick="POS.deleteProduct(${p.id})" title="Delete"><i class="fas fa-trash"></i></button>
                </td>
            </tr>
        `).join('');

        const pagEl = document.getElementById('prod-pagination');
        if (pages <= 1) { pagEl.innerHTML = ''; return; }
        let h = `<li class="page-item ${this.state.prodPage <= 1 ? 'disabled' : ''}"><a class="page-link" href="#" onclick="POS.goPage(${this.state.prodPage - 1})">‹</a></li>`;
        for (let i = 1; i <= pages; i++) h += `<li class="page-item ${i === this.state.prodPage ? 'active' : ''}"><a class="page-link" href="#" onclick="POS.goPage(${i})">${i}</a></li>`;
        h += `<li class="page-item ${this.state.prodPage >= pages ? 'disabled' : ''}"><a class="page-link" href="#" onclick="POS.goPage(${this.state.prodPage + 1})">›</a></li>`;
        pagEl.innerHTML = h;
    },
    goPage(n) { this.state.prodPage = n; this.renderProductTable(); },

    // ---- Categories ----
    renderCategories() {
        const grid = document.getElementById('categories-grid');
        if (!grid) return;
        grid.innerHTML = (this.state.categories || []).map(c => `
            <div class="col-md-4 col-lg-3">
                <div class="card h-100"><div class="card-body d-flex justify-content-between align-items-center">
                    <div><h6 class="fw-bold mb-1">${c.name}</h6><span class="badge bg-primary">${c.product_count || 0} products</span></div>
                    <button class="btn btn-sm btn-outline-danger" onclick="POS.deleteCategory(${c.id})"><i class="fas fa-trash"></i></button>
                </div></div>
            </div>
        `).join('') || '<div class="col-12 text-center text-muted py-5">No categories.</div>';
    },
    async addCategory() {
        const inp = document.getElementById('new-cat-name');
        const name = inp.value.trim();
        if (!name) return this.toast("Enter a name", "warning");
        try { 
            await this.apiCall('/api/categories', 'POST', { name }); 
            this.toast("Category added!", "success"); 
            inp.value = ''; 
            await this.loadCategories(); 
            this.renderCategories(); 
        } catch (e) { 
            this.toast(e.message, "danger"); 
        }
    },
    async deleteCategory(id) {
        if (!confirm("Delete this category?")) return;
        try { 
            await this.apiCall(`/api/categories/${id}`, 'DELETE'); 
            this.toast("Deleted", "success"); 
            await this.loadCategories(); 
            this.renderCategories(); 
            this.loadProducts(); // Category deletion might affect products if they are nulled or blocked
        } catch (e) { 
            this.toast(e.message, "danger"); 
        }
    },

    // ---- Card ripple effect (CSS only) ----
    cardRipple(event, productId) {
        const card = event.currentTarget;
        const rect = card.getBoundingClientRect();
        const x = ((event.clientX - rect.left) / rect.width * 100) + '%';
        const y = ((event.clientY - rect.top) / rect.height * 100) + '%';
        card.style.setProperty('--ripple-x', x);
        card.style.setProperty('--ripple-y', y);
        card.classList.add('ripple');
        setTimeout(() => card.classList.remove('ripple'), 400);
        this.addToCart(productId);
    },

    // ---- Cart with +/- ----
    addToCart(productId) {
        const product = this.state.products.find(p => p.id === productId);
        if (!product || product.quantity <= 0) return this.toast("Out of stock!", "warning");
        const existing = this.state.cart.find(i => i.product_id === productId);
        if (existing) {
            if (existing.quantity >= product.quantity) return this.toast("Stock limit reached", "warning");
            existing.quantity++;
        } else {
            this.state.cart.push({ product_id: product.id, name: product.name, price: product.sell_price, quantity: 1, max_qty: product.quantity });
        }
        this.renderCart();
    },
    changeQty(idx, delta) {
        const item = this.state.cart[idx];
        if (!item) return;
        const newQty = item.quantity + delta;
        if (newQty <= 0) { this.state.cart.splice(idx, 1); }
        else if (newQty > item.max_qty) { return this.toast("Stock limit", "warning"); }
        else { item.quantity = newQty; }
        this.renderCart();
    },
    removeFromCart(idx) { this.state.cart.splice(idx, 1); this.renderCart(); },

    renderCart() {
        if (!this.state.cart.length) {
            this.dom.cartContainer.innerHTML = '<div class="text-center text-muted py-4 small">Cart is empty</div>';
            this.dom.cartSubtotal.textContent = `PKR 0`;
            return;
        }

        const frag = document.createDocumentFragment();
        this.state.cart.forEach((item, idx) => {
            const div = document.createElement('div');
            div.className = 'cart-item px-3 d-flex justify-content-between align-items-center';
            div.innerHTML = `
                <div class="flex-grow-1">
                    <div class="fw-bold small">${item.name}</div>
                    <div class="text-muted small">PKR ${item.price.toLocaleString()} each</div>
                </div>
                <div class="d-flex align-items-center gap-1">
                    <button class="btn btn-sm btn-outline-secondary py-0 px-1" onclick="POS.changeQty(${idx},-1)"><i class="fas fa-minus" style="font-size:10px;"></i></button>
                    <span class="fw-bold px-2">${item.quantity}</span>
                    <button class="btn btn-sm btn-outline-secondary py-0 px-1" onclick="POS.changeQty(${idx},1)"><i class="fas fa-plus" style="font-size:10px;"></i></button>
                    <span class="fw-bold ms-2">PKR ${(item.quantity * item.price).toLocaleString()}</span>
                    <button class="btn btn-sm text-danger ms-1" onclick="POS.removeFromCart(${idx})"><i class="fas fa-times"></i></button>
                </div>`;
            frag.appendChild(div);
        });
        this.dom.cartContainer.innerHTML = '';
        this.dom.cartContainer.appendChild(frag);
        const subtotal = this.state.cart.reduce((s, i) => s + i.quantity * i.price, 0);
        this.dom.cartSubtotal.textContent = `PKR ${subtotal.toLocaleString()}`;
        // Subtotal flash animation
        this.dom.cartSubtotal.classList.remove('subtotal-flash');
        void this.dom.cartSubtotal.offsetWidth; // force reflow
        this.dom.cartSubtotal.classList.add('subtotal-flash');
        // Checkout pulse when cart has items (3 pulses then stops)
        const checkoutBtn = document.querySelector('#cart-panel .btn-primary');
        if (checkoutBtn) {
            checkoutBtn.classList.remove('checkout-pulse');
            if (this.state.cart.length) {
                void checkoutBtn.offsetWidth;
                checkoutBtn.classList.add('checkout-pulse');
            }
        }
    },

    // ---- INSTANT Checkout (Optimistic UI) ----
    openCheckoutModal() {
        if (!this.state.cart.length) return this.toast("Cart is empty", "warning");
        document.getElementById('discount-percent').value = '0';
        document.getElementById('customer-name').value = '';
        this.recalcCheckout();
        this.dom.checkoutModal.show();
    },
    recalcCheckout() {
        const sub = this.state.cart.reduce((s, i) => s + i.quantity * i.price, 0);
        const dp = parseFloat(document.getElementById('discount-percent').value) || 0;
        const disc = sub * (dp / 100);
        const total = sub - disc;
        document.getElementById('finish-subtotal').textContent = `PKR ${sub.toLocaleString()}`;
        document.getElementById('finish-discount').textContent = `-PKR ${disc.toLocaleString()}`;
        document.getElementById('finish-total').textContent = `PKR ${total.toLocaleString()}`;
    },

    newSale() {
        this.state.cart = [];
        this.renderCart();
        document.getElementById('product-search').value = '';
        this.state.searchQuery = '';
        this.renderProducts();
        this.showSection('billing');
        document.getElementById('product-search').focus();
    },

    async processCheckout() {
        if (!this.state.cart.length) return this.toast("Cart is empty — please add products first.", "warning");
        
        // INSTANT lock — prevent double-press
        if (this.state.checkoutInProgress) return;
        this.state.checkoutInProgress = true;

        const checkoutBtn = document.querySelector('#process-checkout-btn');
        const originalText = checkoutBtn ? checkoutBtn.innerText : 'Confirm Sale (F3)';
        if (checkoutBtn) {
            checkoutBtn.disabled = true;
            checkoutBtn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>PROCESSING...';
        }

        const sub = this.state.cart.reduce((s, i) => s + i.quantity * i.price, 0);
        const dp = parseFloat(document.getElementById('discount-percent').value) || 0;
        const disc = sub * (dp / 100);
        const total = sub - disc;

        const payload = {
            customer_name: document.getElementById('customer-name').value.trim() || 'Walking Customer',
            subtotal: sub, discount_percent: dp, discount_amount: disc,
            total_amount: total, cash_received: total, change_amount: 0,
            items: this.state.cart
        };

        try {
            const result = await this.apiCall('/api/checkout', 'POST', payload);
            const saleId = result.data?.id;

            // ★ Always reset cart and close modal on success ★
            this.state.cart = [];
            document.getElementById('customer-name').value = '';
            document.getElementById('discount-percent').value = '0';
            this.renderCart();
            if (this.dom.checkoutModal) this.dom.checkoutModal.hide();

            if (saleId) {
                this.toast("Sale confirmed! Invoice generated.", "success");
                this.triggerThermalPrint(saleId);
            } else {
                this.toast("Sale recorded — invoice ID not returned.", "info");
            }

            // Refresh product stock in background
            this.loadProducts();

        } catch (err) {
            const msg = err.message || 'Checkout failed. Please try again.';
            this.toast(msg, "danger");
        } finally {
            this.state.checkoutInProgress = false;
            if (checkoutBtn) {
                checkoutBtn.disabled = false;
                checkoutBtn.innerText = originalText;
            }
        }
    },

    // ---- Thermal Print (background, non-blocking) ----
    async triggerThermalPrint(saleId) {
        try {
            await this.apiCall(`/api/print-receipt/${saleId}`, 'POST');
        } catch (e) {
            // Silently fail — printing should never block UX
            console.warn('Thermal print failed:', e.message);
        }
    },

    // ---- Receipt for Sales History viewing ----
    showReceipt(sale) {
        document.getElementById('r-id').textContent = sale.id;
        document.getElementById('r-customer').textContent = sale.customer_name || 'Walking Customer';
        document.getElementById('r-datetime').textContent = this.pktTime(sale.date_time);

        // Structured item table
        let itemsHtml = `<table style="width:100%;border-collapse:collapse;font-size:0.78rem;">
            <thead><tr style="border-bottom:1px solid rgba(var(--neon-rgb),0.15);">
                <th style="text-align:left;padding:4px 0;color:var(--neon);font-size:0.7rem;text-transform:uppercase;">Item</th>
                <th style="text-align:center;padding:4px 0;color:var(--neon);font-size:0.7rem;">Qty</th>
                <th style="text-align:right;padding:4px 0;color:var(--neon);font-size:0.7rem;">Amount</th>
            </tr></thead><tbody>`;
        (sale.items || []).forEach(i => {
            itemsHtml += `<tr style="border-bottom:1px solid rgba(238,238,238,0.04);">
                <td style="padding:5px 0;color:#eee;">${i.product_name || i.name || ''}</td>
                <td style="text-align:center;padding:5px 0;color:#aaa;">${i.quantity} × ${i.price}</td>
                <td style="text-align:right;padding:5px 0;color:#eee;font-weight:600;">${(i.quantity * i.price).toLocaleString()}</td>
            </tr>`;
        });
        itemsHtml += '</tbody></table>';
        document.getElementById('receipt-items').innerHTML = itemsHtml;

        // Totals with neon highlight
        let totals = '';
        if (sale.discount_amount > 0) {
            totals += `<div style="display:flex;justify-content:space-between;font-size:0.8rem;padding:2px 0;color:#aaa;"><span>Subtotal</span><span>PKR ${sale.subtotal.toFixed(0)}</span></div>`;
            totals += `<div style="display:flex;justify-content:space-between;font-size:0.8rem;padding:2px 0;color:#ff6666;"><span>Discount (${sale.discount_percent}%)</span><span>-${sale.discount_amount.toFixed(0)}</span></div>`;
        }
        totals += `<div style="display:flex;justify-content:space-between;font-size:1.05rem;font-weight:800;padding:8px 10px;margin-top:6px;background:rgba(var(--neon-rgb),0.08);border:1px solid rgba(var(--neon-rgb),0.2);border-radius:6px;color:var(--neon);">
            <span>TOTAL</span><span>PKR ${sale.total_amount.toFixed(0)}</span>
        </div>`;
        document.getElementById('receipt-totals').innerHTML = totals;

        new bootstrap.Modal(document.getElementById('receiptModal')).show();
    },

    printReceipt() {
        const content = document.getElementById('receipt-printable').innerHTML;
        const win = window.open('', '_blank', 'width=300,height=600');
        win.document.write(`<html><head><style>
            body{font-family:monospace;font-size:12px;width:58mm;margin:0 auto;padding:4mm;}
            .fw-bold{font-weight:bold;} .small{font-size:10px;} .text-muted{color:#666;}
            hr{border:none;border-top:1px dashed #000;margin:4px 0;}
            .d-flex{display:flex;} .justify-content-between{justify-content:space-between;}
            .mb-1{margin-bottom:2px;} .mb-2{margin-bottom:4px;} .mt-2{margin-top:4px;}
            .text-center{text-align:center;} .text-start{text-align:left;}
            @media print{@page{size:58mm auto;margin:0;}}
        </style></head><body>${content}</body></html>`);
        win.document.close();
        setTimeout(() => { win.print(); win.close(); }, 250);
    },

    async viewReceipt(id) {
        try { const r = await this.apiCall(`/api/sales/${id}`); this.showReceipt(r.data); }
        catch (e) { this.toast("Failed to load receipt", "danger"); }
    },

    // ---- Dashboard with countup + Reset ----
    countUp(el, target, prefix = '', duration = 800) {
        const start = performance.now();
        const step = (now) => {
            const progress = Math.min((now - start) / duration, 1);
            const eased = 1 - Math.pow(1 - progress, 3);
            const val = Math.round(eased * target);
            el.textContent = prefix + val.toLocaleString();
            if (progress < 1) requestAnimationFrame(step);
        };
        requestAnimationFrame(step);
    },

    async loadDashboard() {
        try {
            const r = await this.apiCall('/api/dashboard/stats');
            const d = r.data;
            this._renderDashboardStats(d);
        } catch (e) { this.toast("Dashboard error", "danger"); }
    },

    _renderApplyOffset(d) {
        // Persistent Reset: Subtract offset from server data
        const off = this.state.dashboardOffset;
        return {
            ...d,
            today_revenue: Math.max(0, (d.today_revenue || 0) - (off.today_revenue || 0)),
            today_profit: Math.max(0, (d.today_profit || 0) - (off.today_profit || 0)),
            today_transactions: Math.max(0, (d.today_transactions || 0) - (off.today_transactions || 0)),
            total_profit: Math.max(0, (d.total_profit || 0) - (off.total_profit || 0)),
            // Filter top products if needed, but usually reset just zeroes scalars
            top_products_today: (d.today_transactions || 0) > (off.today_transactions || 0) ? d.top_products_today : []
        };
    },

    _renderDashboardStats(raw_d) {
        const d = this._renderApplyOffset(raw_d);
        document.getElementById('stats-grid').innerHTML = `
            <div class="col-md-3 col-6"><div class="card border-0 bg-primary text-white"><div class="card-body">
                <h2 class="fw-bold mb-0 countup" data-target="${d.today_revenue || 0}" data-prefix="PKR ">PKR 0</h2><p class="mb-0 opacity-75">Today's Revenue</p>
            </div></div></div>
            <div class="col-md-3 col-6"><div class="card border-0 bg-success text-white"><div class="card-body">
                <h2 class="fw-bold mb-0 countup" data-target="${d.today_profit || 0}" data-prefix="PKR ">PKR 0</h2><p class="mb-0 opacity-75">Today's Profit</p>
            </div></div></div>
            <div class="col-md-2 col-6"><div class="card border-0 bg-info text-white"><div class="card-body">
                <h2 class="fw-bold mb-0 countup" data-target="${d.today_transactions || 0}" data-prefix="">0</h2><p class="mb-0 opacity-75">Sales Today</p>
            </div></div></div>
            <div class="col-md-2 col-6"><div class="card border-0 bg-warning text-white"><div class="card-body">
                <h2 class="fw-bold mb-0 countup" data-target="${d.low_stock_count || 0}" data-prefix="">0</h2><p class="mb-0 opacity-75">Low Stock</p>
            </div></div></div>
            <div class="col-md-2 col-6"><div class="card border-0 bg-danger text-white"><div class="card-body">
                <h2 class="fw-bold mb-0 countup" data-target="${d.total_profit || 0}" data-prefix="PKR ">PKR 0</h2><p class="mb-0 opacity-75">All-Time Profit</p>
            </div></div></div>`;
        // Trigger countup animations
        document.querySelectorAll('.countup').forEach(el => {
            this.countUp(el, parseInt(el.dataset.target) || 0, el.dataset.prefix || '', 800);
        });

        document.getElementById('top-products-list').innerHTML = (d.top_products_today || []).length
            ? d.top_products_today.map(p => `<div class="d-flex justify-content-between mb-2"><span>${p.name}</span><span class="badge bg-light text-dark">${p.sold} sold</span></div>`).join('')
            : '<p class="text-muted mb-0">No sales yet today.</p>';

        const low = this.state.products.filter(p => p.quantity <= (p.low_stock_threshold || 10));
        document.getElementById('low-stock-list').innerHTML = low.length
            ? low.map(p => `<div class="d-flex justify-content-between align-items-center mb-2"><span>${p.name}</span><span class="stock-badge stock-low">${p.quantity} left</span></div>`).join('')
            : '<p class="text-success mb-0"><i class="fas fa-check-circle me-1"></i>All stock OK.</p>';
    },

    async resetDashboard() {
        try {
            const r = await this.apiCall('/api/dashboard/stats');
            const current = r.data;
            this.state.dashboardOffset = {
                today_revenue: current.today_revenue || 0,
                today_profit: current.today_profit || 0,
                today_transactions: current.today_transactions || 0,
                total_profit: current.total_profit || 0,
                reset_timestamp: new Date().toISOString()
            };
            localStorage.setItem('dashboard_offset', JSON.stringify(this.state.dashboardOffset));
            this._renderDashboardStats(current);
            this.toast("Dashboard metrics permanently reset", "success");
        } catch (e) { this.toast("Reset failed", "danger"); }
    },

    // ---- Sales History ----
    async loadSalesHistory() {
        try {
            const r = await this.apiCall('/api/sales');
            document.getElementById('sales-table-body').innerHTML = (r.data || []).map(s => `
                <tr>
                    <td class="fw-bold">#${s.id}</td>
                    <td>${this.pktTime(s.date_time)}</td>
                    <td>${s.customer_name || 'Walking Customer'}</td>
                    <td>${(s.items || []).length}</td>
                    <td class="text-end fw-bold">PKR ${(s.total_amount || 0).toLocaleString()}</td>
                    <td class="text-center">

                        <button class="btn btn-sm btn-outline-primary" onclick="POS.viewReceipt(${s.id})" title="Quick View"><i class="fas fa-eye"></i></button>
                    </td>
                </tr>
            `).join('') || '<tr><td colspan="6" class="text-center text-muted py-4">No sales.</td></tr>';
        } catch (e) { this.toast("Error loading sales", "danger"); }
    },

    // ---- Product CRUD ----
    openProductModal(id = null) {
        const catSel = document.getElementById('p-category');
        catSel.innerHTML = this.state.categories.map(c => `<option value="${c.id}">${c.name}</option>`).join('');
        if (id) {
            const p = this.state.products.find(x => x.id === id);
            document.getElementById('productModalTitle').textContent = "Edit Product";
            document.getElementById('p-id').value = p.id;
            document.getElementById('p-name').value = p.name;
            document.getElementById('p-brand').value = p.brand || '';
            document.getElementById('p-model').value = p.model_number || '';
            document.getElementById('p-barcode').value = p.barcode;
            document.getElementById('p-category').value = p.category_id;
            document.getElementById('p-buy').value = p.buy_price;
            document.getElementById('p-sell').value = p.sell_price;
            document.getElementById('p-qty').value = p.quantity;
            document.getElementById('p-alert').value = p.low_stock_threshold;
        } else {
            document.getElementById('productModalTitle').textContent = "Add Product";
            document.getElementById('product-form').reset();
            document.getElementById('p-id').value = '';
        }
        new bootstrap.Modal(document.getElementById('productModal')).show();
    },
    async saveProduct() {
        const id = document.getElementById('p-id').value;
        const nameVal = document.getElementById('p-name').value.trim();
        if (!nameVal) return this.toast("Product name is required.", "warning");
        const payload = {
            name: nameVal,
            brand: document.getElementById('p-brand').value.trim(),
            model_number: document.getElementById('p-model').value.trim(),
            barcode: document.getElementById('p-barcode').value.trim(),
            category_id: parseInt(document.getElementById('p-category').value),
            buy_price: parseFloat(document.getElementById('p-buy').value) || 0,
            sell_price: parseFloat(document.getElementById('p-sell').value) || 0,
            quantity: parseInt(document.getElementById('p-qty').value) || 0,
            low_stock_threshold: parseInt(document.getElementById('p-alert').value) || 5
        };
        const btn = document.querySelector('#productModal .btn-primary');
        try {
            if (btn) { btn.disabled = true; btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Saving...'; }
            await this.apiCall(id ? `/api/products/${id}` : '/api/products', id ? 'PUT' : 'POST', payload);
            this.toast(`Product ${id ? 'updated' : 'added'} successfully!`, "success");
            bootstrap.Modal.getInstance(document.getElementById('productModal')).hide();
            await this.loadProducts();
            this.renderProductTable();
        } catch (e) {
            // Friendly message for 409 conflicts
            const msg = (e.status === 409)
                ? 'A product with this name or barcode already exists.'
                : (e.message || 'Failed to save product.');
            this.toast(msg, "danger");
        } finally {
            if (btn) { btn.disabled = false; btn.innerHTML = 'SAVE PRODUCT'; }
        }
    },
    editProduct(id) { this.openProductModal(id); },
    async deleteProduct(id) {
        if (!confirm("Delete this product?")) return;
        try { 
            await this.apiCall(`/api/products/${id}`, 'DELETE'); 
            this.toast("Deleted", "success"); 
            await this.loadProducts(); 
            this.renderProductTable(); 
        } catch (e) { 
            this.toast(e.message, "danger"); 
        }
    },

    // ---- Import / Export ----
    showImportModal() {
        document.getElementById('csv-file-input').value = '';
        document.getElementById('import-result').classList.add('d-none');
        new bootstrap.Modal(document.getElementById('importModal')).show();
    },
    async importCSV() {
        const fi = document.getElementById('csv-file-input');
        if (!fi.files.length) return this.toast("Select a CSV file", "warning");
        const btn = document.getElementById('import-btn');
        btn.disabled = true;
        btn.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Importing...';

        const fd = new FormData();
        fd.append('file', fi.files[0]);
        try {
            const csrf = document.querySelector('meta[name="csrf-token"]')?.content;
            const res = await fetch('/api/products/import-csv', {
                method: 'POST',
                headers: csrf ? { 'X-CSRFToken': csrf } : {},
                body: fd
            });
            const json = await res.json();
            const el = document.getElementById('import-result');
            el.classList.remove('d-none');
            if (json.success) {
                el.className = 'alert alert-success small';
                el.innerHTML = `<strong>${json.message}</strong>`;
                if (json.data?.skipped?.length) {
                    el.innerHTML += '<br><small class="text-muted">' + json.data.skipped.join('<br>') + '</small>';
                }
                await this.loadProducts();
                await this.loadCategories();
                this.renderProductTable();
                this.toast(json.message, "success");
            } else {
                el.className = 'alert alert-danger small';
                el.textContent = json.error || 'Import failed';
            }
        } catch (e) { this.toast("Import failed: " + e.message, "error"); }
        finally { btn.disabled = false; btn.innerHTML = '<i class="fas fa-upload me-2"></i>IMPORT'; }
    },
    exportCSV() { window.location.href = '/api/products/export-csv'; },
    exportPDF() { window.location.href = '/api/products/export-pdf'; },

    // ---- Helpers ----
    debounce(fn, ms) { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; },
    toast(msg, type = 'success') {
        const typeMap = { error: 'danger', info: 'info' };
        const bgClass = typeMap[type] || type;
        const t = document.createElement('div');
        t.className = `toast align-items-center text-white bg-${bgClass} border-0 show`;
        t.setAttribute('role', 'alert');
        t.innerHTML = `<div class="d-flex"><div class="toast-body fw-semibold">${msg}</div><button class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast"></button></div>`;
        this.dom.toastContainer.appendChild(t);
        // Animate in, then auto-remove after 3 seconds
        setTimeout(() => {
            t.style.transition = 'opacity 0.3s ease';
            t.style.opacity = '0';
            setTimeout(() => t.remove(), 300);
        }, 3000);
    }
};

document.addEventListener('DOMContentLoaded', () => POS.init());

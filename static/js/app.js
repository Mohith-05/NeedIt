/* EasyBuy — Full Frontend JS */

// ── State ─────────────────────────────────────────────────────────────────────
let currentCat  = 'All';
let currentSort = 'featured';
let chatHistory = [];
let wishlistIds = new Set();
let selectedStars = 0;

const CHAT_CHIPS = [
  'Show me headphones',
  'Add Sony headphones to cart',
  'Show my cart',
  'Best laptops under ₹50k',
  'Show my orders',
  'Filter electronics',
];

// ── Init ──────────────────────────────────────────────────────────────────────
// ── Init ──────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  checkMe();
  loadProducts();
  startCountdown();
  setupSearch();
  syncCartBadge();
});

// ── Auth ──────────────────────────────────────────────────────────────────────
async function checkMe() {
  const res  = await fetch('/api/me');
  const data = await res.json();
  if (data.logged_in) {
    setLoggedIn(data.name, data.role);
    loadWishlistIds();
  }
}

function setLoggedIn(name, role) {
  document.getElementById('authArea')?.classList.add('hidden');
  document.getElementById('userArea')?.classList.remove('hidden');
  document.getElementById('userName').textContent = `Hi, ${name}`;
  if (role === 'admin') {
    document.getElementById('adminBtn')?.style && (document.getElementById('adminBtn').style.display = '');
  }
}

function showAuthModal(mode) {
  document.getElementById('authModal').classList.remove('hidden');
  document.getElementById('loginForm').classList.toggle('hidden', mode !== 'login');
  document.getElementById('registerForm').classList.toggle('hidden', mode !== 'register');
}

function closeAuthModal(e) {
  if (!e || e.target.id === 'authModal') {
    document.getElementById('authModal').classList.add('hidden');
  }
}

async function doLogin() {
  const email = document.getElementById('loginEmail').value.trim();
  const pwd   = document.getElementById('loginPwd').value;
  if (!email || !pwd) {
    document.getElementById('loginErr').textContent = 'Please fill all fields';
    return;
  }
  try {
    const res  = await fetch('/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ email: email, password: pwd }),
    });
    const data = await res.json();
    if (data.success) {
      setLoggedIn(data.name, data.role);
      loadWishlistIds();
      closeAuthModal();
      showToast(`✓ Welcome back, ${data.name}!`);
    } else {
      document.getElementById('loginErr').textContent = data.message;
    }
  } catch(e) {
    document.getElementById('loginErr').textContent = 'Connection error. Try again.';
  }
}

async function doRegister() {
  const name  = document.getElementById('regName').value.trim();
  const email = document.getElementById('regEmail').value.trim();
  const pwd   = document.getElementById('regPwd').value;
  if (!name || !email || !pwd) {
    document.getElementById('regErr').textContent = 'Please fill all fields';
    return;
  }
  try {
    const res  = await fetch('/register', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: name, email: email, password: pwd }),
    });
    const data = await res.json();
    if (data.success) {
      setLoggedIn(data.name, 'user');
      closeAuthModal();
      showToast(`✓ Welcome to NeedIt, ${data.name}!`);
    } else {
      document.getElementById('regErr').textContent = data.message;
    }
  } catch(e) {
    document.getElementById('regErr').textContent = 'Connection error. Try again.';
  }
}

async function doLogout() {
  await fetch('/logout', { method: 'POST' });
  document.getElementById('authArea')?.classList.remove('hidden');
  document.getElementById('userArea')?.classList.add('hidden');
  document.getElementById('adminBtn').style.display = 'none';
  wishlistIds.clear();
  showToast('Logged out successfully');
  showSection('home');
}

// ── Image Helper ──────────────────────────────────────────────────────────────
function productImage(p) {
  if (p.has_image) {
    return `<img src="/static/images/products/${p.image}" alt="${p.name}" onerror="this.parentElement.innerHTML='${p.emoji}'"/>`;
  }
  return p.emoji;
}

// ── Products ──────────────────────────────────────────────────────────────────
async function loadProducts(cat = 'All', query = '', sort = 'featured', minP = '', maxP = '') {
  const params = new URLSearchParams({ category: cat, q: query, sort });
  if (minP) params.set('min_price', minP);
  if (maxP) params.set('max_price', maxP);
  const res = await fetch(`/api/products?${params}`);
  const products = await res.json();
  renderProducts(products);
  document.getElementById('sectionLabel').textContent = cat === 'All' ? 'Featured Products' : cat;
}

function renderProducts(products) {
  const grid = document.getElementById('productGrid');
  if (!products.length) {
    grid.innerHTML = '<p style="padding:2rem;color:var(--muted)">No products found.</p>';
    return;
  }
  grid.innerHTML = products.map(p => {
    const inWL  = wishlistIds.has(p.id);
    return `
    <div class="product-card" onclick="viewProduct(${p.id})">
      ${p.badge ? `<div class="p-badge ${p.badge==='New'?'new-badge':''}">${p.badge}</div>` : ''}
      <button class="p-wish ${inWL ? 'wishlisted' : ''}" onclick="toggleWishlist(event,${p.id})">${inWL ? '♥' : '♡'}</button>
      <div class="p-img"><img src="${p.image}" alt="${p.name}" style="width:100%;height:100%;object-fit:cover" onerror="this.style.display='none'"/></div>
      <div class="p-info">
        <div class="p-brand">${p.brand}</div>
        <div class="p-name">${p.name}</div>
        <div class="p-stars">${stars(p.rating)} <span>(${(p.reviews||0).toLocaleString('en-IN')})</span></div>
        ${p.prime ? '<div class="p-prime">✓ Prime — Free Delivery</div>' : ''}
        <div class="p-price-row">
          <div class="p-price">₹${p.price.toLocaleString('en-IN')}</div>
          ${p.old_price ? `<div class="p-old">₹${p.old_price.toLocaleString('en-IN')}</div><div class="p-disc">-${p.discount}%</div>` : ''}
        </div>
        <button class="btn-cart" onclick="addToCart(event,${p.id},'${esc(p.name)}')">Add to Cart</button>
      </div>
    </div>`;
  }).join('');
}

function stars(r) {
  const f = Math.round(r||0);
  return '★'.repeat(f) + '☆'.repeat(5 - f);
}
function esc(s) { return String(s).replace(/'/g, "\\'").substring(0, 40); }

// ── Filters ───────────────────────────────────────────────────────────────────
function filterCat(cat) {
  currentCat = cat;
  document.querySelectorAll('.cat-pill').forEach(el => {
    el.classList.toggle('active', el.textContent.trim().includes(cat));
  });
  applyFilters();
  document.getElementById('productsSection')?.scrollIntoView({ behavior: 'smooth' });
}

function applyFilters() {
  currentSort = document.getElementById('sortSelect')?.value || 'featured';
  const minP  = document.getElementById('minPrice')?.value || '';
  const maxP  = document.getElementById('maxPrice')?.value || '';
  const q     = document.getElementById('searchInput')?.value || '';
  loadProducts(currentCat, q, currentSort, minP, maxP);
}

function scrollTo(id) { document.getElementById(id)?.scrollIntoView({ behavior: 'smooth' }); }

// ── Search ────────────────────────────────────────────────────────────────────
function setupSearch() {
  const input   = document.getElementById('searchInput');
  const suggest = document.getElementById('searchSuggest');
  if (!input) return;
  let timer;
  input.addEventListener('input', () => {
    clearTimeout(timer);
    const q = input.value.trim();
    if (q.length < 2) { suggest.innerHTML = ''; return; }
    timer = setTimeout(async () => {
      const res   = await fetch(`/api/search_suggestions?q=${encodeURIComponent(q)}`);
      const items = await res.json();
      suggest.innerHTML = items.map(s =>
        `<div class="suggest-item" onclick="pickSuggest('${esc(s)}')">${s}</div>`
      ).join('');
    }, 250);
  });
  document.addEventListener('click', e => {
    if (!e.target.closest('.nav-search')) suggest.innerHTML = '';
  });
  input.addEventListener('keydown', e => { if (e.key === 'Enter') doSearch(); });
}

function pickSuggest(val) {
  document.getElementById('searchInput').value = val;
  document.getElementById('searchSuggest').innerHTML = '';
  doSearch();
}

function doSearch() { applyFilters(); }

// ── Cart ──────────────────────────────────────────────────────────────────────
async function addToCart(event, pid, name) {
  if (event) event.stopPropagation();
  const res  = await fetch('/api/cart', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_id: pid, action: 'add' }),
  });
  const data = await res.json();
  document.getElementById('cartBadge').textContent = data.count;
  showToast(`✓ "${name}…" added to cart`);
}

async function syncCartBadge() {
  const res  = await fetch('/api/cart');
  const data = await res.json();
  document.getElementById('cartBadge').textContent = data.count;
}

async function loadCart() {
  const res  = await fetch('/api/cart');
  const data = await res.json();
  document.getElementById('cartBadge').textContent = data.count;
  const el = document.getElementById('cartContent');
  if (!data.items?.length) {
    el.innerHTML = `<div style="padding:3rem;text-align:center;color:var(--muted)">
      <div style="font-size:3rem;margin-bottom:1rem">🛒</div>
      <p>Your cart is empty.</p>
      <button class="btn-primary" style="margin-top:1rem" onclick="showSection('home')">Shop Now</button>
    </div>`;
    return;
  }
  el.innerHTML = `
    <div class="cart-items-card">
      <h3 style="font-family:var(--font-head);margin-bottom:1rem">Cart (${data.count} items)</h3>
      ${data.items.map(item => `
        <div class="cart-item">
          <div class="cart-item-img">${item.has_image ? `<img src="/static/images/products/${item.image}" onerror="this.parentElement.textContent='${item.emoji}'"/>` : item.emoji}</div>
          <div class="cart-item-info">
            <strong>${item.name}</strong>
            <small>${item.brand} · ${item.prime ? '✓ Prime' : 'Standard'}</small>
          </div>
          <div>
            <div class="cart-item-price">₹${item.subtotal.toLocaleString('en-IN')}</div>
            <div class="qty-row">
              <button class="qty-btn" onclick="changeQty(${item.id},'remove')">−</button>
              <span class="qty-val">${item.qty}</span>
              <button class="qty-btn" onclick="changeQty(${item.id},'add')">+</button>
              <button class="remove-btn" onclick="changeQty(${item.id},'delete')">Remove</button>
            </div>
          </div>
        </div>`).join('')}
    </div>
    <div class="cart-summary">
      <h3>Order Summary</h3>
      <div class="summary-row"><span>Subtotal</span><span>₹${data.total.toLocaleString('en-IN')}</span></div>
      <div class="summary-row"><span>GST (18%)</span><span>₹${Math.round(data.total*.18).toLocaleString('en-IN')}</span></div>
      <div class="summary-row"><span>Delivery</span><span style="color:var(--teal)">FREE</span></div>
      <div class="summary-total">
        <span>Total</span>
        <span>₹${Math.round(data.total*1.18).toLocaleString('en-IN')}</span>
      </div>
      <button class="checkout-btn" onclick="openCheckout(${Math.round(data.total*1.18)})">Proceed to Checkout →</button>
      <p style="font-size:.72rem;color:var(--muted);text-align:center;margin-top:.75rem">🔒 Secure · 10-day returns · GST included</p>
    </div>`;
}

async function changeQty(pid, action) {
  await fetch('/api/cart', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_id: pid, action }),
  });
  syncCartBadge();
  loadCart();
}

function openCheckout(total) {
  const box = document.getElementById('checkoutBox');
  box.innerHTML = `
    <div style="padding:1.75rem">
      <button class="modal-close" onclick="closeCheckout()">✕</button>
      <h2 style="font-family:var(--font-head);margin-bottom:1.25rem">Complete Order</h2>
      <div style="margin-bottom:.85rem">
        <label style="font-size:.82rem;font-weight:500;color:var(--muted);display:block;margin-bottom:.3rem">Full Name</label>
        <input id="chkName" type="text" placeholder="Your Name"
          style="width:100%;border:1.5px solid var(--border);border-radius:8px;padding:.55rem .8rem;font-size:.9rem;outline:none"/>
      </div>
      <div style="margin-bottom:.85rem">
        <label style="font-size:.82rem;font-weight:500;color:var(--muted);display:block;margin-bottom:.3rem">Phone Number</label>
        <input id="chkPhone" type="text" placeholder="10-digit mobile number"
          style="width:100%;border:1.5px solid var(--border);border-radius:8px;padding:.55rem .8rem;font-size:.9rem;outline:none"/>
      </div>
      <div style="margin-bottom:.85rem">
        <label style="font-size:.82rem;font-weight:500;color:var(--muted);display:block;margin-bottom:.3rem">Delivery Address</label>
        <textarea id="deliveryAddress" rows="3"
          style="width:100%;border:1.5px solid var(--border);border-radius:8px;padding:.55rem .8rem;font-size:.9rem;outline:none;font-family:var(--font-body);resize:none"
          placeholder="House No, Street, Area, City, PIN…"></textarea>
      </div>
      <div style="background:#f0fdf4;border:1px solid #86efac;border-radius:8px;padding:.75rem 1rem;font-size:.85rem;color:#166534;margin-bottom:1.25rem">
        Total to pay: <strong>₹${total.toLocaleString('en-IN')}</strong>
      </div>
      <button class="btn-primary" style="width:100%;padding:.75rem;font-size:1rem;margin-bottom:.65rem" onclick="doPayment(${total})">
        Pay with Razorpay →
      </button>
      <button style="width:100%;padding:.65rem;background:none;border:1.5px solid var(--border);border-radius:8px;font-size:.9rem;cursor:pointer;font-family:var(--font-body)" onclick="doDemoCheckout()">
        Demo Checkout (No Payment)
      </button>
    </div>`;
  document.getElementById('checkoutOverlay').classList.remove('hidden');
}

function closeCheckout(event) {
  if (!event || event.target.id === 'checkoutOverlay') {
    document.getElementById('checkoutOverlay').classList.add('hidden');
  }
}

async function doPayment(total) {
  const address = document.getElementById('deliveryAddress')?.value || '';
  const res  = await fetch('/api/create_order', { method: 'POST' });
  const data = await res.json();

  if (data.demo || !RAZORPAY_KEY || RAZORPAY_KEY === 'your-razorpay-key-id') {
    doDemoCheckout(); return;
  }

  const options = {
    key:      RAZORPAY_KEY,
    amount:   data.amount,
    currency: 'INR',
    name:     'EasyBuy',
    description: 'Make It Happen',
    order_id: data.order_id,
    handler: async (response) => {
      const verify = await fetch('/api/verify_payment', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ ...response, address }),
      });
      const vdata = await verify.json();
      closeCheckout();
      showToast(`✓ Order #${vdata.order_id} placed!`);
      syncCartBadge();
      setTimeout(() => showSection('orders'), 1500);
    },
    prefill: { name: '', email: '' },
    theme: { color: '#f5a623' },
  };
  new Razorpay(options).open();
}

async function doDemoCheckout() {
  const address = document.getElementById('deliveryAddress')?.value || 'Demo address';
  const res  = await fetch('/api/verify_payment', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ razorpay_payment_id: 'DEMO', razorpay_order_id: 'DEMO', address }),
  });
  const data = await res.json();
  closeCheckout();
  if (data.success) {
    showToast(`✓ Order #${data.order_id} placed! Total: ₹${data.total.toLocaleString('en-IN')}`);
    syncCartBadge();
    setTimeout(() => showSection('orders'), 1500);
  }
}

// ── Wishlist ──────────────────────────────────────────────────────────────────
async function loadWishlistIds() {
  try {
    const res = await fetch('/api/wishlist/ids');
    if (res.ok) {
      const ids = await res.json();
      wishlistIds = new Set(ids);
    }
  } catch(e) {}
}

async function toggleWishlist(event, pid) {
  event.stopPropagation();
  const res  = await fetch('/api/wishlist', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ product_id: pid }),
  });
  if (res.status === 401) { window.location.href = '/login'; return; }
  const data = await res.json();
  if (data.status === 'added') { wishlistIds.add(pid); showToast('❤️ Added to Wishlist!'); }
  else { wishlistIds.delete(pid); showToast('Removed from Wishlist'); }
  loadProducts(currentCat, '', currentSort);
}

async function loadWishlist() {
  const res  = await fetch('/api/wishlist');
  if (res.status === 401) {
    document.getElementById('wishlistContent').innerHTML =
      '<p style="padding:2rem;text-align:center">Please <a href="/login" style="color:var(--teal)">login</a> to view your wishlist.</p>';
    return;
  }
  const data = await res.json();
  const el = document.getElementById('wishlistContent');
  if (!data.items?.length) {
    el.innerHTML = '<p style="text-align:center;color:var(--muted);padding:2rem">Your wishlist is empty.</p>';
    return;
  }
  el.innerHTML = data.items.map(p => `
    <div class="product-card" onclick="viewProduct(${p.id})">
      <div class="p-img">${productImage(p)}</div>
      <div class="p-info">
        <div class="p-brand">${p.brand}</div>
        <div class="p-name">${p.name}</div>
        <div class="p-price-row"><div class="p-price">₹${p.price.toLocaleString('en-IN')}</div></div>
        <button class="btn-cart" onclick="addToCart(event,${p.id},'${esc(p.name)}')">Add to Cart</button>
      </div>
    </div>`).join('');
}

function goWishlist() {
  showSection('wishlist');
}

// ── Orders ────────────────────────────────────────────────────────────────────
async function loadOrders() {
  const res = await fetch('/api/orders');
  if (res.status === 401) {
    document.getElementById('ordersContent').innerHTML =
      '<p style="padding:2rem;text-align:center">Please <a href="/login" style="color:var(--teal)">login</a> to view orders.</p>';
    return;
  }
  const orders = await res.json();
  const el = document.getElementById('ordersContent');
  if (!orders.length) {
    el.innerHTML = '<p style="text-align:center;color:var(--muted);padding:2rem">No orders yet.</p>';
    return;
  }
  el.innerHTML = orders.map(o => {
    let items = [];
    try { items = JSON.parse(o.items); } catch(e) {}
    return `
    <div class="order-card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:.5rem">
        <h3>Order #${o.id}</h3>
        <span class="order-status">${o.status}</span>
      </div>
      <p style="font-size:.83rem;color:var(--muted)">📅 ${new Date(o.created).toLocaleString('en-IN')}</p>
      <p style="font-size:.83rem;color:var(--muted);margin-top:.25rem">📍 ${o.address || 'N/A'}</p>
      <div style="margin:.75rem 0;font-size:.83rem;color:var(--muted)">${items.map(i=>`${i.name} × ${i.qty}`).join(', ')}</div>
      <p style="font-weight:700;font-size:1rem">Total: ₹${(o.total||0).toLocaleString('en-IN')}</p>
    </div>`}).join('');
}

// ── Profile ───────────────────────────────────────────────────────────────────
async function loadProfile() {
  const res = await fetch('/api/profile');
  if (res.status === 401) {
    document.getElementById('profileContent').innerHTML =
      '<p style="padding:2rem;text-align:center">Please <a href="/login" style="color:var(--teal)">login</a>.</p>';
    return;
  }
  const p  = await res.json();
  document.getElementById('profileContent').innerHTML = `
    <div class="profile-card">
      <h3>My Profile</h3>
      <div class="form-group"><label>Full Name</label><input id="pName" value="${p.name||''}"/></div>
      <div class="form-group"><label>Email</label><input value="${p.email||''}" disabled style="background:#f5f5f3"/></div>
      <div class="form-group"><label>Phone</label><input id="pPhone" value="${p.phone||''}" placeholder="+91 9876543210"/></div>
      <div class="form-group"><label>Delivery Address</label><textarea id="pAddress" rows="3" style="width:100%;border:1.5px solid var(--border);border-radius:8px;padding:.55rem .8rem;font-size:.9rem;outline:none;font-family:var(--font-body)">${p.address||''}</textarea></div>
      <button class="btn-primary" onclick="saveProfile()">Save Changes</button>
    </div>`;
}

async function saveProfile() {
  const res = await fetch('/api/profile', {
    method: 'PUT', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name:    document.getElementById('pName').value,
      phone:   document.getElementById('pPhone').value,
      address: document.getElementById('pAddress').value,
    }),
  });
  if (res.ok) showToast('✓ Profile saved!');
}

// ── Admin ─────────────────────────────────────────────────────────────────────
async function loadAdmin() {
  const [statsRes, prodsRes] = await Promise.all([
    fetch('/api/admin/stats'),
    fetch('/api/products'),
  ]);
  const stats = await statsRes.json();
  const prods = await prodsRes.json();
  const el = document.getElementById('adminContent');
  el.innerHTML = `
    <div class="admin-stats">
      <div class="stat-card"><strong>${stats.products}</strong><small>Products</small></div>
      <div class="stat-card"><strong>${stats.orders}</strong><small>Orders</small></div>
      <div class="stat-card"><strong>${stats.users}</strong><small>Users</small></div>
      <div class="stat-card"><strong>₹${(stats.revenue||0).toLocaleString('en-IN')}</strong><small>Revenue</small></div>
    </div>
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:1rem">
      <h3 style="font-family:var(--font-head)">Products</h3>
      <button class="btn-primary" onclick="showAddProduct()">+ Add Product</button>
    </div>
    <div style="overflow-x:auto">
    <table class="admin-table">
      <thead><tr><th>ID</th><th>Image</th><th>Name</th><th>Category</th><th>Price</th><th>Stock</th><th>Actions</th></tr></thead>
      <tbody>
        ${prods.map(p=>`
          <tr>
            <td>${p.id}</td>
            <td>
              <div style="width:40px;height:40px;background:var(--bg);border-radius:6px;display:flex;align-items:center;justify-content:center;font-size:1.3rem;overflow:hidden">
                ${p.has_image ? `<img src="/static/images/products/${p.image}" style="width:100%;height:100%;object-fit:cover" onerror="this.parentElement.textContent='${p.emoji}'"/>` : p.emoji}
              </div>
            </td>
            <td style="max-width:200px">${p.name}</td>
            <td>${p.category}</td>
            <td>₹${p.price.toLocaleString('en-IN')}</td>
            <td>${p.stock}</td>
            <td>
              <div class="admin-actions">
                <label class="btn-upload">
                  📷 Upload
                  <input type="file" class="upload-input" accept="image/*" onchange="uploadImage(${p.id},this)"/>
                </label>
                <button class="btn-edit" onclick="editProduct(${p.id})">Edit</button>
                <button class="btn-delete" onclick="deleteProduct(${p.id})">Del</button>
              </div>
            </td>
          </tr>`).join('')}
      </tbody>
    </table>
    </div>`;
}

async function uploadImage(pid, input) {
  const file = input.files[0];
  if (!file) return;
  const fd = new FormData();
  fd.append('image', file);
  const res = await fetch(`/api/product/${pid}/upload`, { method: 'POST', body: fd });
  const data = await res.json();
  if (data.success) { showToast('✓ Image uploaded!'); loadAdmin(); }
  else showToast('Upload failed: ' + (data.error||''));
}

function showAddProduct() {
  const box = document.getElementById('modalBox');
  box.innerHTML = `
    <div style="padding:1.75rem">
      <button class="modal-close" onclick="closeModal()">✕</button>
      <h2 style="font-family:var(--font-head);margin-bottom:1.25rem">Add Product</h2>
      ${['name','brand','category','price','old_price','stock','emoji','badge'].map(f=>`
        <div class="form-group"><label>${f}</label><input id="ap_${f}" placeholder="${f}"/></div>`).join('')}
      <label style="display:flex;align-items:center;gap:.5rem;margin-bottom:1rem;font-size:.88rem">
        <input type="checkbox" id="ap_prime"/> Prime
      </label>
      <button class="btn-primary" onclick="submitAddProduct()">Add Product</button>
    </div>`;
  document.getElementById('modalOverlay').classList.remove('hidden');
}

async function submitAddProduct() {
  const get = id => document.getElementById(id)?.value;
  const res = await fetch('/api/admin/product', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name: get('ap_name'), brand: get('ap_brand'), category: get('ap_category'),
      price: parseFloat(get('ap_price')), old_price: parseFloat(get('ap_old_price'))||null,
      stock: parseInt(get('ap_stock')), emoji: get('ap_emoji')||'📦',
      badge: get('ap_badge')||null, prime: document.getElementById('ap_prime').checked ? 1 : 0,
    }),
  });
  const data = await res.json();
  if (data.success) { closeModal(); showToast('✓ Product added!'); loadAdmin(); }
}

async function deleteProduct(pid) {
  if (!confirm('Delete this product?')) return;
  await fetch(`/api/admin/product/${pid}`, { method: 'DELETE' });
  showToast('Product deleted');
  loadAdmin();
}

async function editProduct(pid) {
  const res = await fetch(`/api/product/${pid}`);
  const p   = await res.json();
  const box = document.getElementById('modalBox');
  box.innerHTML = `
    <div style="padding:1.75rem">
      <button class="modal-close" onclick="closeModal()">✕</button>
      <h2 style="font-family:var(--font-head);margin-bottom:1.25rem">Edit Product #${pid}</h2>
      ${[['name',p.name],['brand',p.brand],['category',p.category],['price',p.price],['old_price',p.old_price||''],['stock',p.stock],['emoji',p.emoji],['badge',p.badge||'']].map(([f,v])=>`
        <div class="form-group"><label>${f}</label><input id="ep_${f}" value="${v}"/></div>`).join('')}
      <label style="display:flex;align-items:center;gap:.5rem;margin-bottom:1rem;font-size:.88rem">
        <input type="checkbox" id="ep_prime" ${p.prime?'checked':''}/> Prime
      </label>
      <button class="btn-primary" onclick="submitEditProduct(${pid})">Save Changes</button>
    </div>`;
  document.getElementById('modalOverlay').classList.remove('hidden');
}

async function submitEditProduct(pid) {
  const get = id => document.getElementById(id)?.value;
  await fetch(`/api/admin/product/${pid}`, {
    method: 'PUT', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name: get('ep_name'), brand: get('ep_brand'), category: get('ep_category'),
      price: parseFloat(get('ep_price')), old_price: parseFloat(get('ep_old_price'))||null,
      stock: parseInt(get('ep_stock')), emoji: get('ep_emoji')||'📦',
      badge: get('ep_badge')||null, prime: document.getElementById('ep_prime').checked ? 1 : 0,
    }),
  });
  closeModal(); showToast('✓ Product updated!'); loadAdmin();
}

// ── Product Detail Modal ───────────────────────────────────────────────────────
async function viewProduct(pid) {
  const res = await fetch(`/api/product/${pid}`);
  const p   = await res.json();
  const box = document.getElementById('modalBox');
  box.innerHTML = `
    <div class="modal-img">${productImage(p)}</div>
    <button class="modal-close" onclick="closeModal()">✕</button>
    <div class="modal-body">
      <div style="font-size:.75rem;color:var(--muted);margin-bottom:.3rem">${p.brand} · ${p.category}</div>
      <h2 style="font-family:var(--font-head);font-size:1.25rem;margin-bottom:.5rem">${p.name}</h2>
      <div style="color:var(--orange);margin-bottom:.4rem">${stars(p.rating)} <span style="color:var(--muted);font-size:.8rem">(${(p.reviews||0).toLocaleString('en-IN')} reviews)</span></div>
      ${p.prime ? '<div style="color:var(--teal);font-size:.8rem;margin-bottom:.6rem">✓ Prime — Free 1-day delivery</div>' : ''}
      <div class="p-price-row" style="margin-bottom:.75rem">
        <div class="p-price" style="font-size:1.5rem">₹${p.price.toLocaleString('en-IN')}</div>
        ${p.old_price ? `<div class="p-old">₹${p.old_price.toLocaleString('en-IN')}</div><div class="p-disc">Save ${p.discount}%</div>` : ''}
      </div>
      ${p.description ? `<p style="font-size:.88rem;color:var(--muted);margin-bottom:1rem;line-height:1.6">${p.description}</p>` : ''}
      <div style="margin-bottom:1.25rem">
        <div class="spec-row"><span>Brand</span><span>${p.brand}</span></div>
        <div class="spec-row"><span>Category</span><span>${p.category}</span></div>
        <div class="spec-row"><span>In Stock</span><span>${p.stock} units</span></div>
        <div class="spec-row"><span>Delivery</span><span>${p.prime ? 'Free Prime Delivery' : 'Standard ₹49'}</span></div>
        <div class="spec-row"><span>Return</span><span>10-day easy return</span></div>
      </div>
      <button class="btn-cart" style="padding:.7rem;margin-bottom:1.5rem" onclick="addToCart(null,${p.id},'${esc(p.name)}');closeModal()">Add to Cart</button>

      <!-- Reviews -->
      <div style="border-top:1px solid #eee;padding-top:1rem">
        <h4 style="font-family:var(--font-head);margin-bottom:.75rem">Customer Reviews</h4>
        ${p.review_list?.length ? p.review_list.map(r=>`
          <div class="review-item">
            <div class="review-meta">
              <span class="review-author">${r.user_name}</span>
              <span style="color:var(--orange);font-size:.8rem">${stars(r.rating)}</span>
              <span class="review-date">${new Date(r.created).toLocaleDateString('en-IN')}</span>
            </div>
            <p style="font-size:.85rem;color:var(--text)">${r.comment}</p>
          </div>`).join('') : '<p style="font-size:.85rem;color:var(--muted)">No reviews yet. Be the first!</p>'}

        <!-- Add Review -->
        <div style="margin-top:1rem;padding-top:1rem;border-top:1px solid #eee">
          <h5 style="font-size:.9rem;margin-bottom:.5rem">Write a Review</h5>
          <div class="star-rating" id="starRating">
            ${[1,2,3,4,5].map(i=>`<span onclick="setStar(${i})" data-star="${i}">★</span>`).join('')}
          </div>
          <textarea id="reviewText" rows="2" style="width:100%;border:1.5px solid var(--border);border-radius:8px;padding:.5rem .75rem;font-size:.85rem;outline:none;margin:.5rem 0;font-family:var(--font-body);resize:none" placeholder="Share your experience…"></textarea>
          <button class="btn-primary" style="padding:.45rem 1rem;font-size:.85rem" onclick="submitReview(${pid})">Submit Review</button>
        </div>
      </div>
    </div>`;
  document.getElementById('modalOverlay').classList.remove('hidden');
  selectedStars = 0;
}

function setStar(n) {
  selectedStars = n;
  document.querySelectorAll('#starRating span').forEach((el, i) => {
    el.classList.toggle('active', i < n);
  });
}

async function submitReview(pid) {
  const comment = document.getElementById('reviewText')?.value;
  if (!selectedStars) { showToast('Please select a star rating'); return; }
  const res = await fetch(`/api/product/${pid}/review`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ rating: selectedStars, comment }),
  });
  if (res.status === 401) { window.location.href = '/login'; return; }
  const data = await res.json();
  if (data.success) { showToast('✓ Review submitted!'); viewProduct(pid); }
  else showToast(data.error || 'Already reviewed');
}

function closeModal(event) {
  if (!event || event.target.id === 'modalOverlay') {
    document.getElementById('modalOverlay').classList.add('hidden');
  }
}

// ── Section Nav ───────────────────────────────────────────────────────────────
function showSection(name) {
  ['home','cart','wishlist','orders','profile','admin'].forEach(s => {
    document.getElementById(`sec-${s}`)?.classList.toggle('hidden', s !== name);
  });
  if (name === 'cart')     loadCart();
  if (name === 'wishlist') loadWishlist();
  if (name === 'orders')   loadOrders();
  if (name === 'profile')  loadProfile();
  if (name === 'admin')    loadAdmin();
  window.scrollTo(0, 0);
}

function toggleUserMenu() {
  document.getElementById('userDropdown')?.classList.toggle('show');
}
document.addEventListener('click', e => {
  if (!e.target.closest('.user-menu')) {
    document.getElementById('userDropdown')?.classList.remove('show');
  }
});

// ── Countdown ─────────────────────────────────────────────────────────────────
function startCountdown() {
  let total = 3 * 3600 + 47 * 60 + 22;
  setInterval(() => {
    if (total <= 0) total = 24 * 3600;
    total--;
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    document.getElementById('hh').textContent = String(h).padStart(2, '0');
    document.getElementById('mm').textContent = String(m).padStart(2, '0');
    document.getElementById('ss').textContent = String(s).padStart(2, '0');
  }, 1000);
}

// ── Toast ─────────────────────────────────────────────────────────────────────
function showToast(msg) {
  const t = document.getElementById('toast');
  t.textContent = msg;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 2400);
}

// ── AI CHAT with Commands ──────────────────────────────────────────────────────
function openChat() {
  document.getElementById('chatPanel').classList.add('open');
  if (!document.getElementById('chatMsgs').children.length) {
    addBotMsg("Hi! 👋 I'm Nova. I can search products, add items to your cart, show orders, and more — just ask! Try: 'Show me headphones' or 'Add Sony headphones to cart'");
    renderChips();
  }
}
function closeChat() { document.getElementById('chatPanel').classList.remove('open'); }

function renderChips() {
  document.getElementById('chatChips').innerHTML =
    CHAT_CHIPS.map(c => `<span class="chip" onclick="quickSend('${c}')">${c}</span>`).join('');
}

function addBotMsg(text) { addMsg(text, 'bot'); }
function addUserMsg(text) { addMsg(text, 'user'); }
function addActionMsg(text) { addMsg(text, 'action-msg'); }

function addMsg(text, cls) {
  const msgs = document.getElementById('chatMsgs');
  const div  = document.createElement('div');
  div.className = `msg ${cls}`;
  div.textContent = text;
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
}

function addTyping() {
  const msgs = document.getElementById('chatMsgs');
  const div  = document.createElement('div');
  div.className = 'msg bot typing'; div.id = 'typing';
  div.textContent = 'Nova is thinking…';
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
}
function removeTyping() { document.getElementById('typing')?.remove(); }

function quickSend(text) {
  document.getElementById('chatInput').value = text;
  sendChat();
}

// Execute AI commands
async function executeCommands(commands) {
  if (!Array.isArray(commands)) commands = [commands];
  for (const cmd of commands) {
    switch (cmd.cmd) {

      case 'show_products':
        filterCat(cmd.category || 'All');
        showSection('home');
        addActionMsg(`📦 Showing ${cmd.category || 'all'} products…`);
        break;

      case 'search':
        filterCat(cmd.category || 'All');
        if (cmd.query) document.getElementById('searchInput').value = cmd.query;
        applyFilters();
        showSection('home');
        document.getElementById('productsSection').scrollIntoView({ behavior: 'smooth' });
        addActionMsg(`🔍 Showing results for "${cmd.query || cmd.category}"…`);
        break;

      case 'add_cart':
        if (cmd.product_id) {
          await addToCart(null, cmd.product_id, 'item');
          addActionMsg('🛒 Added to your cart!');
        }
        break;

      case 'show_cart':
        showSection('cart');
        addActionMsg('🛒 Opening your cart…');
        break;

      case 'show_orders':
        showSection('orders');
        addActionMsg('📦 Opening your orders…');
        break;

      case 'show_wishlist':
        showSection('wishlist');
        addActionMsg('♡ Opening your wishlist…');
        break;

      case 'sort':
        document.getElementById('sortSelect').value = cmd.sort || 'featured';
        applyFilters();
        showSection('home');
        addActionMsg(`🔃 Sorted by ${cmd.sort}…`);
        break;

      case 'checkout':
        showSection('cart');
        addActionMsg('💳 Opening checkout…');
        break;

      case 'scroll_top':
        window.scrollTo({ top: 0, behavior: 'smooth' });
        addActionMsg('⬆️ Scrolled to top!');
        break;

      case 'navigate':
        showSection(cmd.section || 'home');
        addActionMsg(`📍 Navigating to ${cmd.section}…`);
        break;

      case 'filter_price':
        if (cmd.min !== undefined) document.getElementById('minPrice').value = cmd.min;
        if (cmd.max !== undefined) document.getElementById('maxPrice').value = cmd.max;
        applyFilters();
        showSection('home');
        addActionMsg(`💰 Filtering ₹${cmd.min||0} – ₹${cmd.max||'∞'}…`);
        break;

      case 'show_product':
        if (cmd.product_id) {
          viewProduct(cmd.product_id);
          addActionMsg('📄 Opening product details…');
        }
        break;
    }
  }
}
async function sendChat() {
  const input = document.getElementById('chatInput');
  const text  = input.value.trim();
  if (!text) return;
  input.value = '';
  addUserMsg(text);
  chatHistory.push({ role: 'user', content: text });
  addTyping();

  try {
    const res  = await fetch('/api/chat', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text, history: chatHistory }),
    });
    const data = await res.json();
    removeTyping();
    if (data.reply) {
      addBotMsg(data.reply);
      novaSpeak(data.reply);  // Nova speaks the reply!
    }
    chatHistory.push({ role: 'assistant', content: data.reply || '' });
    if (chatHistory.length > 20) chatHistory = chatHistory.slice(-20);

    // Execute any commands from AI
    if (data.command) {
      setTimeout(() => executeCommands([data.command]), 400);
    }
  } catch (e) {
    removeTyping();
    addBotMsg("I'm having trouble right now. Please try again!");
  }
}
// ── Voice Recognition ─────────────────────────────────────────────────────────
let recognition = null;
let isListening = false;

function toggleVoice() {
  if (isListening) {
    stopVoice();
  } else {
    startVoice();
  }
}

function startVoice() {
  if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
    showToast('❌ Voice not supported in this browser. Use Chrome!');
    return;
  }

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  recognition = new SpeechRecognition();
  recognition.lang      = 'en-IN';   // Indian English
  recognition.continuous     = false;
  recognition.interimResults = true;

  recognition.onstart = () => {
    isListening = true;
    document.getElementById('voiceBtn').textContent = '🔴';
    document.getElementById('voiceBtn').style.background = '#e24b4a';
    document.getElementById('chatInput').placeholder = '🎤 Listening… speak now';
    showToast('🎤 Listening… speak now!');
  };

  recognition.onresult = (event) => {
    let transcript = '';
    for (let i = event.resultIndex; i < event.results.length; i++) {
      transcript += event.results[i][0].transcript;
    }
    document.getElementById('chatInput').value = transcript;
  };

  recognition.onend = () => {
    isListening = false;
    document.getElementById('voiceBtn').textContent = '🎤';
    document.getElementById('voiceBtn').style.background = '';
    document.getElementById('chatInput').placeholder = 'Type or speak to Nova…';

    // Auto send after voice ends
    const text = document.getElementById('chatInput').value.trim();
    if (text) {
      setTimeout(() => sendChat(), 500);
    }
  };

  recognition.onerror = (event) => {
    isListening = false;
    document.getElementById('voiceBtn').textContent = '🎤';
    document.getElementById('voiceBtn').style.background = '';
    if (event.error === 'not-allowed') {
      showToast('❌ Microphone blocked! Allow mic in browser settings.');
    } else {
      showToast('❌ Voice error: ' + event.error);
    }
  };

  recognition.start();
}

function stopVoice() {
  if (recognition) {
    recognition.stop();
  }
}

// ── Text to Speech (Nova speaks back) ────────────────────────────────────────
function novaSpeak(text) {
  if (!('speechSynthesis' in window)) return;

  // Stop any current speech
  window.speechSynthesis.cancel();

  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang   = 'en-IN';
  utterance.rate   = 1.0;
  utterance.pitch  = 1.1;
  utterance.volume = 1.0;

  // Pick a good voice if available
  const voices = window.speechSynthesis.getVoices();
  const preferred = voices.find(v =>
    v.lang.includes('en-IN') || v.lang.includes('en-GB') || v.lang.includes('en-US')
  );
  if (preferred) utterance.voice = preferred;

  window.speechSynthesis.speak(utterance);
}
// ══ NOVA VOICE ASSISTANT (Siri-style) ═══════════════════════════════════════
let novaEnabled    = false;
let novaListening  = false;
let novaRecog      = null;
let isWakePhase    = true;  // true = waiting for "nova", false = listening for command

function toggleNovaVoice() {
  if (!novaEnabled) {
    enableNova();
  } else {
    disableNova();
  }
}

function enableNova() {
  if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
    showToast('❌ Voice not supported. Use Chrome!');
    return;
  }
  novaEnabled   = true;
  isWakePhase   = true;
  document.getElementById('novaPanel').classList.add('open');
  document.getElementById('novaOrb').classList.remove('sleeping');
  setNovaStatus('Listening for "Nova"…');
  setOrbState('idle');
  addNovaMsg('nova', '👋 Hi! Just say "Nova" then your command. Example: "Nova show electronics" or "Nova add headphones to cart"');
  startListening();
}

function disableNova() {
  novaEnabled  = false;
  novaListening= false;
  isWakePhase  = true;
  try { novaRecog?.abort(); } catch(e) {}
  document.getElementById('novaPanel').classList.remove('open');
  document.getElementById('novaOrb').classList.add('sleeping');
  document.getElementById('novaLabel').textContent = 'Say "Nova"';
  document.getElementById('novaListeningBar').classList.remove('active');
  window.speechSynthesis?.cancel();
}

function closeNovaPanel() { disableNova(); }

function startListening() {
  if (!novaEnabled) return;
  try { novaRecog?.abort(); } catch(e) {}

  const SR  = window.SpeechRecognition || window.webkitSpeechRecognition;
  novaRecog = new SR();

  novaRecog.continuous    = false;
  novaRecog.interimResults= false;
  novaRecog.lang          = 'en-IN';
  novaRecog.maxAlternatives = 3;

  novaRecog.onstart = () => {
    novaListening = true;
    if (isWakePhase) {
      setOrbState('idle');
      setNovaStatus('Listening for "Nova"…');
      document.getElementById('novaListeningBar').classList.remove('active');
    } else {
      setOrbState('listening');
      setNovaStatus('Listening for command…');
      document.getElementById('novaListeningBar').classList.add('active');
    }
  };

  novaRecog.onresult = (e) => {
    // Collect all alternatives
    let allTexts = [];
    for (let i = 0; i < e.results.length; i++) {
      for (let j = 0; j < e.results[i].length; j++) {
        allTexts.push(e.results[i][j].transcript.toLowerCase().trim());
      }
    }
    const text = allTexts[0];

    if (isWakePhase) {
      // Check if any alternative contains "nova"
      const hasNova = allTexts.some(t => t.includes('nova') || t.includes('noba') || t.includes('nava'));
      if (hasNova) {
        // Check if command is also in the same phrase e.g. "Nova show electronics"
        const combined = text.replace('nova','').replace('noba','').replace('nava','').trim();
        if (combined.length > 3) {
          // Full command in one phrase
          addNovaMsg('user', text);
          setOrbState('thinking');
          setNovaStatus('Processing…');
          document.getElementById('novaListeningBar').classList.remove('active');
          processNovaCommand(combined);
        } else {
          // Just wake word — now listen for command
          isWakePhase = false;
          novaListening = false;
          setOrbState('listening');
          setNovaStatus('Listening for command…');
          document.getElementById('novaListeningBar').classList.add('active');
          novaSpeak('yes');
          setTimeout(() => startListening(), 800);
        }
      } else {
        // Not nova — restart wake listener immediately
        novaListening = false;
        setTimeout(() => startListening(), 100);
      }
    } else {
      // Command phase
      isWakePhase = true;
      addNovaMsg('user', text);
      setOrbState('thinking');
      setNovaStatus('Processing…');
      document.getElementById('novaListeningBar').classList.remove('active');
      processNovaCommand(text);
    }
  };

  novaRecog.onnomatch = () => {
    novaListening = false;
    setTimeout(() => startListening(), 100);
  };

  novaRecog.onerror = (e) => {
    novaListening = false;
    if (e.error === 'not-allowed') {
      showToast('❌ Microphone blocked! Allow mic in browser settings.');
      disableNova();
      return;
    }
    // Restart on any other error
    if (novaEnabled) setTimeout(() => startListening(), 300);
  };

  novaRecog.onend = () => {
    novaListening = false;
    // Restart if still enabled and not processing
    if (novaEnabled && isWakePhase) {
      setTimeout(() => startListening(), 100);
    }
  };

  try { novaRecog.start(); } catch(e) {
    setTimeout(() => startListening(), 500);
  }
}

async function processNovaCommand(text) {
  const t = text.toLowerCase().trim();

  // ── Navigation ────────────────────────────────────────────────────────
  if (t.includes('cart') && !t.includes('add') && !t.includes('remove')) {
    novaAction('Opening your cart!');
    showSection('cart');
  }
  else if (t.includes('wishlist')) {
    novaAction('Opening wishlist!');
    showSection('wishlist');
  }
  else if (t.includes('orders') || t.includes('my order')) {
    novaAction('Opening your orders!');
    showSection('orders');
  }
  else if (t.includes('home')) {
    novaAction('Going home!');
    showSection('home');
  }
  else if (t.includes('checkout') || t.includes('pay now')) {
    novaAction('Opening checkout!');
    showSection('cart');
  }
  else if (t.includes('login') || t.includes('sign in')) {
    novaAction('Opening login!');
    showAuthModal('login');
  }
  else if (t.includes('logout') || t.includes('sign out')) {
    novaAction('Logging out!');
    doLogout();
  }

  // ── Categories ────────────────────────────────────────────────────────
  else if (t.includes('electronic')) {
    novaAction('Showing Electronics!'); filterCat('Electronics'); showSection('home');
  }
  else if (t.includes('fashion') || t.includes('clothes') || t.includes('clothing')) {
    novaAction('Showing Fashion!'); filterCat('Fashion'); showSection('home');
  }
  else if (t.includes('kitchen')) {
    novaAction('Showing Kitchen!'); filterCat('Kitchen'); showSection('home');
  }
  else if (t.includes('health') || t.includes('fitness')) {
    novaAction('Showing Health!'); filterCat('Health'); showSection('home');
  }
  else if (t.includes('sports')) {
    novaAction('Showing Sports!'); filterCat('Sports'); showSection('home');
  }
  else if (t.includes('book')) {
    novaAction('Showing Books!'); filterCat('Books'); showSection('home');
  }
  else if (t.includes('gaming') || t.includes('game')) {
    novaAction('Showing Gaming!'); filterCat('Gaming'); showSection('home');
  }
  else if (t.includes('beauty') || t.includes('makeup')) {
    novaAction('Showing Beauty!'); filterCat('Beauty'); showSection('home');
  }
  else if (t.includes('toy') || t.includes('kids')) {
    novaAction('Showing Toys!'); filterCat('Toys'); showSection('home');
  }
  else if (t.includes('grocery') || t.includes('food')) {
    novaAction('Showing Grocery!'); filterCat('Grocery'); showSection('home');
  }
  else if (t.includes('all product') || t.includes('show all') || t.includes('everything')) {
    novaAction('Showing all products!'); filterCat('All'); showSection('home');
  }

  // ── Sort ──────────────────────────────────────────────────────────────
  else if (t.includes('cheap') || t.includes('low price') || t.includes('lowest') || t.includes('budget')) {
    novaAction('Sorting by lowest price!');
    document.getElementById('sortSelect').value = 'price_asc';
    applyFilters(); showSection('home');
  }
  else if (t.includes('expensive') || t.includes('high price') || t.includes('highest') || t.includes('premium')) {
    novaAction('Sorting by highest price!');
    document.getElementById('sortSelect').value = 'price_desc';
    applyFilters(); showSection('home');
  }
  else if (t.includes('top rated') || t.includes('best rated') || t.includes('rating')) {
    novaAction('Showing top rated!');
    document.getElementById('sortSelect').value = 'rating';
    applyFilters(); showSection('home');
  }

  // ── Search ────────────────────────────────────────────────────────────
  else if (t.includes('search') || t.includes('find') || t.includes('look for') || t.includes('show me')) {
    const query = t
      .replace('search for','').replace('search','')
      .replace('find me','').replace('find','')
      .replace('look for','').replace('show me','')
      .trim();
    if (query.length > 1) {
      novaAction(`Searching "${query}"!`);
      document.getElementById('searchInput').value = query;
      applyFilters(); showSection('home');
    }
  }

  // ── Add to cart ───────────────────────────────────────────────────────
  else if (t.includes('add') || t.includes('buy') || t.includes('purchase')) {
    let query = t
      .replace('add to cart','').replace('add to my cart','')
      .replace('add','').replace('buy','').replace('purchase','')
      .replace('to cart','').replace('to my cart','').replace('in cart','')
      .trim();

    if (query.length < 2) {
      novaAction('Please say the product name!');
      novaSpeak('Please tell me the product name');
    } else {
      novaAction(`Finding "${query}"…`);
      try {
        const res   = await fetch(`/api/products?q=${encodeURIComponent(query)}`);
        const prods = await res.json();
        if (prods.length > 0) {
          const p = prods[0];
          await fetch('/api/cart', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ product_id: p.id, action: 'add' }),
          });
          syncCartBadge();
          addNovaMsg('action', `✓ Added "${p.name}" to cart!`);
          novaSpeak(`Added ${p.name} to your cart`);
          showToast(`✓ ${p.name} added to cart!`);
          setOrbState('speaking');
          setTimeout(() => {
            setOrbState('idle');
            setNovaStatus('Listening for "Nova"…');
            isWakePhase = true;
            if (novaEnabled) startListening();
          }, 3000);
          return;
        } else {
          addNovaMsg('action', `❌ Could not find "${query}"`);
          novaSpeak(`Sorry, I could not find ${query}`);
        }
      } catch(e) {
        novaAction('Error finding product. Try again!');
      }
    }
  }

  // ── Scroll ────────────────────────────────────────────────────────────
  else if (t.includes('scroll up') || t.includes('top')) {
    novaAction('Scrolling to top!');
    window.scrollTo({ top: 0, behavior: 'smooth' });
  }
  else if (t.includes('scroll down')) {
    novaAction('Scrolling down!');
    window.scrollBy({ top: 500, behavior: 'smooth' });
  }

  // ── Unknown — ask AI ──────────────────────────────────────────────────
  else {
    try {
      setNovaStatus('Asking AI…');
      const res  = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, history: [] }),
      });
      const data = await res.json();
      addNovaMsg('nova', data.reply);
      novaSpeak(data.reply);
      if (data.command) setTimeout(() => executeCommands([data.command]), 600);
      setOrbState('speaking');
      setTimeout(() => {
        setOrbState('idle');
        setNovaStatus('Listening for "Nova"…');
        isWakePhase = true;
        if (novaEnabled) startListening();
      }, 4000);
      return;
    } catch(e) {
      novaAction("Sorry, I didn't understand. Try again!");
    }
  }

  // Speak and restart
  const lastMsg = document.querySelector('#novaTranscript .nova-msg.action:last-child')?.textContent;
  if (lastMsg) novaSpeak(lastMsg.replace('⚡','').trim());

  setOrbState('speaking');
  setTimeout(() => {
    setOrbState('idle');
    setNovaStatus('Listening for "Nova"…');
    isWakePhase = true;
    if (novaEnabled) startListening();
  }, 2500);
}

function novaAction(msg) {
  addNovaMsg('action', '⚡ ' + msg);
  showToast('🤖 ' + msg);
}

function addNovaMsg(type, text) {
  const panel = document.getElementById('novaTranscript');
  const div   = document.createElement('div');
  div.className = `nova-msg ${type}`;
  div.textContent = text;
  panel.appendChild(div);
  panel.scrollTop = panel.scrollHeight;
}

function setNovaStatus(text) {
  document.getElementById('novaStatus').textContent = text;
}

function setOrbState(state) {
  const orb = document.getElementById('novaOrb');
  orb.className = '';
  if (state !== 'idle') orb.classList.add(state);
  const labels = {
    listening: '🔴 Listening',
    thinking:  '💭 Thinking',
    speaking:  '🔊 Speaking',
    idle:      'Say "Nova"',
  };
  document.getElementById('novaLabel').textContent = labels[state] || 'Say "Nova"';
}

function novaSpeak(text) {
  if (!('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const u  = new SpeechSynthesisUtterance(text.substring(0, 150));
  u.lang   = 'en-IN';
  u.rate   = 1.1;
  u.pitch  = 1.1;
  u.volume = 1.0;
  const voices = window.speechSynthesis.getVoices();
  const v = voices.find(v =>
    v.lang.includes('en-IN') || v.lang.includes('en-GB') || v.lang.includes('en-US')
  );
  if (v) u.voice = v;
  window.speechSynthesis.speak(u);
}

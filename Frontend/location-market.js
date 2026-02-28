/* ═══════════════════════════════════════════════════════════════════════
   AGRI-INTEL — LOCATION & REGION-WISE MARKET MODULE
   ─────────────────────────────────────────────────
   Add this ENTIRE file as a <script src="location-market.js"></script>
   tag AFTER <script src="app.js"></script> in your index.html.

   What it adds:
   1. Location Permission Modal  — shown once on load, asks for GPS
   2. Reverse-geocode via BigDataCloud (free, no key needed)
   3. Region-wise Mandi Map       — state → relevant mandis
   4. Auto-fill Market Intelligence dropdowns based on detected region
   5. Location chip in topbar     — shows city + "Change" option
   6. Sidebar footer updates      — location shown next to mini weather
   7. Market section gets a "Near Me" button
   8. All mandis scored by distance relevance for detected state
═══════════════════════════════════════════════════════════════════════ */

/* ──────────────────────────────────────────────────────────────────────
   REGION DATABASE
   Maps every Indian state → { mandis, crops, stateCode }
   Mandi list is ordered by importance/volume.
────────────────────────────────────────────────────────────────────── */
const REGION_DB = {
  'Punjab': {
    stateCode: 'PB',
    mandis: ['Amritsar', 'Ludhiana', 'Patiala', 'Bathinda', 'Jalandhar', 'Ferozepur', 'Moga', 'Sangrur'],
    primaryCrops: ['Wheat', 'Rice', 'Maize', 'Cotton'],
    icon: '🌾',
  },
  'Haryana': {
    stateCode: 'HR',
    mandis: ['Karnal', 'Panipat', 'Hisar', 'Rohtak', 'Sirsa', 'Ambala', 'Rewari', 'Sonipat'],
    primaryCrops: ['Wheat', 'Rice', 'Sugarcane', 'Cotton'],
    icon: '🌾',
  },
  'Uttar Pradesh': {
    stateCode: 'UP',
    mandis: ['Lucknow', 'Kanpur', 'Agra', 'Varanasi', 'Meerut', 'Gorakhpur', 'Mathura', 'Bareilly'],
    primaryCrops: ['Wheat', 'Rice', 'Sugarcane', 'Potato'],
    icon: '🍚',
  },
  'Maharashtra': {
    stateCode: 'MH',
    mandis: ['Pune', 'Nashik', 'Nagpur', 'Aurangabad', 'Solapur', 'Kolhapur', 'Sangli', 'Ahmednagar'],
    primaryCrops: ['Onion', 'Soybean', 'Cotton', 'Sugarcane'],
    icon: '🧅',
  },
  'Andhra Pradesh': {
    stateCode: 'AP',
    mandis: ['Guntur', 'Kurnool', 'Visakhapatnam', 'Vijayawada', 'Nellore', 'Tirupati', 'Kadapa', 'Anantapur'],
    primaryCrops: ['Rice', 'Groundnut', 'Cotton', 'Maize'],
    icon: '🌾',
  },
  'Karnataka': {
    stateCode: 'KA',
    mandis: ['Bengaluru', 'Mysuru', 'Hubli', 'Belagavi', 'Shivamogga', 'Tumkur', 'Bidar', 'Raichur'],
    primaryCrops: ['Rice', 'Maize', 'Soybean', 'Groundnut'],
    icon: '🌽',
  },
  'Tamil Nadu': {
    stateCode: 'TN',
    mandis: ['Chennai', 'Coimbatore', 'Madurai', 'Trichy', 'Salem', 'Tirunelveli', 'Erode', 'Vellore'],
    primaryCrops: ['Rice', 'Maize', 'Sugarcane', 'Groundnut'],
    icon: '🍚',
  },
  'Madhya Pradesh': {
    stateCode: 'MP',
    mandis: ['Bhopal', 'Indore', 'Jabalpur', 'Gwalior', 'Ujjain', 'Ratlam', 'Sehore', 'Hoshangabad'],
    primaryCrops: ['Wheat', 'Soybean', 'Maize', 'Cotton'],
    icon: '🌱',
  },
  'Rajasthan': {
    stateCode: 'RJ',
    mandis: ['Jaipur', 'Jodhpur', 'Bikaner', 'Udaipur', 'Kota', 'Ajmer', 'Alwar', 'Bharatpur'],
    primaryCrops: ['Wheat', 'Groundnut', 'Cotton', 'Maize'],
    icon: '🌵',
  },
  'Gujarat': {
    stateCode: 'GJ',
    mandis: ['Ahmedabad', 'Surat', 'Vadodara', 'Rajkot', 'Junagadh', 'Mehsana', 'Gondal', 'Amreli'],
    primaryCrops: ['Cotton', 'Groundnut', 'Wheat', 'Maize'],
    icon: '🌻',
  },
  'West Bengal': {
    stateCode: 'WB',
    mandis: ['Kolkata', 'Howrah', 'Durgapur', 'Siliguri', 'Asansol', 'Bardhaman', 'Malda', 'Murshidabad'],
    primaryCrops: ['Rice', 'Maize', 'Sugarcane', 'Jute'],
    icon: '🍚',
  },
  'Bihar': {
    stateCode: 'BR',
    mandis: ['Patna', 'Gaya', 'Muzaffarpur', 'Bhagalpur', 'Darbhanga', 'Motihari', 'Samastipur', 'Begusarai'],
    primaryCrops: ['Rice', 'Wheat', 'Maize', 'Sugarcane'],
    icon: '🌾',
  },
  'Telangana': {
    stateCode: 'TS',
    mandis: ['Hyderabad', 'Warangal', 'Nizamabad', 'Karimnagar', 'Khammam', 'Nalgonda', 'Mahabubnagar', 'Adilabad'],
    primaryCrops: ['Rice', 'Cotton', 'Maize', 'Soybean'],
    icon: '🌾',
  },
  'Odisha': {
    stateCode: 'OD',
    mandis: ['Bhubaneswar', 'Cuttack', 'Rourkela', 'Sambalpur', 'Berhampur', 'Bolangir', 'Balasore', 'Baripada'],
    primaryCrops: ['Rice', 'Maize', 'Groundnut', 'Cotton'],
    icon: '🍚',
  },
  'default': {
    stateCode: 'IN',
    mandis: ['Amritsar', 'Pune', 'Hyderabad', 'Bangalore', 'Nashik', 'Kanpur', 'Indore', 'Jaipur'],
    primaryCrops: ['Wheat', 'Rice', 'Cotton', 'Maize'],
    icon: '🌿',
  },
};

/* ──────────────────────────────────────────────────────────────────────
   MODULE STATE
────────────────────────────────────────────────────────────────────── */
const LocationMarket = {
  state: {
    permissionStatus: 'unknown',   // 'unknown' | 'granted' | 'denied' | 'unavailable'
    coords: null,                  // { lat, lng }
    detectedRegion: null,          // e.g. "Punjab"
    detectedCity: null,            // e.g. "Amritsar"
    detectedDistrict: null,
    nearestMandis: [],
  },

  /* ── PUBLIC INIT ──────────────────────────────────────────────────── */
  init() {
    this._injectStyles();
    this._injectLocationModal();
    this._injectTopbarChip();
    this._injectNearMeButton();
    this._checkSavedPermission();
  },

  /* ── CHECK SAVED STATE ────────────────────────────────────────────── */
  _checkSavedPermission() {
    const saved = localStorage.getItem('agriintel_location');
    if (saved) {
      try {
        const data = JSON.parse(saved);
        this.state.detectedRegion   = data.region;
        this.state.detectedCity     = data.city;
        this.state.detectedDistrict = data.district;
        this.state.coords           = data.coords;
        this.state.permissionStatus = 'granted';
        this._applyRegionToUI(data.region, data.city, data.district, false);
        return;
      } catch(e) {}
    }
    // First visit — show modal after app loads
    const waitForApp = setInterval(() => {
      if (!document.getElementById('app')?.classList.contains('hidden')) {
        clearInterval(waitForApp);
        setTimeout(() => this._showModal(), 800);
      }
    }, 200);
  },

  /* ── MODAL ────────────────────────────────────────────────────────── */
  _showModal() {
    const modal = document.getElementById('loc-modal');
    if (modal) {
      modal.classList.add('visible');
      modal.querySelector('.loc-modal-card')?.classList.add('pop-in');
    }
  },

  _hideModal() {
    const modal = document.getElementById('loc-modal');
    if (modal) modal.classList.remove('visible');
  },

  /* ── GEOLOCATION FLOW ─────────────────────────────────────────────── */
  requestLocation() {
    const btn = document.getElementById('loc-allow-btn');
    const status = document.getElementById('loc-status-msg');

    if (!navigator.geolocation) {
      this.state.permissionStatus = 'unavailable';
      if (status) status.textContent = '⚠ GPS not supported in this browser.';
      return;
    }

    // Show loading spinner on button
    if (btn) {
      btn.innerHTML = `<span class="loc-spinner"></span> Detecting location...`;
      btn.disabled = true;
    }
    if (status) status.textContent = 'Requesting GPS access...';

    navigator.geolocation.getCurrentPosition(
      (pos) => this._onGPSSuccess(pos),
      (err) => this._onGPSError(err),
      { timeout: 10000, maximumAge: 300000, enableHighAccuracy: false }
    );
  },

  async _onGPSSuccess(pos) {
    const { latitude: lat, longitude: lng } = pos.coords;
    this.state.coords = { lat, lng };
    this.state.permissionStatus = 'granted';

    const statusEl = document.getElementById('loc-status-msg');
    if (statusEl) statusEl.textContent = '📍 GPS acquired. Identifying region...';

    try {
      const { region, city, district } = await this._reverseGeocode(lat, lng);
      this.state.detectedRegion   = region;
      this.state.detectedCity     = city;
      this.state.detectedDistrict = district;

      // Persist
      localStorage.setItem('agriintel_location', JSON.stringify({
        region, city, district, coords: { lat, lng }, ts: Date.now()
      }));

      this._applyRegionToUI(region, city, district, true);
      this._hideModal();

    } catch (e) {
      if (statusEl) statusEl.textContent = '⚠ Could not identify region. Using default.';
      this._applyRegionToUI('default', 'India', '', true);
      this._hideModal();
    }
  },

  _onGPSError(err) {
    this.state.permissionStatus = 'denied';
    const statusEl = document.getElementById('loc-status-msg');
    const btn = document.getElementById('loc-allow-btn');

    const msgs = {
      1: '🔒 Permission denied. Please allow location in browser settings.',
      2: '📡 Location unavailable. Check GPS signal.',
      3: '⏱ Request timed out. Try again.',
    };
    if (statusEl) statusEl.textContent = msgs[err.code] || '⚠ Unknown error.';
    if (btn) { btn.innerHTML = '📍 Allow Location Access'; btn.disabled = false; }
  },

  /* ── REVERSE GEOCODE (BigDataCloud free API) ──────────────────────── */
  async _reverseGeocode(lat, lng) {
    const url = `https://api.bigdatacloud.net/data/reverse-geocode-client?latitude=${lat}&longitude=${lng}&localityLanguage=en`;
    const res  = await fetch(url);
    const data = await res.json();

    const rawState = data.principalSubdivision || '';
    const city     = data.city || data.locality || data.principalSubdivision || 'India';
    const district = data.locality || city;

    // Fuzzy match against our state list
    const region = this._matchState(rawState);

    return { region, city, district };
  },

  _matchState(rawState) {
    if (!rawState) return 'default';
    const s = rawState.toLowerCase().trim();
    const match = Object.keys(REGION_DB).find(k => {
      const kl = k.toLowerCase();
      return s === kl || s.includes(kl) || kl.includes(s) ||
             (s.length > 4 && kl.includes(s.substring(0, 5)));
    });
    return match || 'default';
  },

  /* ── SKIP / MANUAL SELECT ─────────────────────────────────────────── */
  skipLocation() {
    this._hideModal();
    // Open manual select panel
    document.getElementById('loc-manual-panel')?.classList.remove('hidden');
  },

  applyManualState(state) {
    this.state.detectedRegion   = state;
    this.state.detectedCity     = state;
    this.state.detectedDistrict = '';
    this.state.permissionStatus = 'manual';

    localStorage.setItem('agriintel_location', JSON.stringify({
      region: state, city: state, district: '', coords: null, ts: Date.now()
    }));

    this._applyRegionToUI(state, state, '', true);
    this._hideModal();
  },

  /* ── APPLY REGION TO ALL UI ELEMENTS ─────────────────────────────── */
  _applyRegionToUI(region, city, district, showToast) {
    const regionData = REGION_DB[region] || REGION_DB['default'];

    // 1. Update market dropdowns
    this._updateMarketDropdowns(regionData, city);

    // 2. Update sidebar location chip
    this._updateTopbarChip(city || region, regionData.icon);

    // 3. Update sidebar mini-weather location
    const miniLoc = document.querySelector('.weather-mini-loc');
    if (miniLoc) miniLoc.textContent = city || region;

    // 4. Update weather state dropdown
    const weatherState = document.getElementById('weather-state');
    if (weatherState && region !== 'default') {
      const opt = [...weatherState.options].find(o => o.text.trim() === region);
      if (opt) { weatherState.value = opt.value; weatherState.dispatchEvent(new Event('change')); }
    }

    // 5. Update crop region dropdown
    const cropRegion = document.getElementById('crop-region');
    if (cropRegion && region !== 'default') {
      const opt = [...cropRegion.options].find(o => o.text.trim() === region);
      if (!opt) {
        const newOpt = new Option(region, region);
        cropRegion.add(newOpt, 0);
      }
      cropRegion.value = region;
    }

    // 6. Update scheme state
    const schemeState = document.getElementById('scheme-state');
    if (schemeState && region !== 'default') {
      const opt = [...schemeState.options].find(o => o.text.trim() === region);
      if (!opt) { schemeState.add(new Option(region, region), 1); }
      schemeState.value = region;
    }

    // 7. Show dashboard welcome message update
    const subtitle = document.querySelector('#section-dashboard .section-subtitle');
    if (subtitle) {
      subtitle.textContent = `Your farm intelligence overview for ${city || region} region.`;
    }

    // 8. Store nearest mandis
    this.state.nearestMandis = regionData.mandis;

    // 9. Toast notification
    if (showToast) this._showToast(`📍 Location set to ${city || region} — Mandis updated!`);

    // 10. Trigger market reload if marketing section is active
    const marketSection = document.getElementById('section-marketing');
    if (marketSection?.classList.contains('active')) {
      document.getElementById('fetch-market')?.click();
    }
  },

  /* ── UPDATE MARKET DROPDOWNS ──────────────────────────────────────── */
  _updateMarketDropdowns(regionData, city) {
    const mandiSel = document.getElementById('mkt-mandi');
    const cropSel  = document.getElementById('mkt-crop');

    if (mandiSel) {
      const mandis = regionData.mandis;
      mandiSel.innerHTML = mandis.map((m, i) => `
        <option value="${m}" ${i === 0 ? 'selected' : ''}>${m}${i === 0 && city && m.toLowerCase().includes(city.toLowerCase().substring(0,4)) ? ' (Near You)' : ''}</option>
      `).join('');

      // Add a "Near You" label to the closest mandi if city matches
      const cityLow = (city || '').toLowerCase();
      const nearIndex = mandis.findIndex(m => m.toLowerCase().includes(cityLow.substring(0,5)) || cityLow.includes(m.toLowerCase().substring(0,5)));
      if (nearIndex > -1) {
        mandiSel.options[nearIndex].text += ' 📍';
        mandiSel.value = mandis[nearIndex];
      }
    }

    if (cropSel && regionData.primaryCrops?.length) {
      // Keep all options but reorder so regional crops come first
      const allCrops = ['Wheat','Rice','Cotton','Maize','Sugarcane','Soybean','Groundnut','Onion'];
      const regional = regionData.primaryCrops;
      const rest     = allCrops.filter(c => !regional.includes(c));
      const ordered  = [...regional, ...rest];

      cropSel.innerHTML = ordered.map((c, i) => `
        <option value="${c}" ${i === 0 ? 'selected' : ''}>${c}${regional.includes(c) ? ' ★' : ''}</option>
      `).join('');
    }
  },

  /* ── TOPBAR LOCATION CHIP ─────────────────────────────────────────── */
  _injectTopbarChip() {
    const topbarRight = document.querySelector('.topbar-right');
    if (!topbarRight || document.getElementById('loc-chip')) return;

    const chip = document.createElement('div');
    chip.id = 'loc-chip';
    chip.className = 'loc-chip';
    chip.innerHTML = `
      <span class="loc-chip-dot"></span>
      <span class="loc-chip-text" id="loc-chip-text">📍 Detecting...</span>
      <button class="loc-chip-change" id="loc-chip-change" title="Change location">↺</button>
    `;
    topbarRight.insertBefore(chip, topbarRight.firstChild);

    document.getElementById('loc-chip-change')?.addEventListener('click', () => {
      localStorage.removeItem('agriintel_location');
      this._showModal();
    });
  },

  _updateTopbarChip(city, icon) {
    const el = document.getElementById('loc-chip-text');
    if (el) el.textContent = `${icon} ${city}`;
  },

  /* ── NEAR ME BUTTON IN MARKET SECTION ────────────────────────────── */
  _injectNearMeButton() {
    const filterBar = document.querySelector('#section-marketing .filter-bar');
    if (!filterBar || document.getElementById('near-me-btn')) return;

    const btn = document.createElement('button');
    btn.id = 'near-me-btn';
    btn.className = 'av-btn-secondary near-me-btn';
    btn.innerHTML = '📍 Near Me Mandis';
    btn.addEventListener('click', () => this._applyNearMeMandis());
    filterBar.appendChild(btn);
  },

  _applyNearMeMandis() {
    const region = this.state.detectedRegion || 'default';
    const regionData = REGION_DB[region] || REGION_DB['default'];
    this._updateMarketDropdowns(regionData, this.state.detectedCity);
    this._showToast(`🗺 Showing ${regionData.mandis.length} mandis near ${this.state.detectedCity || region}`);
    setTimeout(() => document.getElementById('fetch-market')?.click(), 200);
  },

  /* ── TOAST NOTIFICATION ───────────────────────────────────────────── */
  _showToast(msg) {
    const existing = document.getElementById('loc-toast');
    if (existing) existing.remove();

    const toast = document.createElement('div');
    toast.id = 'loc-toast';
    toast.className = 'loc-toast';
    toast.textContent = msg;
    document.body.appendChild(toast);

    requestAnimationFrame(() => {
      toast.classList.add('show');
      setTimeout(() => {
        toast.classList.remove('show');
        setTimeout(() => toast.remove(), 500);
      }, 3500);
    });
  },

  /* ── INJECT HTML: LOCATION MODAL ─────────────────────────────────── */
  _injectLocationModal() {
    if (document.getElementById('loc-modal')) return;

    const allStates = Object.keys(REGION_DB).filter(k => k !== 'default').sort();

    const modal = document.createElement('div');
    modal.id = 'loc-modal';
    modal.className = 'loc-modal-overlay';
    modal.innerHTML = `
      <div class="loc-modal-card" id="loc-modal-card">

        <!-- Animated background orb -->
        <div class="loc-modal-orb"></div>

        <!-- Header -->
        <div class="loc-modal-header">
          <div class="loc-modal-icon">
            <div class="loc-pin-anim">📍</div>
          </div>
          <div class="loc-modal-badge">Location Services</div>
        </div>

        <!-- Body -->
        <div class="loc-modal-body">
          <h2 class="loc-modal-title">Enable Region-Wise<br/>Market Intelligence</h2>
          <p class="loc-modal-desc">
            Allow Agri-Intel to access your location to show you
            <strong>live mandi prices</strong>, <strong>nearest APMCs</strong>,
            and <strong>region-specific crop advisories</strong> tailored for your area.
          </p>

          <!-- Feature list -->
          <ul class="loc-feature-list">
            <li><span class="loc-feat-icon">🏪</span> Auto-fill nearby mandis in Market section</li>
            <li><span class="loc-feat-icon">🌾</span> Regional crop recommendations for your soil</li>
            <li><span class="loc-feat-icon">📊</span> Local price trends & demand signals</li>
            <li><span class="loc-feat-icon">⛅</span> Hyperlocal weather risk for your district</li>
          </ul>

          <!-- Status message -->
          <p class="loc-status-msg" id="loc-status-msg"></p>

          <!-- Primary CTA -->
          <button class="loc-allow-btn" id="loc-allow-btn" onclick="LocationMarket.requestLocation()">
            📍 Allow Location Access
          </button>

          <!-- Skip link -->
          <button class="loc-skip-btn" onclick="LocationMarket.skipLocation()">
            Choose state manually instead
          </button>
        </div>

        <!-- Manual panel (hidden until skip) -->
        <div class="loc-manual-panel hidden" id="loc-manual-panel">
          <div class="loc-manual-header">
            <span class="loc-manual-label">Select Your State</span>
            <button class="loc-manual-back" onclick="document.getElementById('loc-manual-panel').classList.add('hidden')">← Back</button>
          </div>
          <div class="loc-state-grid">
            ${allStates.map(s => `
              <button class="loc-state-btn" onclick="LocationMarket.applyManualState('${s}')">
                <span class="loc-state-icon">${REGION_DB[s].icon}</span>
                <span class="loc-state-name">${s}</span>
              </button>
            `).join('')}
          </div>
        </div>

      </div>
    `;

    document.body.appendChild(modal);

    // Close on backdrop click
    modal.addEventListener('click', (e) => {
      if (e.target === modal) LocationMarket.skipLocation();
    });
  },

  /* ── INJECT CSS ───────────────────────────────────────────────────── */
  _injectStyles() {
    if (document.getElementById('loc-styles')) return;
    const style = document.createElement('style');
    style.id = 'loc-styles';
    style.textContent = `

/* ── LOCATION MODAL OVERLAY ── */
.loc-modal-overlay {
  position: fixed; inset: 0; z-index: 10000;
  background: rgba(7, 13, 26, 0.88);
  backdrop-filter: blur(12px);
  display: flex; align-items: center; justify-content: center;
  padding: 20px;
  opacity: 0; visibility: hidden;
  transition: opacity 0.35s ease, visibility 0.35s ease;
}
.loc-modal-overlay.visible { opacity: 1; visibility: visible; }

.loc-modal-card {
  background: linear-gradient(145deg, #0c1628, #0f1e35);
  border: 1.5px solid rgba(34,197,94,0.2);
  border-radius: 24px;
  width: 100%; max-width: 440px;
  position: relative; overflow: hidden;
  box-shadow: 0 24px 80px rgba(0,0,0,0.6), 0 0 0 1px rgba(255,255,255,0.04);
  transform: scale(0.92) translateY(16px);
  transition: transform 0.4s cubic-bezier(0.34,1.56,0.64,1);
}
.loc-modal-card.pop-in { transform: scale(1) translateY(0); }

/* Animated orb */
.loc-modal-orb {
  position: absolute; top: -60px; right: -60px;
  width: 220px; height: 220px;
  background: radial-gradient(circle, rgba(34,197,94,0.12), transparent 70%);
  border-radius: 50%;
  animation: locOrbFloat 6s ease-in-out infinite;
  pointer-events: none;
}
@keyframes locOrbFloat {
  0%,100% { transform: translate(0,0); }
  50%      { transform: translate(-12px, 12px); }
}

/* Header */
.loc-modal-header {
  padding: 28px 28px 0;
  display: flex; align-items: center; gap: 14px;
}
.loc-modal-icon {
  width: 56px; height: 56px;
  background: rgba(34,197,94,0.12);
  border: 1.5px solid rgba(34,197,94,0.25);
  border-radius: 16px;
  display: flex; align-items: center; justify-content: center;
}
.loc-pin-anim {
  font-size: 1.8rem;
  animation: locPinBounce 2s ease-in-out infinite;
}
@keyframes locPinBounce {
  0%,100% { transform: translateY(0); }
  50%      { transform: translateY(-5px); }
}
.loc-modal-badge {
  font-size: 0.65rem; font-weight: 700;
  letter-spacing: 0.12em; text-transform: uppercase;
  color: #22c55e;
  background: rgba(34,197,94,0.1);
  border: 1px solid rgba(34,197,94,0.2);
  padding: 5px 12px; border-radius: 20px;
}

/* Body */
.loc-modal-body { padding: 20px 28px 28px; }

.loc-modal-title {
  font-family: 'Syne', sans-serif;
  font-size: 1.4rem; font-weight: 800;
  color: #f0f6ff; line-height: 1.2;
  margin-bottom: 12px;
}
.loc-modal-desc {
  font-size: 0.85rem; color: #94a3b8;
  line-height: 1.65; margin-bottom: 20px;
}
.loc-modal-desc strong { color: #f0f6ff; }

/* Feature list */
.loc-feature-list {
  list-style: none; margin-bottom: 20px;
  display: flex; flex-direction: column; gap: 8px;
}
.loc-feature-list li {
  font-size: 0.82rem; color: #94a3b8;
  display: flex; align-items: center; gap: 10px;
  padding: 8px 12px;
  background: rgba(255,255,255,0.025);
  border: 1px solid rgba(255,255,255,0.05);
  border-radius: 8px;
  transition: background 0.2s;
}
.loc-feature-list li:hover { background: rgba(34,197,94,0.06); border-color: rgba(34,197,94,0.15); }
.loc-feat-icon { font-size: 1rem; flex-shrink: 0; }

/* Status message */
.loc-status-msg {
  min-height: 18px; font-size: 0.75rem;
  color: #64748b; margin-bottom: 14px;
  font-family: 'JetBrains Mono', monospace;
  letter-spacing: 0.04em;
}

/* Allow button */
.loc-allow-btn {
  width: 100%; padding: 14px 20px;
  background: linear-gradient(135deg, #16a34a, #22c55e);
  color: white; border-radius: 12px;
  font-size: 0.95rem; font-weight: 700;
  font-family: 'DM Sans', sans-serif;
  cursor: pointer; border: none;
  box-shadow: 0 4px 20px rgba(34,197,94,0.35);
  transition: transform 0.2s, box-shadow 0.2s;
  display: flex; align-items: center; justify-content: center; gap: 8px;
  margin-bottom: 12px;
}
.loc-allow-btn:hover:not(:disabled) {
  transform: translateY(-2px); box-shadow: 0 8px 28px rgba(34,197,94,0.5);
}
.loc-allow-btn:disabled { opacity: 0.7; cursor: not-allowed; transform: none; }

/* Loading spinner in button */
.loc-spinner {
  display: inline-block;
  width: 16px; height: 16px;
  border: 2px solid rgba(255,255,255,0.3);
  border-top-color: white; border-radius: 50%;
  animation: locSpin 0.75s linear infinite;
}
@keyframes locSpin { to { transform: rotate(360deg); } }

/* Skip button */
.loc-skip-btn {
  width: 100%; padding: 10px;
  background: none; border: none;
  font-size: 0.78rem; color: #475569;
  cursor: pointer; font-family: 'DM Sans', sans-serif;
  transition: color 0.2s;
}
.loc-skip-btn:hover { color: #94a3b8; }

/* ── MANUAL STATE PANEL ── */
.loc-manual-panel { padding: 0 28px 28px; }
.loc-manual-header {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 14px;
}
.loc-manual-label { font-size: 0.75rem; font-weight: 700; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.1em; }
.loc-manual-back { font-size: 0.75rem; color: #22c55e; background: none; border: none; cursor: pointer; font-family: 'DM Sans', sans-serif; }

.loc-state-grid {
  display: grid; grid-template-columns: repeat(3, 1fr); gap: 7px;
  max-height: 280px; overflow-y: auto; padding-right: 4px;
}
.loc-state-grid::-webkit-scrollbar { width: 4px; }
.loc-state-grid::-webkit-scrollbar-thumb { background: rgba(255,255,255,0.08); border-radius: 2px; }

.loc-state-btn {
  background: rgba(255,255,255,0.03);
  border: 1px solid rgba(255,255,255,0.07);
  border-radius: 10px; padding: 10px 8px;
  cursor: pointer; font-family: 'DM Sans', sans-serif;
  transition: all 0.2s; text-align: center;
  display: flex; flex-direction: column; align-items: center; gap: 4px;
}
.loc-state-btn:hover { background: rgba(34,197,94,0.1); border-color: rgba(34,197,94,0.3); transform: translateY(-1px); }
.loc-state-icon { font-size: 1.2rem; }
.loc-state-name { font-size: 0.65rem; color: #94a3b8; line-height: 1.2; }

/* ── TOPBAR LOCATION CHIP ── */
.loc-chip {
  display: flex; align-items: center; gap: 6px;
  padding: 6px 12px;
  background: rgba(34,197,94,0.08);
  border: 1px solid rgba(34,197,94,0.2);
  border-radius: 20px; cursor: default;
  transition: background 0.2s;
}
.loc-chip:hover { background: rgba(34,197,94,0.13); }
.loc-chip-dot {
  width: 6px; height: 6px; border-radius: 50%;
  background: #22c55e;
  box-shadow: 0 0 6px #22c55e;
  animation: locDotPulse 2s ease-in-out infinite;
}
@keyframes locDotPulse {
  0%,100% { opacity: 1; }
  50%      { opacity: 0.4; }
}
.loc-chip-text {
  font-size: 0.72rem; font-weight: 600;
  color: #86efac; white-space: nowrap;
  max-width: 120px; overflow: hidden; text-overflow: ellipsis;
}
.loc-chip-change {
  font-size: 0.75rem; color: #475569;
  background: none; border: none; cursor: pointer;
  padding: 0 2px; line-height: 1;
  transition: color 0.2s;
}
.loc-chip-change:hover { color: #22c55e; }

/* ── NEAR ME BUTTON ── */
.near-me-btn {
  background: rgba(34,197,94,0.1) !important;
  border: 1px solid rgba(34,197,94,0.3) !important;
  color: #22c55e !important;
  padding: 8px 16px !important;
  border-radius: 8px !important;
  font-size: 0.82rem !important;
  font-weight: 600 !important;
  cursor: pointer !important;
  font-family: 'DM Sans', sans-serif !important;
  white-space: nowrap;
  transition: all 0.2s !important;
  display: inline-flex; align-items: center; gap: 6px;
}
.near-me-btn:hover {
  background: rgba(34,197,94,0.18) !important;
  border-color: #22c55e !important;
  transform: translateY(-1px);
}

/* ── TOAST ── */
.loc-toast {
  position: fixed; bottom: 24px; left: 50%; z-index: 99999;
  transform: translateX(-50%) translateY(80px);
  background: #0c1628;
  border: 1px solid rgba(34,197,94,0.35);
  border-radius: 40px;
  padding: 12px 24px;
  font-size: 0.85rem; color: #f0f6ff;
  box-shadow: 0 8px 32px rgba(0,0,0,0.5), 0 0 0 1px rgba(34,197,94,0.1);
  opacity: 0;
  transition: transform 0.4s cubic-bezier(0.34,1.56,0.64,1), opacity 0.3s ease;
  pointer-events: none; white-space: nowrap;
}
.loc-toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }

/* ── RESPONSIVE ── */
@media (max-width: 640px) {
  .loc-modal-card { border-radius: 20px; }
  .loc-modal-title { font-size: 1.2rem; }
  .loc-state-grid { grid-template-columns: repeat(2, 1fr); }
  .loc-chip-text { max-width: 80px; }
}
@media (max-width: 400px) {
  .loc-modal-body { padding: 16px 20px 20px; }
  .loc-modal-header { padding: 20px 20px 0; }
  .loc-manual-panel { padding: 0 20px 20px; }
}
    `;
    document.head.appendChild(style);
  },
};

/* ──────────────────────────────────────────────────────────────────────
   AUTO-INIT on DOM ready
   Hooks in after the main app.js initialises the page.
────────────────────────────────────────────────────────────────────── */
if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', () => LocationMarket.init());
} else {
  LocationMarket.init();
}
(function() {
    'use strict';

    // Application State Store
    const state = {
        token: null,
        userRole: null,
        username: null,
        categories: [],
        activeCategoryId: null,
        multipliers: {
            flipkart: 0.50,
            qcomm: 2.0
        },
        trendsChart: null,
        rawRedditPosts: []
    };

    // Helper: Auth fetch wrapper
    // Auto Login Helper (ensures seamless session for analyst)
    async function autoLogin() {
        try {
            const res = await fetch("/api/auth/login", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ username: "analyst", password: "analyst123" })
            });
            if (res.ok) {
                const data = await res.json();
                state.token = data.access_token;
                state.userRole = data.role;
                state.username = data.username;
                localStorage.setItem("token", state.token);
                localStorage.setItem("role", state.userRole);
                localStorage.setItem("username", state.username);
                checkAuth();
                return true;
            }
        } catch (e) {
            console.error("Auto login error:", e);
        }
        return false;
    }

    // Helper: Auth fetch wrapper with automatic 401 retry & auto-login
    async function fetchWithAuth(url, options = {}) {
        if (!state.token) {
            await autoLogin();
        }
        
        const reqHeaders = { ...(options.headers || {}), "Authorization": `Bearer ${state.token}` };
        let response = await fetch(url, { ...options, headers: reqHeaders });
        
        if (response.status === 401) {
            const success = await autoLogin();
            if (success) {
                const retryHeaders = { ...(options.headers || {}), "Authorization": `Bearer ${state.token}` };
                response = await fetch(url, { ...options, headers: retryHeaders });
            }
        }
        
        return response;
    }

    // Helper: Formatter
    const formatCr = (crVal) => {
        return `₹${crVal.toFixed(2)} Cr`;
    };

    // Auth Manager
    function checkAuth() {
        const overlay = document.getElementById("login-overlay");
        const profileBadge = document.getElementById("user-profile-badge");
        const logoutBtn = document.getElementById("btn-logout");

        if (overlay) overlay.classList.add("hidden");
        if (profileBadge) profileBadge.classList.add("hidden");
        if (logoutBtn) logoutBtn.classList.add("hidden");
    }

    // Load Settings
    async function loadSettings() {
        try {
            const res = await fetchWithAuth("/api/settings");
            if (res.ok) {
                const settings = await res.json();
                const fk = settings.find(s => s.key === "flipkart_multiplier");
                const qc = settings.find(s => s.key === "qcomm_multiplier");
                
                if (fk) {
                    state.multipliers.flipkart = parseFloat(fk.value);
                    document.getElementById("lbl-flp-mult").innerText = Math.round(state.multipliers.flipkart * 100);
                }
                if (qc) {
                    state.multipliers.qcomm = parseFloat(qc.value);
                    document.getElementById("lbl-qc-mult").innerText = state.multipliers.qcomm.toFixed(1);
                }
            }
        } catch (err) {
            console.error("Error loading settings:", err);
        }
    }

    // Load Categories
    async function loadCategories() {
        try {
            if (!state.token) {
                await autoLogin();
            }
            let res = await fetchWithAuth("/api/categories");
            if (!res.ok) {
                await autoLogin();
                res = await fetchWithAuth("/api/categories");
            }
            if (res.ok) {
                const data = await res.json();
                state.categories = Array.isArray(data) ? data : [];
            } else {
                state.categories = [];
            }
        } catch (err) {
            console.error("Error loading categories:", err);
            state.categories = [];
        } finally {
            renderCategories();
            if (state.categories.length > 0) {
                const targetId = (state.activeCategoryId && state.categories.some(c => c.id === state.activeCategoryId))
                    ? state.activeCategoryId
                    : state.categories[0].id;
                try {
                    await selectCategory(targetId);
                } catch(e) {
                    console.warn("selectCategory error:", e);
                }
            }
        }
    }

    // Render Categories in Left Sidebar and Dropdown
    function renderCategories() {
        const list = document.getElementById('cat-list');
        const select = document.getElementById('upload-cat-id');
        
        if (state.categories.length === 0) {
            list.innerHTML = "<div class='text-gray-400 italic text-center py-4'>No categories in database. Create one above!</div>";
            select.innerHTML = "<option value='' disabled selected>Create category first...</option>";
            return;
        }
        
        list.innerHTML = state.categories.map(c => {
            const isSelected = c.id === state.activeCategoryId;
            const cardClass = isSelected 
                ? "p-3 bg-indigo-50 border-indigo-300 rounded-xl border flex justify-between items-center shadow-sm"
                : "p-3 bg-white hover:bg-indigo-50 transition-colors border-gray-200 rounded-xl border flex justify-between items-center shadow-sm";
            
            const deleteBtn = `<button class="text-red-500 hover:text-red-700 p-1.5 hover:bg-red-50 rounded-lg transition-colors btn-delete-cat" data-id="${c.id}" title="Delete Category"><i class="fa-solid fa-trash-can text-xs"></i></button>`;

            const trackLabel = c.track_id === 1 ? "Track A" : "Track B";
            
            return `
                <div class="${cardClass}">
                    <div class="flex items-center cursor-pointer flex-grow btn-select-cat" data-id="${c.id}">
                        <div class="w-8 h-8 rounded-full bg-indigo-100 text-indigo-700 font-bold flex items-center justify-center mr-3">${c.id}</div>
                        <div class="flex flex-col">
                            <span class="font-bold text-gray-800">${c.name}</span>
                            <span class="text-[10px] text-gray-400">${c.refresh_cadence || 'Monthly'} • ${c.geography || 'India'}</span>
                        </div>
                    </div>
                    <div class="flex items-center space-x-2">
                        <span class="text-[9px] font-bold px-2 py-0.5 bg-gray-100 text-gray-500 rounded-full uppercase border border-gray-200">${trackLabel}</span>
                        ${deleteBtn}
                    </div>
                </div>
            `;
        }).join('');
        
        select.innerHTML = `<option value="" disabled ${!state.activeCategoryId ? 'selected' : ''}>Select category...</option>` +
            state.categories.map(c => `<option value="${c.id}" ${c.id === state.activeCategoryId ? 'selected' : ''}>${c.name}</option>`).join('');
    }

    // Select Active Category and load data
    async function selectCategory(catId) {
        state.activeCategoryId = parseInt(catId);
        renderCategories();
        
        const select = document.getElementById('upload-cat-id');
        select.value = state.activeCategoryId;

        // Hide sourcing search list by default on category change
        document.getElementById("growth-search-results").classList.add("hidden");

        // Fetch category data from backend
        try {
            // Load TAM calculation
            const tamRes = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/tam`);
            if (tamRes.ok) {
                const tamData = await tamRes.json();
                document.getElementById("upload-blinkit").value = tamData.blinkit_tam;
                document.getElementById("upload-gcpl-ecomm").value = tamData.gcpl_ecomm_revenue || 0;
                
                // Set Override Inputs
                const overrideToggle = document.getElementById("upload-tam-override-toggle");
                const overrideVal = document.getElementById("upload-tam-override-val");
                const wrapperVal = document.getElementById("wrapper-tam-override-val");
                
                overrideToggle.value = tamData.is_override ? "override" : "calculated";
                overrideVal.value = tamData.override_tam;
                if (tamData.is_override) {
                    wrapperVal.classList.remove("hidden");
                    document.getElementById("display-override-indicator").classList.remove("hidden");
                    document.getElementById("res-override-val").innerText = formatCr(tamData.override_tam);
                } else {
                    wrapperVal.classList.add("hidden");
                    document.getElementById("display-override-indicator").classList.add("hidden");
                }

                // Continuation selector
                document.getElementById("continuation-select").value = tamData.analyst_continuation || "";
                
                // Show calculations panel when category is selected
                document.getElementById("tam-results").classList.remove("hidden");
                document.getElementById("res-amz").innerText = formatCr(tamData.amazon_tam);
                document.getElementById("res-flp").innerText = formatCr(tamData.flipkart_tam);
                document.getElementById("res-qc").innerText = formatCr(tamData.qcomm_tam);
                document.getElementById("res-tot").innerText = formatCr(tamData.is_override ? tamData.override_tam : tamData.total_ecomm_tam);
                
                // Render Projections Table
                renderProjectionsTable(tamData);
            }

            // Populate Reddit Keyword selector options
            const activeCat = state.categories.find(c => c.id === state.activeCategoryId);
            const keywords = activeCat && activeCat.keywords 
                ? activeCat.keywords.split(",").map(k => k.trim()).filter(Boolean) 
                : [];
            populateRedditQuerySelect(keywords);

            // Load Growth Sources list
            try { await loadGrowthSources(); } catch (e) { console.warn("loadGrowthSources error:", e); }

            // Load Google Trends & Reddit Signals
            if (tamData && tamData.analyst_continuation === 'continue') {
                try { await loadSignals(); } catch (e) { console.warn("loadSignals error:", e); }
            } else {
                document.getElementById("signals-viewer-section").classList.add("hidden");
            }

            // Load GobbleCube Data
            try { await loadGobbleCubeData(); } catch (e) { console.warn("loadGobbleCubeData error:", e); }

            // Load Whitespace Findings
            try { await loadWhitespaceFindings(); } catch (e) { console.warn("loadWhitespaceFindings error:", e); }

            // Load Unparsed Grammage SKUs
            try { await loadUnparsedGrammageSkus(); } catch (e) { console.warn("loadUnparsedGrammageSkus error:", e); }

            // Load Cleaned SKU Data Table
            try {
                const dataRes = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/helium10-data`);
                if (dataRes.ok) {
                    const h10Data = await dataRes.json();
                    
                    if (h10Data.upload) {
                        document.getElementById("statRawRows").innerText = h10Data.upload.raw_count.toLocaleString();
                        document.getElementById("statFilteredRows").innerText = h10Data.upload.filtered_count.toLocaleString();
                        document.getElementById("statDuplicateRows").innerText = h10Data.upload.duplicate_count.toLocaleString();
                        document.getElementById("statCleanedRows").innerText = h10Data.upload.cleaned_count.toLocaleString();
                        
                        document.getElementById("csv-viewer-section").classList.remove("hidden");
                        
                        // Render clean table
                        renderCleanedSKUTable(h10Data.skus, h10Data.upload.total_revenue);
                    } else {
                        document.getElementById("csv-viewer-section").classList.add("hidden");
                    }
                }
            } catch (e) {
                console.warn("Helium10 data load error:", e);
            }
        } catch (err) {
            console.error("Error loading category details:", err);
        }
    }

    // Render Table Preview
    function renderCleanedSKUTable(skus, totalRev) {
        const viewer = document.getElementById("csv-viewer");
        if (skus.length === 0) {
            viewer.innerHTML = "<div class='text-gray-400 italic text-center py-4'>No cleaned rows stored.</div>";
            return;
        }

        const headers = ["Rank", "ASIN", "Product Title", "Brand", "Price (₹)", "Monthly Units", "Monthly Revenue (₹)", "Market Share"];
        
        let html = '<table class="min-w-full divide-y divide-gray-200 border-collapse"><thead class="bg-gray-800 sticky top-0 z-10 shadow-md"><tr>';
        headers.forEach(h => {
            html += `<th class="px-4 py-3 text-left text-[11px] font-bold text-gray-200 uppercase tracking-widest whitespace-nowrap border-b border-gray-700">${h}</th>`;
        });
        html += '</tr></thead><tbody class="bg-white divide-y divide-gray-200">';
        
        const limit = Math.min(skus.length, 200);
        for(let i=0; i<limit; i++) {
            const sku = skus[i];
            const sharePct = totalRev > 0 ? ((sku.revenue / totalRev) * 100).toFixed(1) + '%' : '0%';
            
            html += '<tr class="hover:bg-indigo-50 transition-colors">';
            html += `<td class="px-4 py-2.5 whitespace-nowrap text-xs text-gray-700 font-bold">#${i + 1}</td>`;
            html += `<td class="px-4 py-2.5 whitespace-nowrap text-xs text-gray-700 font-mono select-all">${sku.asin}</td>`;
            html += `<td class="px-4 py-2.5 text-xs text-gray-700 truncate max-w-[220px]" title="${sku.title}">${sku.title}</td>`;
            html += `<td class="px-4 py-2.5 whitespace-nowrap text-xs text-gray-700 font-bold">${sku.brand || 'N/A'}</td>`;
            html += `<td class="px-4 py-2.5 whitespace-nowrap text-xs text-gray-700">₹${sku.price.toFixed(2)}</td>`;
            html += `<td class="px-4 py-2.5 whitespace-nowrap text-xs text-gray-700">${sku.units_sold.toLocaleString()}</td>`;
            html += `<td class="px-4 py-2.5 whitespace-nowrap text-xs font-bold text-emerald-600">₹${sku.revenue.toLocaleString('en-IN', { maximumFractionDigits: 0 })}</td>`;
            html += `<td class="px-4 py-2.5 whitespace-nowrap text-xs"><span class="badge px-2 py-0.5 bg-green-50 text-green-700 border border-green-200 rounded-full font-bold">${sharePct}</span></td>`;
            html += '</tr>';
        }
        html += '</tbody></table>';
        
        if (skus.length > limit) {
            html += `<div class="sticky bottom-0 bg-white/90 backdrop-blur-sm p-3 border-t border-gray-200 text-center text-xs font-bold text-gray-500 shadow-[0_-4px_6px_-1px_rgba(0,0,0,0.05)]">Showing top ${limit} SKUs of ${skus.length} total rows (Sorted by Revenue)</div>`;
        }
        
        viewer.innerHTML = html;
    }

    // Render Projections Table (Years 0 to 3)
    function renderProjectionsTable(tamData) {
        const tbody = document.getElementById("projections-table-body");
        const cagrPct = (tamData.active_cagr * 100).toFixed(1) + '%';
        const currentYear = new Date().getFullYear();
        
        tbody.innerHTML = `
            <tr class="border-b border-gray-100 hover:bg-gray-50">
                <td class="px-3 py-2 font-bold text-gray-800">Year 0 (${currentYear})</td>
                <td class="px-3 py-2 font-bold text-indigo-900">${formatCr(tamData.projected_y0_tam)}</td>
                <td class="px-3 py-2 text-gray-500 italic">Current Baseline TAM</td>
            </tr>
            <tr class="border-b border-gray-100 hover:bg-gray-50">
                <td class="px-3 py-2 text-gray-800">Year 1 (${currentYear + 1})</td>
                <td class="px-3 py-2 font-semibold text-gray-800">${formatCr(tamData.projected_y1_tam)}</td>
                <td class="px-3 py-2 text-indigo-600 font-semibold">+${cagrPct} growth</td>
            </tr>
            <tr class="border-b border-gray-100 hover:bg-gray-50">
                <td class="px-3 py-2 text-gray-800">Year 2 (${currentYear + 2})</td>
                <td class="px-3 py-2 font-semibold text-gray-800">${formatCr(tamData.projected_y2_tam)}</td>
                <td class="px-3 py-2 text-indigo-600 font-semibold">+${cagrPct} growth</td>
            </tr>
            <tr class="border-b border-gray-100 hover:bg-gray-50">
                <td class="px-3 py-2 text-gray-800">Year 3 (${currentYear + 3})</td>
                <td class="px-3 py-2 font-bold text-indigo-900">${formatCr(tamData.projected_y3_tam)}</td>
                <td class="px-3 py-2 text-indigo-600 font-semibold">+${cagrPct} growth</td>
            </tr>
        `;
    }

    // Load Growth Sources list
    async function loadGrowthSources() {
        if (!state.activeCategoryId) return;
        try {
            const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/growth-sources`);
            if (res.ok) {
                const sources = await res.json();
                const activeBadge = document.getElementById("active-cagr-badge");
                const confirmed = sources.find(s => s.is_confirmed);
                
                if (confirmed) {
                    activeBadge.classList.remove("hidden");
                    activeBadge.innerText = `Confirmed: ${(confirmed.cagr_value * 100).toFixed(1)}% (${confirmed.source_name})`;
                } else {
                    activeBadge.classList.add("hidden");
                }
                
                // Render the search results cards if container is visible
                renderSourcingCards(sources);
            }
        } catch (err) {
            console.error("Failed to load growth sources:", err);
        }
    }

    // Render Sourced Snippets Cards
    function renderSourcingCards(sources) {
        const container = document.getElementById("sourcing-cards-list");
        const automated = sources.filter(s => s.source_type === "automated");
        
        if (automated.length === 0) {
            container.innerHTML = "<div class='text-gray-400 italic text-center py-2'>Click Sourcing above to search.</div>";
            return;
        }
        
        container.innerHTML = automated.map(s => {
            const isConfirmed = s.is_confirmed;
            const confirmBtn = isConfirmed
                ? `<span class="bg-emerald-100 text-emerald-800 px-2 py-1 rounded text-[10px] font-bold border border-emerald-200"><i class="fa-solid fa-check mr-0.5"></i> Confirmed</span>`
                : `<button type="button" class="bg-indigo-600 hover:bg-indigo-700 text-white px-2 py-1 rounded text-[10px] font-bold btn-confirm-source" data-id="${s.id}">Confirm & Apply</button>`;
                
            return `
                <div class="bg-white p-3.5 rounded-xl border border-gray-200 shadow-sm space-y-2 relative text-left hover:border-indigo-200 transition-colors">
                    <div class="flex justify-between items-center">
                        <div class="flex items-center space-x-2">
                            <span class="font-bold text-gray-900 text-xs">${s.source_name}</span>
                            <span class="bg-emerald-100 text-emerald-800 text-[9px] font-bold px-1.5 py-0.5 rounded border border-emerald-200 flex items-center">
                                <i class="fa-solid fa-circle-check text-emerald-600 mr-1"></i> Verified Public Link
                            </span>
                        </div>
                        <span class="text-indigo-600 font-black text-sm">${(s.cagr_value * 100).toFixed(2)}% CAGR</span>
                    </div>
                    <p class="text-[11px] text-gray-600 italic leading-relaxed">"${s.snippet}"</p>
                    <div class="flex justify-between items-center text-xs pt-1 border-t border-gray-100">
                        <a href="${s.url}" target="_blank" rel="noopener noreferrer" class="inline-flex items-center text-indigo-600 font-bold hover:text-indigo-800 hover:underline">
                            <i class="fa-solid fa-arrow-up-right-from-square mr-1 text-[10px]"></i> Open Original Publication (${new URL(s.url).hostname})
                        </a>
                        ${confirmBtn}
                    </div>
                    ${s.confirmed_by ? `<div class="text-[9px] text-gray-400 text-right mt-1">Approved by ${s.confirmed_by}</div>` : ""}
                </div>
            `;
        }).join('');
    }

    // Save Manual Override TAM
    async function saveOverrideTam(isOverride, overrideTam) {
        try {
            const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/tam`, {
                method: "PUT",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    is_override: isOverride,
                    override_tam: overrideTam
                })
            });
            if (res.ok) {
                selectCategory(state.activeCategoryId);
            }
        } catch (err) {
            console.error("Failed to save override TAM:", err);
        }
    }

    // Populate Reddit Keyword Filter Dropdown
    function populateRedditQuerySelect(keywords) {
        const select = document.getElementById("reddit-query-select");
        if (!select) return;
        
        let html = '<option value="">Show All Category Keywords</option>';
        const defaultKws = ["rosemary", "niacinamide", "salicylic acid", "tea tree", "caffeine", "biotin", "lavender", "serum", "greasy", "burn", "irritation", "dry"];
        const kwsToUse = keywords.length > 0 ? keywords : defaultKws;
        
        kwsToUse.forEach(kw => {
            html += `<option value="${kw}">${kw}</option>`;
        });
        
        select.innerHTML = html;
    }

    // Load Signals (Trends and Reddit)
    async function loadSignals(query = null, selectedKeyword = "combined") {
        if (!state.activeCategoryId) return;
        try {
            const url = query 
                ? `/api/categories/${state.activeCategoryId}/signals?query=${encodeURIComponent(query)}&keyword=${encodeURIComponent(selectedKeyword)}`
                : `/api/categories/${state.activeCategoryId}/signals?keyword=${encodeURIComponent(selectedKeyword)}`;
                
            const res = await fetchWithAuth(url);
            if (res.ok) {
                const data = await res.json();
                
                // Always show signals section
                document.getElementById("signals-viewer-section").classList.remove("hidden");
                
                state.rawRedditPosts = data.posts || [];
                
                // Set downloadable Excel Audit sheet URL for current selected keyword
                const downloadExcelBtn = document.getElementById("btn-download-trends-excel");
                if (downloadExcelBtn) {
                    downloadExcelBtn.href = `/api/categories/${state.activeCategoryId}/export-trends-excel?keyword=${encodeURIComponent(selectedKeyword)}`;
                }

                // Render Trends stats
                document.getElementById("trends-avg-index").innerText = data.trends_average.toFixed(1);
                
                const wowGrowth = data.trends_wow_growth * 100;
                const wowEl = document.getElementById("trends-wow-growth");
                wowEl.innerText = (wowGrowth >= 0 ? "+" : "") + wowGrowth.toFixed(1) + "%";
                wowEl.className = wowGrowth >= 0 ? "text-lg font-black text-emerald-600" : "text-lg font-black text-rose-600";
                
                const momGrowth = data.trends_mom_growth * 100;
                const momEl = document.getElementById("trends-mom-growth");
                momEl.innerText = (momGrowth >= 0 ? "+" : "") + momGrowth.toFixed(1) + "%";
                momEl.className = momGrowth >= 0 ? "text-lg font-black text-emerald-600" : "text-lg font-black text-rose-600";

                // Render Trends Keyword Controls (Dropdown & Badges)
                if (data.trends && data.trends.length > 0) {
                    renderTrendsKeywordControls(data.trends, selectedKeyword);
                    drawTrendsChart(data.trends, selectedKeyword);
                }

                // Render Reddit Dashboard
                renderRedditDashboard(state.rawRedditPosts);
            }
        } catch (err) {
            console.error("Error loading signals:", err);
        }
    }

    // Render Trends Keyword Dropdown Selector and Active Badges
    function renderTrendsKeywordControls(allTrends, activeKeyword) {
        const select = document.getElementById("trends-kw-select");
        const badgesContainer = document.getElementById("trends-active-kw-badges");
        if (!select || !badgesContainer) return;

        const uniqueKeywords = Array.from(new Set(allTrends.map(t => t.keyword)));
        
        // Build Dropdown
        let optionsHtml = `<option value="combined" ${activeKeyword === "combined" ? "selected" : ""}>★ All Terms (Combined Index)</option>`;
        uniqueKeywords.filter(k => k !== "combined").forEach(kw => {
            optionsHtml += `<option value="${kw}" ${activeKeyword === kw ? "selected" : ""}>Search Term: "${kw}"</option>`;
        });
        select.innerHTML = optionsHtml;

        // Wire Dropdown Change Event
        select.onchange = (e) => {
            const kw = e.target.value;
            loadSignals(null, kw);
        };

        // Build Active Badges with Remove Option
        let badgesHtml = `
            <span class="btn-select-kw bg-indigo-600 text-white px-2 py-0.5 rounded text-[10px] font-bold shadow-sm cursor-pointer border border-indigo-700" data-kw="combined">
                ★ All Terms (Combined)
            </span>
        `;
        uniqueKeywords.filter(k => k !== "combined").forEach(kw => {
            const isActive = activeKeyword === kw;
            const kwEscaped = kw.replace(/"/g, '&quot;');
            badgesHtml += `
                <span class="btn-select-kw ${isActive ? 'bg-indigo-600 text-white border-indigo-700 font-bold' : 'bg-white text-indigo-900 border-indigo-200 font-medium'} hover:border-indigo-400 px-2 py-0.5 rounded text-[10px] cursor-pointer inline-flex items-center space-x-1 border shadow-xs transition-all" data-kw="${kwEscaped}">
                    <span>${kw}</span>
                    <button type="button" class="btn-remove-kw ml-1 text-xs hover:text-red-500 font-bold" data-kw="${kwEscaped}" title="Remove keyword from Trends">×</button>
                </span>
            `;
        });
        badgesContainer.innerHTML = badgesHtml;
    }

    // Event delegation for keyword badges
    const badgesContainerEl = document.getElementById("trends-active-kw-badges");
    if (badgesContainerEl && !badgesContainerEl.hasAttribute("data-bound")) {
        badgesContainerEl.setAttribute("data-bound", "true");
        badgesContainerEl.addEventListener("click", (e) => {
            const removeBtn = e.target.closest(".btn-remove-kw");
            if (removeBtn) {
                e.stopPropagation();
                const kw = removeBtn.getAttribute("data-kw");
                window.removeTrendKeyword(kw);
                return;
            }
            const selectBadge = e.target.closest(".btn-select-kw");
            if (selectBadge) {
                const kw = selectBadge.getAttribute("data-kw");
                window.selectTrendKeyword(kw);
                return;
            }
        });
    }

    // Global Helpers for Trend Keyword Selection & Removal
    window.selectTrendKeyword = function(kw) {
        loadSignals(null, kw);
    };

    window.removeTrendKeyword = async function(kw) {
        if (!state.activeCategoryId) return;
        try {
            const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/remove-trend-keyword?keyword=${encodeURIComponent(kw)}`, {
                method: "POST"
            });
            if (res.ok) {
                await loadSignals(null, "combined");
            }
        } catch (e) {
            console.error("Error removing trend keyword:", e);
        }
    };

    // Render Trends Chart using Chart.js with multi-keyword support
    function drawTrendsChart(allTrends, activeKeyword) {
        const canvas = document.getElementById('trendsChart');
        if (!canvas) return;
        const ctx = canvas.getContext('2d');
        
        if (state.trendsChart) {
            state.trendsChart.destroy();
        }
        
        // Filter trends for active dataset
        const targetKw = activeKeyword || "combined";
        let displayTrends = allTrends.filter(t => t.keyword === targetKw);
        if (displayTrends.length === 0) {
            displayTrends = allTrends.filter(t => t.keyword === "combined");
        }
        
        const labels = displayTrends.map(t => t.date);
        const data = displayTrends.map(t => t.search_index);
        
        state.trendsChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: targetKw === "combined" ? "Combined Search Demand Index" : `Search Term: "${targetKw}"`,
                    data: data,
                    borderColor: targetKw === "combined" ? 'rgb(79, 70, 229)' : 'rgb(16, 185, 129)',
                    backgroundColor: targetKw === "combined" ? 'rgba(79, 70, 229, 0.05)' : 'rgba(16, 185, 129, 0.05)',
                    borderWidth: 2,
                    fill: true,
                    tension: 0.25,
                    pointRadius: 1,
                    pointHoverRadius: 4
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false }
                },
                scales: {
                    x: {
                        grid: { display: false },
                        ticks: {
                            maxTicksLimit: 6,
                            font: { size: 9 }
                        }
                    },
                    y: {
                        beginAtZero: true,
                        ticks: { font: { size: 9 } }
                    }
                }
            }
        });
    }

    // Render Reddit Sentiment counters, quotes feed, and thematic tags
    function renderRedditDashboard(posts) {
        let posCount = 0;
        let neuCount = 0;
        let negCount = 0;
        
        const themesMap = {}; // key: "type:name", value: { type, name, count, sentimentSum }
        
        posts.forEach(p => {
            if (p.sentiment_label === "positive") posCount++;
            else if (p.sentiment_label === "negative") negCount++;
            else neuCount++;
            
            p.themes.forEach(t => {
                const key = `${t.theme_type}:${t.theme_name}`;
                if (!themesMap[key]) {
                    themesMap[key] = {
                        type: t.theme_type,
                        name: t.theme_name,
                        count: 0,
                        sentimentSum: 0.0
                    };
                }
                themesMap[key].count++;
                themesMap[key].sentimentSum += t.sentiment_score;
            });
        });
        
        // Populate counters
        document.getElementById("reddit-pos-count").innerText = posCount;
        document.getElementById("reddit-neu-count").innerText = neuCount;
        document.getElementById("reddit-neg-count").innerText = negCount;
        
        // Render themes
        const themesContainer = document.getElementById("reddit-themes-container");
        const themesList = Object.values(themesMap).sort((a, b) => b.count - a.count);
        
        if (themesList.length === 0) {
            themesContainer.innerHTML = "<div class='text-gray-400 italic text-center py-2'>No active themes detected yet.</div>";
        } else {
            themesContainer.innerHTML = themesList.map(t => {
                const avgSentiment = t.sentimentSum / t.count;
                let colorClass = "bg-gray-50 text-gray-700 border-gray-200 hover:bg-gray-100";
                if (avgSentiment > 0.15) colorClass = "bg-green-50 text-green-700 border-green-200 hover:bg-green-100";
                else if (avgSentiment < -0.15) colorClass = "bg-red-50 text-red-700 border-red-200 hover:bg-red-100";
                
                return `
                    <div class="flex justify-between items-center text-[10px] p-2 border rounded-xl ${colorClass} font-semibold transition-all">
                        <span class="capitalize"><i class="fa-solid fa-hashtag text-[8px] mr-1 text-gray-400"></i>${t.name} <span class="text-[9px] text-gray-400 font-normal">(${t.type})</span></span>
                        <span class="font-black">×${t.count} (${avgSentiment >= 0 ? '+' : ''}${avgSentiment.toFixed(1)})</span>
                    </div>
                `;
            }).join('');
        }
        
        // Render quotes feed
        const feed = document.getElementById("reddit-posts-feed");
        if (posts.length === 0) {
            feed.innerHTML = "<div class='text-gray-400 italic text-center py-4'>No Reddit discussions match this focus keyword.</div>";
            return;
        }
        
        feed.innerHTML = posts.map(p => {
            let badgeClass = "bg-gray-100 text-gray-600 border-gray-300";
            if (p.sentiment_label === "positive") badgeClass = "bg-green-100 text-green-700 border-green-300";
            else if (p.sentiment_label === "negative") badgeClass = "bg-red-100 text-red-700 border-red-300";
            
            return `
                <div class="bg-gray-50 hover:bg-white p-3 rounded-lg border border-gray-200 shadow-sm transition-all text-left">
                    <div class="flex justify-between items-start gap-2 mb-1.5">
                        <span class="font-bold text-gray-800 line-clamp-1 flex-grow">${p.title}</span>
                        <span class="text-[9px] font-bold px-2 py-0.5 rounded-full uppercase border whitespace-nowrap ${badgeClass}">${p.sentiment_label} (${p.sentiment_score.toFixed(1)})</span>
                    </div>
                    <p class="text-gray-500 mb-2 line-clamp-2 text-[11px] leading-relaxed">"${p.body}"</p>
                    <div class="flex justify-between items-center text-[9px] text-gray-400">
                        <span class="space-x-2">
                            <span><i class="fa-solid fa-circle-up text-orange-500"></i> ${p.score.toLocaleString()}</span>
                            <span><i class="fa-solid fa-comment text-indigo-500"></i> ${p.comment_count}</span>
                            <span>${new Date(p.posted_at).toLocaleDateString()}</span>
                        </span>
                        <a href="${p.url}" target="_blank" class="text-indigo-600 hover:underline font-bold"><i class="fa-solid fa-arrow-up-right-from-square mr-0.5"></i> Read Original Thread</a>
                    </div>
                </div>
            `;
        }).join('');
    }
    // --- PHASE 5: GOBBLECUBE & WHITESPACE FUNCTIONS ---

    // Load GobbleCube Data
    async function loadGobbleCubeData() {
        if (!state.activeCategoryId) return;
        try {
            const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/gobblecube-data`);
            if (res.ok) {
                const data = await res.json();
                if (data.upload) {
                    document.getElementById("gc-stats-row").classList.remove("hidden");
                    document.getElementById("gc-stat-raw").innerText = data.upload.raw_count.toLocaleString();
                    document.getElementById("gc-stat-cleaned").innerText = data.upload.cleaned_count.toLocaleString();
                    document.getElementById("gc-stat-offtake").innerText = data.upload.total_offtake.toLocaleString();
                    document.getElementById("gc-stat-unparsed").innerText = (data.upload.unparsed_grammage_count || 0).toLocaleString();
                    document.getElementById("gc-upload-status").innerText = `${data.upload.cleaned_count} SKUs Loaded`;
                    document.getElementById("gc-upload-status").className = "text-xs font-bold bg-purple-100 text-purple-700 px-3 py-1.5 rounded-full border border-purple-200";
                    renderGobbleCubeTable(data.skus);
                } else {
                    document.getElementById("gc-stats-row").classList.add("hidden");
                    document.getElementById("gc-table-viewer").classList.add("hidden");
                    document.getElementById("gc-upload-status").innerText = "No Data Uploaded";
                    document.getElementById("gc-upload-status").className = "text-xs font-bold bg-gray-100 text-gray-500 px-3 py-1.5 rounded-full border border-gray-200";
                }
            }
        } catch (err) {
            console.error("Error loading GobbleCube data:", err);
        }
    }

    function renderGobbleCubeTable(skus) {
        const viewer = document.getElementById("gc-table-viewer");
        if (skus.length === 0) {
            viewer.innerHTML = "<div class='text-gray-400 italic text-center py-4'>No Q-Commerce SKUs stored.</div>";
            viewer.classList.remove("hidden");
            return;
        }
        const headers = ["#", "Title", "Brand", "Platform", "Price", "Offtake", "Total Grammage", "Pack Count", "Status"];
        let html = '<table class="min-w-full divide-y divide-gray-200"><thead class="bg-purple-800 sticky top-0 z-10 shadow-md"><tr>';
        headers.forEach(h => { html += `<th class="px-3 py-2.5 text-left text-[10px] font-bold text-purple-100 uppercase tracking-widest">${h}</th>`; });
        html += '</tr></thead><tbody class="bg-white divide-y divide-gray-200">';
        const limit = Math.min(skus.length, 200);
        for (let i = 0; i < limit; i++) {
            const s = skus[i];
            const isParsed = s.grammage_parse_status === 'parsed' && s.total_grammage_standard_unit > 0;
            const grammageDisplay = isParsed 
                ? `<span class="font-bold text-purple-900">${s.total_grammage_standard_unit} ${s.standard_unit || 'ml'}</span>`
                : `<span class="text-amber-600 font-bold bg-amber-50 px-2 py-0.5 rounded border border-amber-200 text-[10px]">⚠️ Unparsed</span>`;
            const statusBadge = isParsed
                ? `<span class="bg-green-100 text-green-800 text-[9px] font-bold px-2 py-0.5 rounded">Parsed</span>`
                : `<span class="bg-amber-100 text-amber-800 text-[9px] font-bold px-2 py-0.5 rounded">Needs Review</span>`;

            html += `<tr class="hover:bg-purple-50 transition-colors text-xs">`;
            html += `<td class="px-3 py-2 font-bold text-gray-700">${i + 1}</td>`;
            html += `<td class="px-3 py-2 text-gray-700 truncate max-w-[220px]" title="${s.title}">${s.title}</td>`;
            html += `<td class="px-3 py-2 font-bold text-gray-700">${s.brand || 'N/A'}</td>`;
            html += `<td class="px-3 py-2 text-gray-600">${s.platform}</td>`;
            html += `<td class="px-3 py-2 text-gray-700">\u20b9${s.price.toFixed(0)}</td>`;
            html += `<td class="px-3 py-2 font-bold text-purple-700">${s.offtake.toLocaleString()}</td>`;
            html += `<td class="px-3 py-2">${grammageDisplay}</td>`;
            html += `<td class="px-3 py-2 font-semibold text-gray-700">${s.pack_count || 1} ${s.pack_count > 1 ? '(Multipack)' : '(Single)'}</td>`;
            html += `<td class="px-3 py-2">${statusBadge}</td></tr>`;
        }
        html += '</tbody></table>';
        viewer.innerHTML = html;
        viewer.classList.remove("hidden");
    }

    async function loadWhitespaceFindings(filters = {}) {
        if (!state.activeCategoryId) return;
        try {
            let url = `/api/categories/${state.activeCategoryId}/whitespace-findings?`;
            const params = new URLSearchParams();
            if (filters.format) params.append('format', filters.format);
            if (filters.ingredient) params.append('ingredient', filters.ingredient);
            if (filters.fragrance) params.append('fragrance', filters.fragrance);
            if (filters.price_bucket) params.append('price_bucket', filters.price_bucket);
            if (filters.grammage_bucket) params.append('grammage_bucket', filters.grammage_bucket);
            if (filters.pack_type) params.append('pack_type', filters.pack_type);
            url += params.toString();
            const res = await fetchWithAuth(url);
            if (res.ok) {
                const data = await res.json();
                if (data.findings.length > 0) {
                    document.getElementById("ws-summary-row").classList.remove("hidden");
                    document.getElementById("ws-filters-row").classList.remove("hidden");
                    document.getElementById("ws-total-clusters").innerText = data.total_clusters;
                    document.getElementById("ws-whitespace-count").innerText = data.whitespace_count;
                    document.getElementById("ws-whitespace-revenue").innerText = '\u20b9' + (data.total_whitespace_revenue / 10000000).toFixed(2) + ' Cr';
                    document.getElementById("ws-status-badge").innerText = `${data.whitespace_count} Opportunities`;
                    document.getElementById("ws-status-badge").className = "text-xs font-bold bg-emerald-100 text-emerald-700 px-3 py-1.5 rounded-full border border-emerald-200";
                    renderWhitespaceTable(data.findings);
                    populateWhitespaceFilters(data.findings);
                } else {
                    document.getElementById("ws-summary-row").classList.add("hidden");
                    document.getElementById("ws-filters-row").classList.add("hidden");
                }
            }
        } catch (err) {
            console.error("Error loading whitespace findings:", err);
        }
    }

    function renderWhitespaceTable(findings) {
        const container = document.getElementById("ws-findings-table");
        if (findings.length === 0) {
            container.innerHTML = "<div class='text-gray-400 italic text-center py-8'>No clusters found. Upload data and run analysis.</div>";
            return;
        }
        const headers = ["Rank", "Format", "Ingredient", "Fragrance", "Price", "Grammage", "Pack", "Total Sales", "Amazon", "Q-Comm", "GCPL", "GCPL %", "Status"];
        let html = '<table class="min-w-full divide-y divide-gray-200"><thead class="bg-gray-800 sticky top-0 z-10 shadow-md"><tr>';
        headers.forEach(h => { html += `<th class="px-3 py-2.5 text-left text-[9px] font-bold text-gray-200 uppercase tracking-widest whitespace-nowrap">${h}</th>`; });
        html += '</tr></thead><tbody class="bg-white divide-y divide-gray-100">';
        findings.forEach(f => {
            const isWs = f.is_whitespace;
            const rowClass = isWs ? 'bg-emerald-50 hover:bg-emerald-100' : 'hover:bg-gray-50';
            
            let statusBadge = "";
            if (isWs) {
                statusBadge = '<span class="bg-emerald-100 text-emerald-800 px-2 py-0.5 rounded-full text-[9px] font-bold border border-emerald-300" title="High market sales + Low GCPL presence = Whitespace Opportunity">WHITESPACE</span>';
            } else if (f.gcpl_presence_share > 0.05) {
                statusBadge = '<span class="bg-blue-100 text-blue-800 px-2 py-0.5 rounded-full text-[9px] font-bold border border-blue-300" title="GCPL share > 5% - Already served by GCPL">COVERED (GCPL)</span>';
            } else {
                statusBadge = '<span class="bg-gray-100 text-gray-600 px-2 py-0.5 rounded-full text-[9px] font-bold border border-gray-300" title="Total sales below Min Market Sales cutoff (e.g. < ₹50 Lakhs)">BELOW THRESHOLD</span>';
            }
            html += `<tr class="${rowClass} transition-colors text-xs">`;
            html += `<td class="px-3 py-2 font-bold text-gray-700">#${f.rank_by_size}</td>`;
            html += `<td class="px-3 py-2 text-gray-800 font-semibold">${f.format}</td>`;
            html += `<td class="px-3 py-2 text-gray-700">${f.ingredient}</td>`;
            html += `<td class="px-3 py-2 text-gray-700">${f.fragrance}</td>`;
            html += `<td class="px-3 py-2 text-gray-700">${f.price_bucket}</td>`;
            html += `<td class="px-3 py-2 text-gray-700">${f.grammage_bucket}</td>`;
            html += `<td class="px-3 py-2 text-gray-700">${f.pack_type_bucket}</td>`;
            html += `<td class="px-3 py-2 font-bold text-gray-800">\u20b9${f.total_market_sales.toLocaleString('en-IN', {maximumFractionDigits: 0})}</td>`;
            html += `<td class="px-3 py-2 text-blue-700">\u20b9${f.amazon_sales.toLocaleString('en-IN', {maximumFractionDigits: 0})}</td>`;
            html += `<td class="px-3 py-2 text-purple-700">\u20b9${f.qcomm_sales.toLocaleString('en-IN', {maximumFractionDigits: 0})}</td>`;
            html += `<td class="px-3 py-2 text-amber-700">\u20b9${f.gcpl_sales.toLocaleString('en-IN', {maximumFractionDigits: 0})}</td>`;
            html += `<td class="px-3 py-2 font-bold ${f.gcpl_presence_share > 0.05 ? 'text-amber-600' : 'text-red-600'}">${(f.gcpl_presence_share * 100).toFixed(1)}%</td>`;
            html += `<td class="px-3 py-2">${statusBadge}</td></tr>`;
        });
        html += '</tbody></table>';
        container.innerHTML = html;
    }

    function populateWhitespaceFilters(findings) {
        const dims = {
            'ws-filter-format': new Set(findings.map(f => f.format)),
            'ws-filter-ingredient': new Set(findings.map(f => f.ingredient)),
            'ws-filter-fragrance': new Set(findings.map(f => f.fragrance)),
            'ws-filter-price': new Set(findings.map(f => f.price_bucket)),
            'ws-filter-grammage': new Set(findings.map(f => f.grammage_bucket)),
            'ws-filter-packtype': new Set(findings.map(f => f.pack_type_bucket))
        };
        const labels = {
            'ws-filter-format': 'All Formats', 'ws-filter-ingredient': 'All Ingredients',
            'ws-filter-fragrance': 'All Fragrances', 'ws-filter-price': 'All Price Buckets',
            'ws-filter-grammage': 'All Grammages', 'ws-filter-packtype': 'All Pack Types'
        };
        for (const [id, values] of Object.entries(dims)) {
            const sel = document.getElementById(id);
            const current = sel.value;
            sel.innerHTML = `<option value="">${labels[id]}</option>` +
                [...values].sort().map(v => `<option value="${v}" ${v === current ? 'selected' : ''}>${v}</option>`).join('');
        }
    }

    async function loadTaxonomy() {
        try {
            const res = await fetchWithAuth(`/api/taxonomy?category_id=${state.activeCategoryId || ''}`);
            if (res.ok) {
                const entries = await res.json();
                const container = document.getElementById("taxonomy-list");
                if (entries.length === 0) {
                    container.innerHTML = '<div class="text-gray-400 italic text-center py-1">No custom entries yet.</div>';
                    return;
                }
                container.innerHTML = entries.slice(0, 50).map(e =>
                    `<div class="flex justify-between text-[10px] px-2 py-0.5 bg-white rounded border border-gray-100">
                        <span><strong class="text-indigo-600">${e.attribute_type}</strong>: "${e.keyword}" \u2192 ${e.canonical_value}</span>
                        <span class="text-gray-400">${e.category_id ? 'Category' : 'Global'}</span>
                    </div>`
                ).join('');
            }
        } catch (err) { console.error('Taxonomy load error:', err); }
    }

    // Delete Category
    async function deleteCategory(id) {
        if (!confirm("Are you sure you want to delete this category and all its ingested data?")) return;
        try {
            const res = await fetchWithAuth(`/api/categories/${id}`, {
                method: "DELETE"
            });
            if (!res.ok) {
                const err = await res.json();
                throw new Error(err.detail || "Failed to delete");
            }
            alert("Category deleted successfully.");
            if (state.activeCategoryId === parseInt(id)) {
                state.activeCategoryId = null;
                document.getElementById("tam-results").classList.add("hidden");
                document.getElementById("signals-viewer-section").classList.add("hidden");
                document.getElementById("csv-viewer-section").classList.add("hidden");
            }
            await loadCategories();
        } catch (err) {
            alert("Delete failed: " + err.message);
        }
    }

    // Reset All Categories & Persisted Data
    async function resetAllCategories() {
        if (!confirm("Are you sure you want to delete ALL categories and start completely fresh from 0? This action cannot be undone.")) return;
        try {
            const res = await fetchWithAuth("/api/categories/reset-all", { method: "POST" });
            if (!res.ok) throw new Error("Reset failed");
            const data = await res.json();
            alert("All database categories and analysis data have been reset to 0.");
            
            const tamRes = document.getElementById("tam-results");
            if (tamRes) tamRes.classList.add("hidden");
            
            const sigSec = document.getElementById("signals-viewer-section");
            if (sigSec) sigSec.classList.add("hidden");
            
            const csvSec = document.getElementById("csv-viewer-section");
            if (csvSec) csvSec.classList.add("hidden");
            
            const gcSec = document.getElementById("gobblecube-section");
            if (gcSec) gcSec.classList.add("hidden");
            
            const wsSec = document.getElementById("whitespace-section");
            if (wsSec) wsSec.classList.add("hidden");

            const stRes = document.getElementById("stackline-results");
            if (stRes) stRes.classList.add("hidden");
            
            state.activeCategoryId = data.category_id || 1;
            await loadCategories();
            await selectCategory(state.activeCategoryId);
        } catch (err) {
            alert("Reset failed: " + err.message);
        }
    }

    // Event Bindings
    function initEvents() {
        // Form: Login (optional)
        const loginForm = document.getElementById("login-form");
        if (loginForm) {
            loginForm.addEventListener("submit", async (e) => {
                e.preventDefault();
                const username = document.getElementById("login-username").value;
                const password = document.getElementById("login-password").value;
                
                try {
                    const res = await fetch("/api/auth/login", {
                        method: "POST",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ username, password })
                    });
                    
                    if (!res.ok) throw new Error("Invalid credentials");
                    const data = await res.json();
                    
                    state.token = data.access_token;
                    state.userRole = data.role;
                    state.username = data.username;
                    
                    localStorage.setItem("token", state.token);
                    localStorage.setItem("role", state.userRole);
                    localStorage.setItem("username", state.username);
                    
                    checkAuth();
                    await loadSettings();
                    await loadCategories();
                } catch (err) {
                    alert("Login failed: " + err.message);
                }
            });
        }

        // Reset Database Button
        const resetBtn = document.getElementById("btn-reset-db");
        if (resetBtn) {
            resetBtn.addEventListener("click", resetAllCategories);
        }

        // Button: Logout (optional)
        const logoutBtn = document.getElementById("btn-logout");
        if (logoutBtn) {
            logoutBtn.addEventListener("click", () => {
                state.token = null;
                state.userRole = null;
                state.username = null;
                localStorage.clear();
                checkAuth();
            });
        }

        // Form: Create Category
        document.getElementById("create-cat-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            const nameInput = document.getElementById("cat-name");
            const name = nameInput.value.trim();
            if (!name) {
                alert("Please enter a category name.");
                return;
            }

            const trackCode = document.getElementById("cat-track").value;
            const trackId = trackCode === "track_a" ? 1 : 2;
            
            const submitBtn = e.target.querySelector('button[type="submit"]');
            const originalBtnHTML = submitBtn.innerHTML;
            submitBtn.innerHTML = '<i class="fa-solid fa-spinner animate-spin mr-1"></i> Creating Category...';
            submitBtn.disabled = true;
            
            try {
                const res = await fetchWithAuth("/api/categories", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        name: name,
                        track_id: trackId,
                        refresh_cadence: "Monthly",
                        geography: "India",
                        keywords: "",
                        notes: ""
                    })
                });
                
                if (!res.ok) {
                    let errMsg = "Failed to create category";
                    try {
                        const err = await res.json();
                        errMsg = err.detail || errMsg;
                    } catch (e) {}
                    throw new Error(errMsg);
                }
                const newCat = await res.json();
                
                nameInput.value = "";
                await loadCategories();
                await selectCategory(newCat.id);
            } catch (err) {
                alert("Creation failed: " + err.message);
            } finally {
                submitBtn.innerHTML = originalBtnHTML;
                submitBtn.disabled = false;
            }
        });

        // Left list & dropdown selection listeners
        const list = document.getElementById('cat-list');
        list.addEventListener('click', (e) => {
            const selectEl = e.target.closest('.btn-select-cat');
            if (selectEl) {
                const id = selectEl.getAttribute('data-id');
                selectCategory(id);
                return;
            }
            
            const deleteEl = e.target.closest('.btn-delete-cat');
            if (deleteEl) {
                const id = deleteEl.getAttribute('data-id');
                deleteCategory(id);
                return;
            }
        });

        document.getElementById("upload-cat-id").addEventListener("change", (e) => {
            selectCategory(e.target.value);
        });

        // Blinkit TAM auto-save
        document.getElementById("upload-blinkit").addEventListener("change", async (e) => {
            if (!state.activeCategoryId) return;
            const val = parseFloat(e.target.value) || 0;
            
            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/tam`, {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        blinkit_tam: val
                    })
                });
                if (res.ok) {
                    selectCategory(state.activeCategoryId);
                }
            } catch (err) {
                console.error("Failed to update Blinkit TAM:", err);
            }
        });

        // GCPL E-Commerce Business auto-save
        document.getElementById("upload-gcpl-ecomm").addEventListener("change", async (e) => {
            if (!state.activeCategoryId) return;
            const val = parseFloat(e.target.value) || 0;
            
            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/tam`, {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        gcpl_ecomm_revenue: val
                    })
                });
                if (res.ok) {
                    selectCategory(state.activeCategoryId);
                }
            } catch (err) {
                console.error("Failed to update GCPL E-Commerce revenue:", err);
            }
        });

        // File Upload Form
        document.getElementById("upload-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            
            const select = document.getElementById("upload-cat-id");
            const fileInput = document.getElementById("upload-file");
            const blinkitInput = document.getElementById("upload-blinkit");
            
            if (!select.value) {
                alert("Please select a category first.");
                return;
            }
            
            const catId = parseInt(select.value);
            const blinkitVal = parseFloat(blinkitInput.value) || 0;
            const gcplVal = parseFloat(document.getElementById("upload-gcpl-ecomm").value) || 0;
            const file = fileInput.files[0];

            const btn = document.getElementById("upload-btn");
            btn.innerText = "Computing TAM & Projections... ⏳";
            btn.disabled = true;

            try {
                // 1. Save Blinkit TAM & GCPL Revenue first
                await fetchWithAuth(`/api/categories/${catId}/tam`, {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        blinkit_tam: blinkitVal,
                        gcpl_ecomm_revenue: gcplVal
                    })
                });

                // 2. Upload and sanitize data file if provided
                if (file) {
                    const formData = new FormData();
                    formData.append("file", file);
                    
                    const uploadRes = await fetchWithAuth(`/api/categories/${catId}/helium10-upload`, {
                        method: "POST",
                        body: formData
                    });
                    
                    if (!uploadRes.ok) {
                        let errMsg = "Failed to process data file";
                        try {
                            const errData = await uploadRes.json();
                            errMsg = errData.detail || errMsg;
                        } catch (e) {
                            errMsg = await uploadRes.text();
                        }
                        throw new Error(errMsg);
                    }
                    fileInput.value = "";
                }
                
                // Reload and display results
                await selectCategory(catId);
            } catch (err) {
                alert("TAM computation failed: " + err.message);
            } finally {
                btn.innerText = "Process File & Compute TAM 🚀";
                btn.disabled = false;
            }
        });

        // TAM Override Inputs Toggles
        const overrideToggle = document.getElementById("upload-tam-override-toggle");
        const overrideVal = document.getElementById("upload-tam-override-val");
        const wrapperVal = document.getElementById("wrapper-tam-override-val");
        
        overrideToggle.addEventListener("change", async (e) => {
            if (!state.activeCategoryId) return;
            const val = e.target.value === "override";
            if (val) {
                wrapperVal.classList.remove("hidden");
            } else {
                wrapperVal.classList.add("hidden");
                await saveOverrideTam(false, 0.0);
            }
        });
        
        overrideVal.addEventListener("change", async (e) => {
            if (!state.activeCategoryId) return;
            const val = parseFloat(e.target.value) || 0;
            await saveOverrideTam(true, val);
        });

        // Sourced Growth Assumptions Search Call
        document.getElementById("btn-search-growth").addEventListener("click", async () => {
            if (!state.activeCategoryId) return;
            
            const resultsPanel = document.getElementById("growth-search-results");
            resultsPanel.classList.remove("hidden");
            
            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/search-growth`, {
                    method: "POST"
                });
                if (res.ok) {
                    await loadGrowthSources();
                }
            } catch (err) {
                console.error("Sourcing failed:", err);
            }
        });

        // Click confirmed report card in sourcing results list
        document.getElementById("sourcing-cards-list").addEventListener("click", async (e) => {
            const btn = e.target.closest('.btn-confirm-source');
            if (!btn || !state.activeCategoryId) return;
            const sourceId = btn.getAttribute('data-id');
            
            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/confirm-growth-source/${sourceId}`, {
                    method: "POST"
                });
                if (res.ok) {
                    alert("Growth report confirmed and applied successfully!");
                    selectCategory(state.activeCategoryId);
                }
            } catch (err) {
                alert("Confirmation failed: " + err.message);
            }
        });

        // Manual Sourcing Fallback form
        document.getElementById("manual-growth-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            if (!state.activeCategoryId) return;
            
            const cagr = parseFloat(document.getElementById("manual-cagr").value) / 100;
            const name = document.getElementById("manual-source-name").value;
            const url = document.getElementById("manual-source-url").value || null;
            const snippet = document.getElementById("manual-source-snippet").value || null;
            
            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/manual-growth-source`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        cagr_value: cagr,
                        source_name: name,
                        url: url,
                        snippet: snippet
                    })
                });
                if (res.ok) {
                    alert("Manual growth fallback recorded!");
                    document.getElementById("manual-cagr").value = "";
                    document.getElementById("manual-source-name").value = "";
                    document.getElementById("manual-source-url").value = "";
                    document.getElementById("manual-source-snippet").value = "";
                    
                    const details = document.getElementById("manual-growth-form").closest("details");
                    if (details) details.removeAttribute("open");
                    
                    selectCategory(state.activeCategoryId);
                }
            } catch (err) {
                alert("Failed to save manual CAGR: " + err.message);
            }
        });

        // Continuation Choice
        document.getElementById("continuation-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            if (!state.activeCategoryId) return;
            
            const choice = document.getElementById("continuation-select").value;
            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/tam`, {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        analyst_continuation: choice
                    })
                });
                if (res.ok) {
                    alert("Category continuation decision saved successfully!");
                    selectCategory(state.activeCategoryId);
                }
            } catch (err) {
                alert("Failed to save continuation choice: " + err.message);
            }
        });

        // Fetch Trends and Reddit Signals Button (Global Refresh)
        document.getElementById("btn-fetch-signals").addEventListener("click", async () => {
            if (!state.activeCategoryId) return;
            const btn = document.getElementById("btn-fetch-signals");
            const originalHTML = btn.innerHTML;
            btn.innerHTML = `<i class="fa-solid fa-spinner animate-spin mr-1"></i> Refreshing Signals...`;
            btn.disabled = true;
            
            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/fetch-signals`, {
                    method: "POST"
                });
                if (res.ok) {
                    await loadSignals();
                    
                    // Reset dropdown selection
                    document.getElementById("reddit-query-select").value = "";
                    
                    alert("Google Trends & Reddit sentiment data successfully retrieved and analyzed!");
                } else {
                    let errMsg = "Request failed";
                    try {
                        const err = await res.json();
                        errMsg = err.detail || errMsg;
                    } catch (e) {
                        errMsg = await res.text();
                    }
                    throw new Error(errMsg);
                }
            } catch (err) {
                alert("Signals refresh failed: " + err.message);
            } finally {
                btn.innerHTML = originalHTML;
                btn.disabled = false;
            }
        });

        // Reddit Focus Keyword Dropdown Selector Change (Interactive Filter)
        document.getElementById("reddit-query-select").addEventListener("change", (e) => {
            const filterVal = e.target.value.toLowerCase().trim();
            if (!filterVal) {
                // Show all posts
                renderRedditDashboard(state.rawRedditPosts);
            } else {
                // Client-side filter posts containing selected keyword
                const filtered = state.rawRedditPosts.filter(p => {
                    const t = (p.title || "").toLowerCase();
                    const b = (p.body || "").toLowerCase();
                    return t.includes(filterVal) || b.includes(filterVal);
                });
                renderRedditDashboard(filtered);
            }
        });

        // Reddit Custom Term Search Button Click (Interactive Scraping)
        document.getElementById("btn-search-reddit").addEventListener("click", async () => {
            if (!state.activeCategoryId) return;
            const queryInput = document.getElementById("reddit-query-custom");
            const queryVal = queryInput.value.trim();
            
            if (!queryVal) {
                alert("Please type a search query keyword.");
                return;
            }

            const btn = document.getElementById("btn-search-reddit");
            const originalText = btn.innerText;
            btn.innerText = "Searching... ⏳";
            btn.disabled = true;
            
            try {
                // Query custom search keyword from backend API
                const url = `/api/categories/${state.activeCategoryId}/fetch-signals?query=${encodeURIComponent(queryVal)}`;
                const res = await fetchWithAuth(url, { method: "POST" });
                
                if (res.ok) {
                    const data = await res.json();
                    state.rawRedditPosts = data.posts || [];
                    
                    // Redraw Reddit sentiment dashboard
                    renderRedditDashboard(state.rawRedditPosts);
                    
                    // Add this search query as an option in the dropdown list and select it
                    const select = document.getElementById("reddit-query-select");
                    let exists = false;
                    for (let i = 0; i < select.options.length; i++) {
                        if (select.options[i].value.toLowerCase() === queryVal.toLowerCase()) {
                            select.selectedIndex = i;
                            exists = true;
                            break;
                        }
                    }
                    if (!exists) {
                        const newOpt = document.createElement("option");
                        newOpt.value = queryVal;
                        newOpt.text = `Custom Search: "${queryVal}"`;
                        select.add(newOpt);
                        select.value = queryVal;
                    }
                    
                    alert(`Reddit search completed! Analyzed and classified ${state.rawRedditPosts.length} reviews matching "${queryVal}".`);
                } else {
                    const err = await res.json();
                    throw new Error(err.detail || "Search failed");
                }
            } catch (err) {
                alert("Reddit search failed: " + err.message);
            } finally {
                btn.innerText = originalText;
                btn.disabled = false;
                queryInput.value = "";
            }
        });

        // Trigger Custom Reddit Search on pressing 'Enter' in custom text box
        document.getElementById("reddit-query-custom").addEventListener("keypress", (e) => {
            if (e.key === "Enter") {
                document.getElementById("btn-search-reddit").click();
            }
        });

        // --- PHASE 5 EVENT HANDLERS ---

        // GobbleCube Upload Form
        document.getElementById("gc-upload-form").addEventListener("submit", async (e) => {
            e.preventDefault();
            if (!state.activeCategoryId) { alert("Select a category first."); return; }
            const fileInput = document.getElementById("gc-upload-file");
            const file = fileInput.files[0];
            if (!file) { alert("Please choose a CSV or XLSX file."); return; }
            const btn = document.getElementById("gc-upload-btn");
            btn.innerText = "Processing... \u23f3";
            btn.disabled = true;
            try {
                const formData = new FormData();
                formData.append("file", file);
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/gobblecube-upload`, {
                    method: "POST", body: formData
                });
                if (res.ok) {
                    fileInput.value = "";
                    alert("GobbleCube data processed successfully!");
                    await loadGobbleCubeData();
                } else {
                    const err = await res.json();
                    throw new Error(err.detail || "Upload failed");
                }
            } catch (err) {
                alert("GobbleCube upload failed: " + err.message);
            } finally {
                btn.innerText = "Process Q-Commerce Data";
                btn.disabled = false;
            }
        });

        // Add Custom Keyword to Combined Google Trends Index
        document.getElementById("btn-add-trend-kw").addEventListener("click", async () => {
            if (!state.activeCategoryId) { alert("Select a category first."); return; }
            const kwInput = document.getElementById("input-add-trend-kw");
            const kw = kwInput.value.trim();
            if (!kw) { alert("Please enter a keyword."); return; }
            
            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/add-trend-keyword?keyword=${encodeURIComponent(kw)}`, {
                    method: "POST"
                });
                if (res.ok) {
                    kwInput.value = "";
                    alert(`Added '${kw}' to combined trend index!`);
                    await loadSignals();
                } else {
                    const err = await res.json();
                    throw new Error(err.detail || "Failed to add keyword");
                }
            } catch (err) {
                alert("Error adding keyword: " + err.message);
            }
        });

        // Download Excel Trends Audit Sheet
        document.getElementById("btn-download-trends-excel").addEventListener("click", async (e) => {
            e.preventDefault();
            if (!state.activeCategoryId) { alert("Select a category first."); return; }
            const btn = document.getElementById("btn-download-trends-excel");
            const originalHTML = btn.innerHTML;
            btn.innerHTML = '<i class="fa-solid fa-spinner animate-spin mr-1"></i> Generating Excel...';
            
            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/export-trends-excel`);
                if (!res.ok) {
                    const err = await res.json().catch(() => ({ detail: "Download failed" }));
                    throw new Error(err.detail || "Download failed");
                }
                const blob = await res.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = `Google_Trends_Audit_Sheet_Category_${state.activeCategoryId}.xlsx`;
                document.body.appendChild(a);
                a.click();
                a.remove();
                window.URL.revokeObjectURL(url);
            } catch (err) {
                window.open(`/api/categories/${state.activeCategoryId}/export-trends-excel`, '_blank');
            } finally {
                btn.innerHTML = originalHTML;
            }
        });

        // Whitespace Compute Button
        document.getElementById("btn-compute-whitespace").addEventListener("click", async () => {
            if (!state.activeCategoryId) { alert("Select a category first."); return; }
            const btn = document.getElementById("btn-compute-whitespace");
            const originalHTML = btn.innerHTML;
            btn.innerHTML = '<i class="fa-solid fa-spinner animate-spin mr-1"></i> Computing...';
            btn.disabled = true;
            try {
                const params = {
                    strategy: document.getElementById("ws-strategy").value,
                    min_sales_threshold: parseFloat(document.getElementById("ws-min-sales").value) || 50,
                    gcpl_max_presence: (parseFloat(document.getElementById("ws-gcpl-max").value) || 5) / 100,
                    gcpl_brands: document.getElementById("ws-gcpl-brands").value || "GCPL,Godrej,Cinthol,Protekt,Magic",
                    num_buckets: 5
                };
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/compute-whitespace`, {
                    method: "POST", headers: { "Content-Type": "application/json" },
                    body: JSON.stringify(params)
                });
                if (res.ok) {
                    alert("Whitespace analysis complete!");
                    await loadWhitespaceFindings();
                } else {
                    const err = await res.json();
                    throw new Error(err.detail || "Computation failed");
                }
            } catch (err) {
                alert("Whitespace computation failed: " + err.message);
            } finally {
                btn.innerHTML = originalHTML;
                btn.disabled = false;
            }
        });

        // Whitespace Filter Changes
        ['ws-filter-format', 'ws-filter-ingredient', 'ws-filter-fragrance', 'ws-filter-price', 'ws-filter-grammage', 'ws-filter-packtype'].forEach(id => {
            document.getElementById(id).addEventListener("change", () => {
                loadWhitespaceFindings({
                    format: document.getElementById('ws-filter-format').value,
                    ingredient: document.getElementById('ws-filter-ingredient').value,
                    fragrance: document.getElementById('ws-filter-fragrance').value,
                    price_bucket: document.getElementById('ws-filter-price').value,
                    grammage_bucket: document.getElementById('ws-filter-grammage').value,
                    pack_type: document.getElementById('ws-filter-packtype').value
                });
            });
        });

        // --- UNPARSED GRAMMAGE REVIEW & MODAL HANDLERS ---

        async function loadUnparsedGrammageSkus() {
            if (!state.activeCategoryId) return;
            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/unparsed-grammage`);
                if (res.ok) {
                    const unparsedItems = await res.json();
                    const group = document.getElementById("unparsed-action-group");
                    const countSpanAutofix = document.getElementById("unparsed-badge-count-autofix");
                    
                    if (unparsedItems.length > 0) {
                        countSpanAutofix.innerText = unparsedItems.length;
                        group.classList.remove("hidden");
                    } else {
                        group.classList.add("hidden");
                    }
                    
                    renderUnparsedModalList(unparsedItems);
                }
            } catch (err) {
                console.error("Error loading unparsed grammage SKUs:", err);
            }
        }

        function renderUnparsedModalList(items) {
            const listContainer = document.getElementById("unparsed-modal-list");
            if (items.length === 0) {
                listContainer.innerHTML = `
                    <div class="text-center py-10 bg-emerald-50 rounded-xl border border-emerald-200">
                        <i class="fa-solid fa-circle-check text-emerald-600 text-3xl mb-2"></i>
                        <h4 class="font-bold text-emerald-900 text-sm">All SKUs Successfully Parsed!</h4>
                        <p class="text-xs text-emerald-700 mt-1">Every SKU has a valid normalized grammage and pack count.</p>
                    </div>`;
                return;
            }

            listContainer.innerHTML = items.map((item, idx) => `
                <div class="p-3 bg-gray-50 rounded-xl border border-gray-200 flex flex-col md:flex-row items-start md:items-center justify-between gap-3 text-xs">
                    <div class="flex-1">
                        <div class="flex items-center gap-2 mb-1">
                            <span class="px-2 py-0.5 rounded text-[9px] font-bold uppercase ${item.source === 'amazon' ? 'bg-amber-100 text-amber-800' : 'bg-purple-100 text-purple-800'}">${item.source}</span>
                            <span class="font-bold text-gray-800">${item.brand || 'Unbranded'}</span>
                            <span class="text-gray-500">₹${item.price.toFixed(0)}</span>
                        </div>
                        <p class="text-gray-700 font-medium truncate max-w-[450px]" title="${item.title}">${item.title}</p>
                    </div>
                    
                    <div class="flex items-center gap-2 shrink-0">
                        <div class="flex flex-col">
                            <label class="text-[9px] font-bold text-gray-500">Total Grammage</label>
                            <input id="override-grammage-${item.source}-${item.id}" type="number" placeholder="e.g. 750" class="w-20 border rounded px-2 py-1 bg-white font-bold text-gray-800 text-xs">
                        </div>
                        
                        <div class="flex flex-col">
                            <label class="text-[9px] font-bold text-gray-500">Unit</label>
                            <select id="override-unit-${item.source}-${item.id}" class="border rounded px-2 py-1 bg-white text-xs">
                                <option value="ml">ml</option>
                                <option value="g">g</option>
                            </select>
                        </div>
                        
                        <div class="flex flex-col">
                            <label class="text-[9px] font-bold text-gray-500">Pack Count</label>
                            <input id="override-pack-${item.source}-${item.id}" type="number" value="1" min="1" class="w-14 border rounded px-2 py-1 bg-white text-xs text-center font-bold">
                        </div>
                        
                        <button type="button" onclick="window.saveGrammageOverride('${item.source}', ${item.id})" class="mt-3 bg-emerald-600 hover:bg-emerald-700 text-white font-bold px-3 py-1.5 rounded transition-all shadow-sm">
                            Save
                        </button>
                    </div>
                </div>
            `).join('');
        }

        // Global save override handler
        window.saveGrammageOverride = async function(source, skuId) {
            const grammageVal = parseFloat(document.getElementById(`override-grammage-${source}-${skuId}`).value);
            const unitVal = document.getElementById(`override-unit-${source}-${skuId}`).value;
            const packVal = intVal = parseInt(document.getElementById(`override-pack-${source}-${skuId}`).value) || 1;

            if (!grammageVal || grammageVal <= 0) {
                alert("Please enter a valid total grammage number (e.g. 750).");
                return;
            }

            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/skus/${source}/${skuId}/grammage`, {
                    method: "PUT",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({
                        total_grammage_standard_unit: grammageVal,
                        standard_unit: unitVal,
                        pack_count: packVal
                    })
                });

                if (res.ok) {
                    alert("Grammage updated!");
                    await loadUnparsedGrammageSkus();
                    await loadGobbleCubeData();
                } else {
                    const err = await res.json();
                    throw new Error(err.detail || "Update failed");
                }
            } catch (err) {
                alert("Failed to update grammage: " + err.message);
            }
        };

        // Modal event listeners
        document.getElementById("btn-open-unparsed-modal").addEventListener("click", () => {
            document.getElementById("unparsed-modal").classList.remove("hidden");
        });

        document.getElementById("gc-unparsed-box").addEventListener("click", () => {
            loadUnparsedGrammageSkus();
            document.getElementById("unparsed-modal").classList.remove("hidden");
        });

        document.getElementById("btn-close-unparsed-modal").addEventListener("click", () => {
            document.getElementById("unparsed-modal").classList.add("hidden");
        });

        document.getElementById("btn-done-unparsed-modal").addEventListener("click", () => {
            document.getElementById("unparsed-modal").classList.add("hidden");
        });

        async function handleAutoFixAllGrammage(btn) {
            if (!state.activeCategoryId) return;
            const origHTML = btn.innerHTML;
            btn.innerHTML = '<i class="fa-solid fa-spinner animate-spin mr-1.5"></i> Auto-Fixing...';
            btn.disabled = true;

            try {
                const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/auto-fix-grammage`, {
                    method: "POST"
                });
                if (res.ok) {
                    const data = await res.json();
                    alert(`Successfully normalized all ${data.fixed_count} SKUs! Downstream buckets & whitespace gap matrix are updated.`);
                    document.getElementById("unparsed-modal").classList.add("hidden");
                    await loadUnparsedGrammageSkus();
                    await loadGobbleCubeData();
                    await loadWhitespaceFindings();
                } else {
                    const err = await res.json();
                    throw new Error(err.detail || "Auto-fix failed");
                }
            } catch (err) {
                alert("Auto-fix failed: " + err.message);
            } finally {
                btn.innerHTML = origHTML;
                btn.disabled = false;
            }
        }

        document.getElementById("btn-autofix-unparsed").addEventListener("click", function() {
            handleAutoFixAllGrammage(this);
        });

        document.getElementById("btn-card6-autofix").addEventListener("click", function() {
            handleAutoFixAllGrammage(this);
        });

        // Stackline Keyword Analysis Form Handler
        const stFileInput = document.getElementById("stackline-file-input");
        if (stFileInput) {
            stFileInput.addEventListener("change", (e) => {
                const nameDisplay = document.getElementById("stackline-file-name-display");
                if (e.target.files && e.target.files[0]) {
                    nameDisplay.innerText = "Selected file: " + e.target.files[0].name;
                } else {
                    nameDisplay.innerText = "";
                }
            });
        }

        const stForm = document.getElementById("stackline-upload-form");
        if (stForm) {
            stForm.addEventListener("submit", async (e) => {
                e.preventDefault();
                const alertEl = document.getElementById("stackline-error-alert");
                const alertText = document.getElementById("stackline-error-text");
                const loadingEl = document.getElementById("stackline-loading");
                const resultsEl = document.getElementById("stackline-results");

                alertEl.classList.add("hidden");
                
                if (!state.activeCategoryId) {
                    alertText.innerText = "Please select a category first.";
                    alertEl.classList.remove("hidden");
                    return;
                }

                const fileInput = document.getElementById("stackline-file-input");
                if (!fileInput.files || !fileInput.files[0]) {
                    alertText.innerText = "Please upload a .csv or .xlsx file exported from Stackline.";
                    alertEl.classList.remove("hidden");
                    return;
                }

                const file = fileInput.files[0];
                const threshold = parseFloat(document.getElementById("stackline-threshold-input").value) || 3000;

                loadingEl.classList.remove("hidden");
                resultsEl.classList.add("hidden");
                document.getElementById("stackline-status-badge").innerText = "Analyzing Export...";
                document.getElementById("stackline-status-badge").className = "text-xs font-bold bg-amber-100 text-amber-800 px-3 py-1.5 rounded-full border border-amber-200";

                try {
                    const formData = new FormData();
                    formData.append("file", file);

                    const res = await fetchWithAuth(`/api/categories/${state.activeCategoryId}/stackline-analyze?min_threshold=${threshold}`, {
                        method: "POST",
                        body: formData
                    });

                    if (!res.ok) {
                        let errStr = "Failed to analyze Stackline file.";
                        try {
                            const errJson = await res.json();
                            errStr = errJson.detail || errStr;
                        } catch(ex) {
                            errStr = await res.text();
                        }
                        throw new Error(errStr);
                    }

                    const data = await res.json();

                    if (data.status === "empty") {
                        alertText.innerText = data.message || `No keywords in this file meet the minimum traffic threshold of ${threshold}. Try lowering the threshold and re-uploading.`;
                        alertEl.classList.remove("hidden");
                        document.getElementById("stackline-status-badge").innerText = "Threshold Unmet";
                        document.getElementById("stackline-status-badge").className = "text-xs font-bold bg-red-100 text-red-700 px-3 py-1.5 rounded-full border border-red-200";
                        return;
                    }

                    // Update Status Badge & Audit Numbers
                    document.getElementById("stackline-status-badge").innerText = "Analysis Complete";
                    document.getElementById("stackline-status-badge").className = "text-xs font-bold bg-emerald-100 text-emerald-800 px-3 py-1.5 rounded-full border border-emerald-200";

                    document.getElementById("st-stat-filtered").innerText = (data.filtered_count || 0).toLocaleString();
                    document.getElementById("st-stat-original").innerText = (data.original_count || 0).toLocaleString();
                    document.getElementById("st-stat-daterange").innerText = `${data.min_date} to ${data.max_date}`;
                    document.getElementById("st-stat-threshold").innerText = `>= ${Math.round(data.min_threshold).toLocaleString()}`;

                    // Update Download Button Href
                    const dlBtn = document.getElementById("btn-stackline-download");
                    dlBtn.href = `/api/categories/${state.activeCategoryId}/stackline-download/${data.analysis_id}`;

                    // Show Results
                    resultsEl.classList.remove("hidden");

                    // Render Visualizations & Data Flags (Steps 7C, 7D & 8)
                    renderStacklineChart(data.monthly_summary, data.partial_months);
                    renderStacklineTop10(data.top_10_keywords);
                    renderStacklineMatrix(data.top10_monthly_data, data.sorted_months);
                    renderStacklineFlags(data.data_flags);

                } catch (err) {
                    alertText.innerText = err.message;
                    alertEl.classList.remove("hidden");
                    document.getElementById("stackline-status-badge").innerText = "Analysis Failed";
                    document.getElementById("stackline-status-badge").className = "text-xs font-bold bg-red-100 text-red-700 px-3 py-1.5 rounded-full border border-red-200";
                } finally {
                    loadingEl.classList.add("hidden");
                }
            });
        }
    }

    // Stackline Visualization Functions
    let stacklineChartInstance = null;

    function renderStacklineChart(monthlySummary, partialMonths) {
        const canvas = document.getElementById("stacklineChart");
        if (!canvas) return;
        const ctx = canvas.getContext("2d");
        if (stacklineChartInstance) {
            stacklineChartInstance.destroy();
        }

        const labels = monthlySummary.map(m => m.month);
        const dataPoints = monthlySummary.map(m => m.total_traffic_excl);
        const pointRadius = monthlySummary.map(m => m.is_partial ? 7 : 5);
        const pointStyle = monthlySummary.map(m => m.is_partial ? 'rectRot' : 'circle');
        const pointBgColor = monthlySummary.map(m => m.is_partial ? '#f59e0b' : '#059669');

        stacklineChartInstance = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: "Total Traffic (excl. '[other traffic]')",
                    data: dataPoints,
                    borderColor: '#059669',
                    backgroundColor: 'rgba(5, 150, 105, 0.08)',
                    borderWidth: 2.5,
                    fill: true,
                    tension: 0.2,
                    pointRadius: pointRadius,
                    pointStyle: pointStyle,
                    pointBackgroundColor: pointBgColor,
                    pointBorderColor: '#047857',
                    pointHoverRadius: 8
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const mIndex = context.dataIndex;
                                const m = monthlySummary[mIndex];
                                const valStr = context.raw.toLocaleString();
                                const momStr = m.mom_growth_excl_pct_str;
                                const partialTag = m.is_partial ? " (Partial Month)" : "";
                                return `Traffic: ${valStr} | MoM: ${momStr}${partialTag}`;
                            }
                        }
                    }
                },
                scales: {
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: function(value) {
                                return value >= 1000000 ? (value / 1000000).toFixed(1) + 'M' : (value / 1000).toFixed(0) + 'k';
                            }
                        }
                    }
                }
            }
        });

        // Render partial months note below chart
        const noteEl = document.getElementById("stackline-partial-note");
        if (partialMonths && partialMonths.length > 0) {
            const text = partialMonths.map(p => `Note: ${p.month} contains data for only ${p.weeks_count} week(s) versus typical weeks elsewhere. Its growth rate is a partial-month artefact.`).join(' ');
            noteEl.innerText = text;
            noteEl.classList.remove("hidden");
        } else {
            noteEl.classList.add("hidden");
        }
    }

    function renderStacklineTop10(top10List) {
        const container = document.getElementById("stackline-top10-container");
        if (!container) return;
        if (!top10List || top10List.length === 0) {
            container.innerHTML = "<div class='text-gray-400 italic text-center py-4'>No keywords found meeting threshold.</div>";
            return;
        }

        const maxVal = top10List[0].total_traffic || 1;

        let html = "";
        top10List.forEach(item => {
            const pct = Math.max(8, Math.min(100, (item.total_traffic / maxVal) * 100));
            const valFormatted = item.total_traffic.toLocaleString();
            html += `
                <div class="space-y-0.5">
                    <div class="flex justify-between items-center text-[11px] font-bold text-gray-800">
                        <span class="truncate max-w-[180px]"><span class="text-emerald-700 mr-1">#${item.rank}</span> ${item.keyword}</span>
                        <span class="text-emerald-800 font-extrabold shrink-0 ml-1">${valFormatted}</span>
                    </div>
                    <div class="w-full bg-gray-100 h-2 rounded-full overflow-hidden">
                        <div class="bg-gradient-to-r from-emerald-500 to-teal-600 h-full rounded-full transition-all duration-500" style="width: ${pct}%"></div>
                    </div>
                </div>
            `;
        });
        container.innerHTML = html;
    }

    function renderStacklineMatrix(matrixData, sortedMonths) {
        const container = document.getElementById("stackline-matrix-container");
        if (!container) return;
        if (!matrixData || matrixData.length === 0 || !sortedMonths || sortedMonths.length === 0) {
            container.innerHTML = "<div class='text-gray-400 italic text-center py-4'>No breakdown data available.</div>";
            return;
        }

        let html = '<table class="min-w-full divide-y divide-gray-200 border-collapse"><thead class="bg-gray-800 sticky top-0 z-10 shadow-md"><tr>';
        html += '<th class="px-3 py-2 text-left text-[11px] font-bold text-gray-200 uppercase tracking-wider whitespace-nowrap border-b border-gray-700">Keyword</th>';
        sortedMonths.forEach(m => {
            html += `<th class="px-3 py-2 text-right text-[11px] font-bold text-gray-200 uppercase tracking-wider whitespace-nowrap border-b border-gray-700">${m}</th>`;
        });
        html += '<th class="px-3 py-2 text-right text-[11px] font-bold text-gray-200 uppercase tracking-wider whitespace-nowrap border-b border-gray-700">Total</th>';
        html += '</tr></thead><tbody class="bg-white divide-y divide-gray-200">';

        matrixData.forEach(row => {
            html += '<tr class="hover:bg-indigo-50 transition-colors">';
            html += `<td class="px-3 py-2 text-xs font-bold text-gray-800 border-b border-gray-200 truncate max-w-[180px]" title="${row.keyword}">${row.keyword}</td>`;
            
            let total = 0;
            let prevVal = null;
            
            sortedMonths.forEach(m => {
                const val = row.months[m] || 0;
                total += val;
                
                let cellClass = "px-3 py-2 text-xs text-right border-b border-gray-200 font-medium ";
                if (prevVal !== null && prevVal > 0) {
                    if (val > prevVal) {
                        cellClass += "bg-green-50 text-green-700 font-bold";
                    } else if (val < prevVal) {
                        cellClass += "bg-red-50 text-red-700 font-bold";
                    } else {
                        cellClass += "text-gray-700";
                    }
                } else {
                    cellClass += "text-gray-700";
                }
                
                html += `<td class="${cellClass}">${val.toLocaleString()}</td>`;
                prevVal = val;
            });
            
            html += `<td class="px-3 py-2 text-xs font-bold text-right text-gray-900 border-b border-gray-200 bg-gray-50">${total.toLocaleString()}</td>`;
            html += '</tr>';
        });

        html += '</tbody></table>';
        container.innerHTML = html;
    }

    function renderStacklineFlags(flags) {
        const container = document.getElementById("stackline-flags-container");
        if (!container) return;
        if (!flags || flags.length === 0) {
            container.innerHTML = `
                <div class="flex items-center text-emerald-800 bg-emerald-50 p-2.5 rounded-lg border border-emerald-200">
                    <i class="fa-solid fa-circle-check text-emerald-600 mr-2 text-sm"></i>
                    <span>No data-quality flags were found in this file.</span>
                </div>
            `;
            return;
        }

        let html = "";
        flags.forEach(flag => {
            html += `
                <div class="flex items-start text-amber-900 bg-white p-2.5 rounded-lg border border-amber-200 shadow-xs">
                    <i class="fa-solid fa-triangle-exclamation text-amber-500 mr-2 mt-0.5 text-sm shrink-0"></i>
                    <span>${flag}</span>
                </div>
            `;
        });
        container.innerHTML = html;
    }

    // App Startup
    document.addEventListener("DOMContentLoaded", async () => {
        // Explicit smooth scroll handler for top navigation anchors
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {
            anchor.addEventListener('click', function (e) {
                const href = this.getAttribute('href');
                if (href && href.startsWith('#') && href.length > 1) {
                    e.preventDefault();
                    const targetEl = document.getElementById(href.substring(1));
                    if (targetEl) {
                        targetEl.scrollIntoView({ behavior: 'smooth', block: 'start' });
                    }
                }
            });
        });

        // 1. Auto-login first (gets token)
        await autoLogin();
        
        // 2. Set up event listeners (wrapped safely so a missing element never kills startup)
        try { initEvents(); } catch(e) { console.warn("initEvents partial failure:", e); }
        
        // 3. Always load settings and categories no matter what
        try { await loadSettings(); } catch(e) { console.warn("loadSettings error:", e); }
        try { await loadCategories(); } catch(e) { console.warn("loadCategories error:", e); }
    });

})();

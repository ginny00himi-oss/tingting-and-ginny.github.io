const API = '/api/v1';

function getLang() { return localStorage.getItem('fs-lang') || 'en'; }

function cleanFontName(name) {
    return (name || '').replace(/\s*\([^)]*\)/g, '').replace(/\s*\[[^\]]*\]/g, '').trim();
}

const GOOGLE_FONTS_MAP = {
    'roboto': 'Roboto', 'open-sans': 'Open+Sans', 'lato': 'Lato',
    'montserrat': 'Montserrat', 'inter': 'Inter', 'poppins': 'Poppins',
    'nunito': 'Nunito', 'oswald': 'Oswald', 'raleway': 'Raleway',
    'merriweather': 'Merriweather', 'playfair-display': 'Playfair+Display',
    'lora': 'Lora', 'bebas-neue': 'Bebas+Neue', 'dancing-script': 'Dancing+Script',
    'source-code-pro': 'Source+Code+Pro', 'pt-sans': 'PT+Sans',
    'domine': 'Domine', 'source-sans-3': 'Source+Sans+3',
    'noto-sans-sc': 'Noto+Sans+SC', 'noto-serif-sc': 'Noto+Serif+SC',
};

const SYSTEM_FONT_STACKS = {
    'arial': '"Arial", sans-serif',
    'helvetica': '"Helvetica Neue", "Helvetica", "Arial", sans-serif',
    'times-new-roman': '"Times New Roman", "Times", serif',
    'georgia': '"Georgia", serif',
    'verdana': '"Verdana", sans-serif',
    'courier-new': '"Courier New", "Courier", monospace',
    'comic-sans-ms': '"Comic Sans MS", cursive',
    'impact': '"Impact", sans-serif',
    'palatino': '"Palatino Linotype", "Palatino", serif',
    'futura': '"Futura", "Century Gothic", sans-serif',
    'garamond': '"Garamond", "EB Garamond", serif',
    'bodoni': '"Bodoni MT", "Didot", serif',
    'baskerville': '"Baskerville", serif',
    'gill-sans': '"Gill Sans", "Gill Sans MT", sans-serif',
    'century': '"Century Schoolbook", serif',
    'caslon': '"Big Caslon", "Caslon", serif',
    'avenir': '"Avenir", "Avenir Next", sans-serif',
    'din': '"DIN Alternate", "DIN", "Roboto Condensed", sans-serif',
    'gotham': '"Gotham", "Montserrat", sans-serif',
    'frutiger': '"Frutiger", "Segoe UI", sans-serif',
};

const _loadedFonts = new Set();

function loadGoogleFont(fontId) {
    const gfName = GOOGLE_FONTS_MAP[fontId];
    if (!gfName || _loadedFonts.has(fontId)) return;
    _loadedFonts.add(fontId);
    const link = document.createElement('link');
    link.rel = 'stylesheet';
    link.href = `https://fonts.googleapis.com/css2?family=${gfName}:wght@400;700&display=swap`;
    document.head.appendChild(link);
}

function getFontFamily(fontId, fontName) {
    if (GOOGLE_FONTS_MAP[fontId]) {
        loadGoogleFont(fontId);
        return `"${GOOGLE_FONTS_MAP[fontId].replace(/\+/g, ' ')}", sans-serif`;
    }
    if (SYSTEM_FONT_STACKS[fontId]) return SYSTEM_FONT_STACKS[fontId];
    return `"${fontName}", sans-serif`;
}

function buildFontPreviewHTML(fontId, fontName, classification) {
    const ff = getFontFamily(fontId, fontName);
    const isChinese = /[\u4e00-\u9fff]/.test(fontName);
    const sampleLarge = isChinese ? '永远热爱生活' : 'The Quick Brown Fox';
    const sampleSmall = isChinese
        ? '字体是设计的声音，无声胜有声。 0123456789'
        : 'Jumps over the lazy dog. 0123456789 !@#';
    const sampleAlpha = isChinese
        ? '天地玄黄 宇宙洪荒 ABCDEFG abcdefg'
        : 'ABCDEFGHIJKLM abcdefghijklm';

    return `
        <div class="font-preview-box">
            <div class="fp-label">SPECIMEN</div>
            <div class="fp-samples" style="font-family: ${ff}">
                <div class="fp-large">${sampleLarge}</div>
                <div class="fp-medium">${sampleSmall}</div>
                <div class="fp-alpha">${sampleAlpha}</div>
                <div class="fp-bold" style="font-weight:700">${isChinese ? '粗体：设计源于生活' : 'Bold: Design is thinking made visual.'}</div>
            </div>
            <div class="fp-meta">${fontName} · ${classification || ''}</div>
        </div>`;
}

// ── Tab switching ──

document.querySelectorAll('.tab').forEach(tab => {
    tab.addEventListener('click', () => {
        document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
        document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
        tab.classList.add('active');
        const panel = document.getElementById(`panel-${tab.dataset.tab}`);
        panel.classList.add('active');
        if (tab.dataset.tab === 'explore') animateLibraryCards();
    });
});

document.getElementById('go-home').addEventListener('click', () => {
    document.querySelector('[data-tab="recognize"]').click();
});

// ── System status ──

let _currentEngine = '';
async function checkStatus() {
    const dot = document.getElementById('system-status');
    try {
        const [recog, llm] = await Promise.all([
            fetch(`${API}/recognize/status`).then(r => r.json()).catch(() => ({ available: false })),
            fetch(`${API}/llm/status`).then(r => r.json()).catch(() => ({ available: false })),
        ]);
        dot.classList.toggle('ok', recog.available || llm.available);
        _currentEngine = recog.engine === 'cloud' ? `☁️ ${recog.model}` : recog.available ? `💻 ${recog.model}` : '⚠️';
        dot.title = `Engine: ${_currentEngine} | LLM: ${llm.available ? 'OK' : 'N/A'}`;
    } catch { dot.title = 'Backend unreachable'; }
}
checkStatus();

// ══════════════════════════════════════════
//  Tab 1: Identify
// ══════════════════════════════════════════

const fileInput = document.getElementById('file-input');
const dropZone = document.getElementById('drop-zone');
const uploadArea = document.getElementById('upload-area');
const recognizing = document.getElementById('recognizing');
const resultArea = document.getElementById('result-area');
const previewImg = document.getElementById('preview-img');
const resultImg = document.getElementById('result-img');

const cameraModal = document.getElementById('camera-modal');
const cameraVideo = document.getElementById('camera-video');
const cameraCanvas = document.getElementById('camera-canvas');
let _cameraStream = null;

async function openCamera() {
    cameraModal.classList.remove('hidden');
    try {
        _cameraStream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: 'environment', width: { ideal: 1280 }, height: { ideal: 960 } }
        });
        cameraVideo.srcObject = _cameraStream;
    } catch (err) {
        closeCamera();
        alert('Cannot access camera: ' + err.message);
    }
}

function closeCamera() {
    if (_cameraStream) {
        _cameraStream.getTracks().forEach(t => t.stop());
        _cameraStream = null;
    }
    cameraVideo.srcObject = null;
    cameraModal.classList.add('hidden');
}

document.getElementById('btn-shutter').addEventListener('click', () => {
    if (!cameraVideo.srcObject) return;
    cameraCanvas.width = cameraVideo.videoWidth;
    cameraCanvas.height = cameraVideo.videoHeight;
    cameraCanvas.getContext('2d').drawImage(cameraVideo, 0, 0);
    cameraCanvas.toBlob(blob => {
        closeCamera();
        handleFile(new File([blob], 'camera-shot.png', { type: 'image/png' }));
    }, 'image/png');
});

document.getElementById('btn-camera-close').addEventListener('click', closeCamera);
cameraModal.addEventListener('click', e => { if (e.target === cameraModal) closeCamera(); });

document.getElementById('btn-camera').addEventListener('click', e => {
    e.preventDefault();
    e.stopPropagation();
    openCamera();
});

document.getElementById('btn-upload').addEventListener('click', e => {
    e.stopPropagation();
    fileInput.value = '';
});

document.getElementById('btn-retry').addEventListener('click', resetRecognition);

fileInput.addEventListener('change', e => {
    if (e.target.files[0]) handleFile(e.target.files[0]);
});

dropZone.addEventListener('click', e => {
    if (e.target.closest('.uz-btns') || e.target.closest('.manual-row')) return;
    fileInput.value = '';
    fileInput.click();
});
dropZone.addEventListener('dragover', e => { e.preventDefault(); dropZone.classList.add('dragover'); });
dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
dropZone.addEventListener('drop', e => {
    e.preventDefault();
    dropZone.classList.remove('dragover');
    if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
});

document.getElementById('btn-manual-search').addEventListener('click', e => {
    e.preventDefault();
    e.stopPropagation();
    doManualSearch();
});
document.getElementById('manual-font-input').addEventListener('keydown', e => {
    if (e.key === 'Enter') { e.preventDefault(); doManualSearch(); }
});

function doManualSearch() {
    const input = document.getElementById('manual-font-input');
    const name = input.value.trim();
    if (!name) { input.focus(); return; }

    uploadArea.classList.add('hidden');
    resultArea.classList.remove('hidden');
    document.getElementById('font-results').innerHTML = '';
    document.getElementById('result-time').textContent = '';
    document.getElementById('result-text-detected').textContent = `Manual: ${name}`;

    document.getElementById('font-results').innerHTML = `
        <div class="font-result-list">
            <div class="font-result-item selected">
                <div class="fri-rank">01</div>
                <div class="fri-info">
                    <div class="fri-name">${name}</div>
                    <div class="fri-detail">MANUAL QUERY</div>
                </div>
                <span class="fri-confidence conf-high">MANUAL</span>
            </div>
        </div>`;
    loadKnowledgeForFont(name, name.toLowerCase().replace(/ /g, '-'), '');
}

function resetRecognition() {
    uploadArea.classList.remove('hidden');
    recognizing.classList.add('hidden');
    resultArea.classList.add('hidden');
    document.getElementById('knowledge-generated').classList.add('hidden');
    fileInput.value = '';
}

async function handleFile(file) {
    if (!file.type.startsWith('image/')) { alert('Please select an image file'); return; }

    const url = URL.createObjectURL(file);
    previewImg.src = url;
    resultImg.src = url;

    uploadArea.classList.add('hidden');
    resultArea.classList.add('hidden');
    recognizing.classList.remove('hidden');

    try {
        const formData = new FormData();
        formData.append('image', file);

        const res = await fetch(`${API}/recognize`, { method: 'POST', body: formData });

        if (res.status === 503) {
            recognizing.classList.add('hidden');
            uploadArea.classList.remove('hidden');
            alert('Vision model unavailable. Please try manual search or wait for the model to download.');
            return;
        }

        if (!res.ok) throw new Error('Recognition failed');

        const data = await res.json();

        recognizing.classList.add('hidden');
        resultArea.classList.remove('hidden');

        const engineTag = data.engine ? ` · ${data.engine}` : '';
        document.getElementById('result-time').textContent = `${(data.processing_time_ms / 1000).toFixed(1)}s${engineTag}`;
        document.getElementById('result-text-detected').textContent = data.text_detected ? `"${data.text_detected}"` : '';

        renderFontResults(data.candidates, data.overall_style);
    } catch (e) {
        recognizing.classList.add('hidden');
        uploadArea.classList.remove('hidden');
        alert('Error: ' + e.message);
    }
}

function renderFontResults(candidates, overallStyle) {
    const container = document.getElementById('font-results');

    if (!candidates || candidates.length === 0) {
        container.innerHTML = `
            <div class="kg-card">
                <p>No font identified. Try a clearer or larger image.</p>
                ${overallStyle ? `<p style="margin-top:8px;color:var(--gray);font-size:.8rem">${overallStyle}</p>` : ''}
            </div>`;
        return;
    }

    container.innerHTML = `
        <div class="font-result-list">
            ${candidates.map((c, i) => {
                const confClass = c.confidence >= 0.8 ? 'high' : c.confidence >= 0.6 ? 'medium' : 'low';
                const confLabel = c.confidence >= 0.8 ? 'HIGH' : c.confidence >= 0.6 ? 'MED' : 'LOW';
                const displayName = cleanFontName(c.font_name);
                return `
                <div class="font-result-item" data-font-name="${displayName}" data-font-id="${c.font_id}" data-classification="${c.classification}">
                    <div class="fri-rank">${String(i + 1).padStart(2, '0')}</div>
                    <div class="fri-info">
                        <div class="fri-name">${displayName}</div>
                        <div class="fri-detail">${c.classification}</div>
                    </div>
                    <span class="fri-confidence conf-${confClass}">${confLabel} ${Math.round(c.confidence * 100)}%</span>
                </div>`;
            }).join('')}
        </div>
        ${overallStyle ? `<p style="color:var(--gray);font-size:.8rem;margin-bottom:16px">${overallStyle}</p>` : ''}
    `;

    container.querySelectorAll('.font-result-item').forEach(item => {
        item.addEventListener('click', () => {
            container.querySelectorAll('.font-result-item').forEach(i => i.classList.remove('selected'));
            item.classList.add('selected');
            loadKnowledgeForFont(item.dataset.fontName, item.dataset.fontId, item.dataset.classification);
        });
    });

    const first = container.querySelector('.font-result-item');
    if (first) {
        first.classList.add('selected');
        loadKnowledgeForFont(first.dataset.fontName, first.dataset.fontId, first.dataset.classification);
    }
}

async function loadKnowledgeForFont(fontName, fontId, classification) {
    const el = document.getElementById('knowledge-generated');
    el.classList.remove('hidden');
    el.innerHTML = `<div class="kg-loading"><div class="spinner"></div>Generating knowledge for "${fontName}"...</div>`;

    try {
        const res = await fetch(`${API}/fonts/generate-knowledge`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ font_name: fontName, classification, context: '', language: getLang() }),
        });
        const k = await res.json();

        const sourceLabel = k.from_database ? 'DATABASE' : k.from_llm ? 'AI GENERATED' : 'BASIC';
        const kDisplayName = cleanFontName(k.font_name);
        const previewHTML = buildFontPreviewHTML(fontId, kDisplayName, classification);

        el.innerHTML = `
            <div class="kg-card">
                <div class="kg-header">
                    <div>
                        <div class="kg-title">${kDisplayName}</div>
                        <div class="kg-subtitle">${classification || ''}</div>
                    </div>
                    <span class="kg-badge">${sourceLabel}</span>
                </div>

                ${previewHTML}

                ${k.description ? `
                <div class="kg-section">
                    <div class="kg-label">OVERVIEW</div>
                    <p>${k.description}</p>
                </div>` : ''}

                ${k.spirit ? `
                <div class="kg-section">
                    <div class="kg-label">SPIRIT</div>
                    <p>${k.spirit}</p>
                </div>` : ''}

                ${k.mood_tags && k.mood_tags.length ? `
                <div class="kg-section">
                    <div class="kg-label">MOOD</div>
                    <div class="kg-tags">${k.mood_tags.map(t => `<span class="kg-tag mood">${t}</span>`).join('')}</div>
                </div>` : ''}

                ${k.suitable_for && k.suitable_for.length ? `
                <div class="kg-section">
                    <div class="kg-label">BEST FOR</div>
                    <div class="kg-tags">${k.suitable_for.map(t => `<span class="kg-tag good">${t}</span>`).join('')}</div>
                </div>` : ''}

                ${k.not_suitable_for && k.not_suitable_for.length ? `
                <div class="kg-section">
                    <div class="kg-label">AVOID</div>
                    <div class="kg-tags">${k.not_suitable_for.map(t => `<span class="kg-tag bad">${t}</span>`).join('')}</div>
                </div>` : ''}

                ${k.usage_advice ? `
                <div class="kg-section">
                    <div class="kg-label">USAGE ADVICE</div>
                    <p>${k.usage_advice}</p>
                </div>` : ''}
            </div>
        `;
    } catch (e) {
        el.innerHTML = `<div class="kg-card"><p style="color:var(--accent)">Load failed: ${e.message}</p></div>`;
    }
}

// ══════════════════════════════════════════
//  Tab 2: Library — GSAP card movement
// ══════════════════════════════════════════

let _libraryAnimated = false;
let _fontsLoaded = false;

function animateLibraryCards() {
    if (_libraryAnimated || !_fontsLoaded) return;
    if (typeof gsap === 'undefined') return;
    _libraryAnimated = true;

    const cards = document.querySelectorAll('.font-card');
    if (!cards.length) return;

    gsap.from(cards, {
        y: 80,
        opacity: 0,
        duration: 0.7,
        stagger: {
            each: 0.06,
            from: 'start',
        },
        ease: 'power3.out',
    });
}

async function loadFontList() {
    const container = document.getElementById('font-list');
    try {
        const res = await fetch(`${API}/fonts`);
        const fonts = await res.json();
        container.innerHTML = fonts.map((f, i) => {
            const ff = getFontFamily(f.font_id, f.font_name);
            const isChinese = /[\u4e00-\u9fff]/.test(f.font_name);
            const specimen = isChinese ? '永远热爱生活 零壹贰叁' : 'Aa Bb Cc Dd Ee Ff Gg';
            return `
            <div class="font-card" data-id="${f.font_id}">
                <div class="fc-row">
                    <span class="fc-num">${String(i + 1).padStart(2, '0')}</span>
                    <span class="fc-name">${f.font_name}</span>
                    <span class="fc-class">${f.classification || ''}</span>
                    <span class="fc-year">${f.year || ''}</span>
                </div>
                <div class="fc-specimen" style="font-family: ${ff}">${specimen}</div>
            </div>`;
        }).join('');

        container.querySelectorAll('.font-card').forEach(card => {
            card.addEventListener('click', () => showKnowledgeCard(card.dataset.id));
        });

        _fontsLoaded = true;

        if (document.getElementById('panel-explore').classList.contains('active')) {
            animateLibraryCards();
        }
    } catch {
        container.innerHTML = '<p style="color:var(--gray);padding:20px">Unable to load font list</p>';
    }
}

const searchInput = document.getElementById('font-search');
const suggestionsEl = document.getElementById('search-suggestions');
let searchTimer;

searchInput.addEventListener('input', () => {
    clearTimeout(searchTimer);
    const q = searchInput.value.trim();
    if (q.length < 1) { suggestionsEl.classList.add('hidden'); return; }
    searchTimer = setTimeout(() => searchFonts(q), 200);
});
searchInput.addEventListener('blur', () => setTimeout(() => suggestionsEl.classList.add('hidden'), 200));

async function searchFonts(q) {
    try {
        const res = await fetch(`${API}/fonts/search?q=${encodeURIComponent(q)}`);
        const results = await res.json();
        if (!results.length) {
            suggestionsEl.innerHTML = '<div class="suggestion-item" style="color:var(--gray)">No results</div>';
        } else {
            suggestionsEl.innerHTML = results.map(f => `
                <div class="suggestion-item" data-id="${f.font_id}">
                    <span class="font-name">${f.font_name}</span>
                    <span class="font-class">${f.classification}</span>
                </div>`).join('');
            suggestionsEl.querySelectorAll('.suggestion-item[data-id]').forEach(item => {
                item.addEventListener('mousedown', e => {
                    e.preventDefault();
                    showKnowledgeCard(item.dataset.id);
                    suggestionsEl.classList.add('hidden');
                    searchInput.value = '';
                });
            });
        }
        suggestionsEl.classList.remove('hidden');
    } catch { suggestionsEl.classList.add('hidden'); }
}

async function showKnowledgeCard(fontId) {
    const card = document.getElementById('knowledge-card');
    const grid = document.getElementById('font-list');
    card.classList.remove('hidden');
    grid.style.display = 'none';
    card.innerHTML = '<div class="loading"><div class="spinner"></div>Loading...</div>';
    try {
        const res = await fetch(`${API}/fonts/${fontId}/knowledge?language=${getLang()}`);
        if (!res.ok) throw new Error();
        const k = await res.json();
        const kcPreview = buildFontPreviewHTML(fontId, k.font_name, k.classification);
        card.innerHTML = `
            <div class="kc-header">
                <div>
                    <div class="kc-title">${k.font_name}</div>
                    <div class="kc-meta">${[k.designer, k.foundry, k.year, k.license].filter(Boolean).join(' · ')}</div>
                </div>
                <button class="kc-close" id="kc-close">&times;</button>
            </div>
            ${kcPreview}
            <div class="kc-section"><div class="kc-section-title">OVERVIEW</div><p>${k.description}</p></div>
            <div class="kc-section"><div class="kc-section-title">SPIRIT</div><p>${k.spirit}</p></div>
            <div class="kc-section"><div class="kc-section-title">MOOD</div><div class="kc-tags">${k.mood_tags.map(t=>`<span class="kc-tag">${t}</span>`).join('')}</div></div>
            <div class="kc-section"><div class="kc-section-title">BEST FOR</div><div class="kc-tags">${k.suitable_for.map(t=>`<span class="kc-tag good">${t}</span>`).join('')}</div></div>
            <div class="kc-section"><div class="kc-section-title">AVOID</div><div class="kc-tags">${k.not_suitable_for.map(t=>`<span class="kc-tag bad">${t}</span>`).join('')}</div></div>
            <div class="kc-section"><div class="kc-section-title">USAGE ADVICE</div><p>${k.usage_advice}</p></div>
            ${k.pairing_suggestions.length ? `<div class="kc-section"><div class="kc-section-title">PAIRING</div><div class="kc-pairs">${k.pairing_suggestions.map(p=>`<div class="kc-pair">${p}</div>`).join('')}</div></div>` : ''}
            ${k.similar_fonts.length ? `<div class="kc-section"><div class="kc-section-title">SIMILAR</div><div class="kc-tags">${k.similar_fonts.map(f=>`<span class="kc-tag neutral">${f}</span>`).join('')}</div></div>` : ''}
            ${k.source_url ? `<div class="kc-section"><a href="${k.source_url}" target="_blank" style="color:var(--accent);font-size:.8rem;letter-spacing:.08em;text-transform:uppercase">View on Google Fonts →</a></div>` : ''}
        `;
        document.getElementById('kc-close').addEventListener('click', () => {
            card.classList.add('hidden');
            grid.style.display = '';
        });
    } catch { card.innerHTML = '<p style="color:var(--accent);padding:20px">Load failed</p>'; }
}

// ══════════════════════════════════════════
//  Tab 3: Recommend
// ══════════════════════════════════════════

document.getElementById('btn-recommend').addEventListener('click', getRecommendation);

async function getRecommendation() {
    const btn = document.getElementById('btn-recommend');
    const resultEl = document.getElementById('recommend-result');
    const desc = document.getElementById('brief-input').value.trim();
    if (!desc) { alert('Please describe your design project'); return; }

    btn.disabled = true;
    btn.textContent = 'ANALYZING...';
    resultEl.classList.remove('hidden');
    resultEl.innerHTML = '<div class="loading"><div class="spinner"></div>Matching typefaces...</div>';

    const body = { description: desc };
    const usage = document.getElementById('brief-usage').value;
    const medium = document.getElementById('brief-medium').value;
    const lang = document.getElementById('brief-lang').value;
    if (usage) body.usage = usage;
    if (medium) body.medium = medium;
    if (lang) body.language = lang;

    try {
        const res = await fetch(`${API}/recommend`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        });
        const data = await res.json();
        if (!data.recommendations.length) {
            resultEl.innerHTML = '<div class="rr-analysis">No matching fonts found. Try a different description.</div>';
        } else {
            resultEl.innerHTML = `
                <div class="rr-analysis">${data.brief_analysis}</div>
                <div class="rr-list">${data.recommendations.map((r, i) => `
                    <div class="rr-item" data-id="${r.font_id}">
                        <div class="rr-item-header">
                            <span class="rr-item-name">${String(i + 1).padStart(2, '0')}  ${r.font_name}</span>
                            <span class="rr-item-score">MATCH ${Math.round(r.match_score * 100)}%</span>
                        </div>
                        <div class="rr-item-reason">${r.reason}</div>
                        <div class="rr-item-tags">${r.tags_matched.map(t => `<span class="rr-item-tag">${t}</span>`).join('')}</div>
                    </div>`).join('')}
                </div>`;
            resultEl.querySelectorAll('.rr-item').forEach(item => {
                item.addEventListener('click', () => {
                    document.querySelector('[data-tab="explore"]').click();
                    showKnowledgeCard(item.dataset.id);
                });
            });
        }
    } catch {
        resultEl.innerHTML = '<div class="rr-analysis" style="color:var(--accent)">Recommendation error</div>';
    }
    btn.disabled = false;
    btn.textContent = 'GET RECOMMENDATIONS';
}

// ── Init ──
loadFontList();

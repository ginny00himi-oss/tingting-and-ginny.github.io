(() => {
    const canvas = document.getElementById('bg-canvas');
    if (!canvas) return;
    const ctx = canvas.getContext('2d');

    let W, H;
    let _fillColor = document.documentElement.getAttribute('data-theme') === 'dark' ? '#fff' : '#000';
    window._bgUpdateFill = (c) => { _fillColor = c; };

    const CHARS = 'ABCDEFGHJKLMNRSTUVWXYZ0123456789'.split('');
    const FONTS = ['Helvetica Neue', 'Helvetica', 'Arial'];
    const COUNT = 14;
    const glyphs = [];

    function resize() {
        const dpr = Math.min(window.devicePixelRatio || 1, 2);
        W = window.innerWidth;
        H = window.innerHeight;
        canvas.width = W * dpr;
        canvas.height = H * dpr;
        canvas.style.width = W + 'px';
        canvas.style.height = H + 'px';
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function createGlyph() {
        const size = 60 + Math.random() * 160;
        return {
            char: CHARS[Math.floor(Math.random() * CHARS.length)],
            font: FONTS[Math.floor(Math.random() * FONTS.length)],
            x: Math.random() * W,
            y: Math.random() * H,
            size,
            weight: Math.random() > .6 ? '900' : '100',
            opacity: 0.012 + Math.random() * 0.025,
            vx: (Math.random() - 0.5) * 0.06,
            vy: -0.03 - Math.random() * 0.08,
            rotation: 0,
            rotationSpeed: 0,
        };
    }

    function init() {
        resize();
        glyphs.length = 0;
        for (let i = 0; i < COUNT; i++) glyphs.push(createGlyph());
    }

    function draw() {
        ctx.clearRect(0, 0, W, H);

        for (const g of glyphs) {
            g.x += g.vx;
            g.y += g.vy;

            if (g.y < -g.size * 2) {
                g.y = H + g.size;
                g.x = Math.random() * W;
            }
            if (g.x < -g.size) g.x = W + g.size;
            if (g.x > W + g.size) g.x = -g.size;

            ctx.save();
            ctx.translate(g.x, g.y);
            ctx.globalAlpha = g.opacity;
            ctx.font = `${g.weight} ${g.size}px "${g.font}"`;
            ctx.fillStyle = _fillColor;
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText(g.char, 0, 0);
            ctx.restore();
        }

        requestAnimationFrame(draw);
    }

    window.addEventListener('resize', resize);
    init();
    draw();
})();

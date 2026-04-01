const I18N = {
    en: {
        tab_identify: 'IDENTIFY',
        tab_library: 'LIBRARY',
        tab_recommend: 'RECOMMEND',
        theme_toggle: 'DARK',
        hero_title: 'Upload &<br>Identify',
        hero_subtitle: 'JPG / PNG / WebP — clear text works best',
        drop_hint: 'DRAG & DROP',
        btn_capture: 'CAPTURE',
        btn_choose: 'CHOOSE FILE',
        btn_search: 'SEARCH',
        input_placeholder: 'Helvetica, 思源黑体 ...',
        camera_title: 'CAMERA',
        identifying: 'Identifying typeface...',
        identifying_hint: 'Analyzing letterforms and typographic details',
        btn_retry: 'RE-IDENTIFY',
        search_placeholder: 'Search typefaces...',
        recommend_title: 'Describe<br>Your Project',
        recommend_hint: "Tell us about your design, and we'll recommend the right typeface.",
        recommend_placeholder: 'e.g. A luxury skincare brand website, elegant, modern, premium feel...',
        label_usage: 'USAGE',
        label_medium: 'MEDIUM',
        label_language: 'LANGUAGE',
        opt_any: 'Any',
        opt_headline: 'Headline',
        opt_body: 'Body',
        opt_poster: 'Poster',
        opt_screen: 'Screen',
        opt_print: 'Print',
        opt_both: 'Both',
        opt_mixed: 'Mixed',
        btn_get_reco: 'GET RECOMMENDATIONS',
    },
    zh: {
        tab_identify: '识别',
        tab_library: '字体库',
        tab_recommend: '推荐',
        theme_toggle: '暗色',
        hero_title: '上传图片<br>识别字体',
        hero_subtitle: '支持 JPG / PNG / WebP，包含清晰文字效果最佳',
        drop_hint: '拖放图片至此',
        btn_capture: '拍照',
        btn_choose: '选择图片',
        btn_search: '查询',
        input_placeholder: 'Helvetica、思源黑体 ...',
        camera_title: '摄像头拍照',
        identifying: '正在识别字体...',
        identifying_hint: '视觉模型正在分析图片中的文字与排版',
        btn_retry: '重新识别',
        search_placeholder: '搜索字体...',
        recommend_title: '描述你的<br>设计项目',
        recommend_hint: '告诉我你在做什么设计，我会推荐合适的字体。',
        recommend_placeholder: '例如：我在做一个高端护肤品牌的官网，想要优雅、现代、有高级感的风格...',
        label_usage: '用途',
        label_medium: '媒介',
        label_language: '语言',
        opt_any: '不限',
        opt_headline: '标题',
        opt_body: '正文',
        opt_poster: '海报',
        opt_screen: '屏幕',
        opt_print: '印刷',
        opt_both: '混合',
        opt_mixed: '混排',
        btn_get_reco: '获取推荐',
    }
};

let _currentLang = localStorage.getItem('fs-lang') || 'en';
let _currentTheme = localStorage.getItem('fs-theme') || 'light';

function applyLang(lang) {
    _currentLang = lang;
    localStorage.setItem('fs-lang', lang);
    const dict = I18N[lang] || I18N.en;

    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (dict[key] !== undefined) el.innerHTML = dict[key];
    });
    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        if (dict[key] !== undefined) el.placeholder = dict[key];
    });

    document.getElementById('lang-label').textContent = lang === 'en' ? '中文' : 'EN';
    document.documentElement.lang = lang === 'zh' ? 'zh-CN' : 'en';

    const themeSpan = document.querySelector('[data-i18n="theme_toggle"]');
    if (themeSpan) {
        if (lang === 'zh') {
            themeSpan.textContent = _currentTheme === 'dark' ? '亮色' : '暗色';
        } else {
            themeSpan.textContent = _currentTheme === 'dark' ? 'LIGHT' : 'DARK';
        }
    }
}

function applyTheme(theme) {
    _currentTheme = theme;
    localStorage.setItem('fs-theme', theme);

    if (theme === 'dark') {
        document.documentElement.setAttribute('data-theme', 'dark');
    } else {
        document.documentElement.removeAttribute('data-theme');
    }

    const canvas = document.getElementById('bg-canvas');
    if (canvas) canvas.style.opacity = theme === 'dark' ? '0.12' : '0.04';

    if (window._bgUpdateFill) {
        window._bgUpdateFill(theme === 'dark' ? '#fff' : '#000');
    }

    const themeSpan = document.querySelector('[data-i18n="theme_toggle"]');
    if (themeSpan) {
        if (_currentLang === 'zh') {
            themeSpan.textContent = theme === 'dark' ? '亮色' : '暗色';
        } else {
            themeSpan.textContent = theme === 'dark' ? 'LIGHT' : 'DARK';
        }
    }
}

document.getElementById('btn-theme').addEventListener('click', () => {
    applyTheme(_currentTheme === 'dark' ? 'light' : 'dark');
});

document.getElementById('btn-lang').addEventListener('click', () => {
    applyLang(_currentLang === 'en' ? 'zh' : 'en');
});

applyTheme(_currentTheme);
applyLang(_currentLang);

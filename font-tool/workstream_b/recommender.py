"""
工作流 B — 推荐引擎

流程：用户设计描述 → 提取需求标签 → 在字体库中检索 → 评分排序 → 输出推荐

v2: 关键词映射已对齐 seed_data.json 中实际存在的 mood_tags 与 suitable_for。
"""

import re
from shared.models import (
    DesignBriefRequest,
    FontRecommendation,
    FontRecommendationResult,
)
from workstream_b import database

# ── 关键词 → 标签映射表 ──
# 每个关键词映射到字体数据里 **真实存在** 的 mood_tags 和 suitable_for 值。
# 用户输入只要包含左侧关键词，就会激活右侧全部标签用于匹配评分。

KEYWORD_TO_TAGS: dict[str, list[str]] = {

    # ===== 气质 / 风格关键词 =====
    "现代":     ["现代", "清晰", "中性", "UI界面", "企业品牌"],
    "科技":     ["现代", "科技", "工程", "冷静", "数据看板", "B端SaaS", "仪表盘"],
    "优雅":     ["优雅", "精致", "出版", "高端品牌文案", "香水", "婚礼请柬"],
    "高端":     ["优雅", "精致", "高端", "高冷", "品牌故事", "高端品牌文案"],
    "奢侈":     ["优雅", "精致", "高端", "高冷", "时尚", "香水", "香水包装"],
    "专业":     ["专业", "中性", "稳重", "正式", "企业品牌", "企业官网", "白皮书"],
    "友好":     ["友好", "亲和", "温暖", "圆润", "移动App", "社交产品"],
    "活泼":     ["活泼", "年轻", "趣味", "圆润", "亲和", "综艺感标题", "社媒封面"],
    "年轻":     ["年轻", "活泼", "醒目", "都市", "短视频封面", "B站封面"],
    "严肃":     ["正式", "稳重", "可信", "学术", "法律文件", "论文"],
    "温暖":     ["温暖", "亲和", "友好", "温润", "人文", "手帐风PPT"],
    "冷静":     ["冷静", "中性", "理性", "工业", "数据看板", "仪表盘"],
    "理性":     ["理性", "冷静", "工业", "标准", "工程", "数据可视化"],
    "大胆":     ["醒目", "力量", "粗体", "海报", "运动品牌", "活动海报"],
    "极简":     ["极简", "中性", "清晰", "现代", "导视系统", "极简海报"],
    "复古":     ["复古", "经典", "怀旧", "传统", "怀旧设计", "复古海报"],
    "经典":     ["经典", "古典", "出版", "传统", "书籍", "经典名著再版"],
    "浪漫":     ["浪漫", "优雅", "手写感", "婚礼请柬", "婚礼网站", "邀请函"],
    "有力":     ["力量", "醒目", "粗体", "运动品牌", "活动海报", "电竞标题"],
    "柔和":     ["圆润", "亲和", "友好", "温暖", "健康App", "天气App"],
    "国际化":   ["国际化", "国际", "中性", "现代", "多语言混排", "多语言网站"],
    "几何":     ["几何", "现代", "人文几何", "Startup Logo", "极简海报"],
    "女性":     ["优雅", "精致", "温暖", "浪漫", "美妆品牌", "美妆Landing"],
    "男性":     ["力量", "醒目", "工业", "稳重", "运动品牌", "汽车广告"],
    "可信":     ["可信", "稳重", "正式", "专业", "企业官网", "金融数字"],
    "时尚":     ["时尚", "高冷", "现代", "精致", "时尚博客", "时尚电商", "时尚品牌"],
    "街头":     ["都市", "醒目", "力量", "运动潮牌", "T恤字"],
    "文艺":     ["文艺", "独立", "温暖", "人文", "独立音乐", "咖啡馆", "文创市集"],
    "清新":     ["清晰", "友好", "亲和", "轻松", "天气App", "社交产品"],
    "硬朗":     ["力量", "工业", "醒目", "稳重", "汽车", "运动品牌"],
    "简约":     ["极简", "清晰", "中性", "现代", "导视系统"],
    "醒目":     ["醒目", "力量", "粗体", "促销", "海报标题", "电商首屏"],
    "稳重":     ["稳重", "正式", "可信", "专业", "年报", "企业内刊"],
    "书法":     ["书法感", "传统", "典雅", "诗词排版", "书法展览物料"],
    "传统":     ["传统", "古典", "典雅", "书卷气", "国学教育", "博物馆"],
    "古典":     ["古典", "典雅", "传统", "出版", "经典名著再版", "博物馆解说"],
    "可爱":     ["圆润", "趣味", "活泼", "童趣", "儿童教育", "宠物店"],
    "圆润":     ["圆润", "亲和", "友好", "App", "移动App", "社交产品"],
    "轻奢":     ["轻奢", "纤细", "精致", "时尚", "时尚电商", "精品电商"],
    "中性":     ["中性", "清晰", "现代", "中性", "UI界面", "表单"],
    "工业":     ["工业", "理性", "标准", "冷静", "汽车", "工程图纸风海报"],
    "人文":     ["人文", "温暖", "温润", "阅读", "博物馆", "个人博客"],
    "开源":     ["开源", "免费", "技术", "开源文档", "开源官网", "Linux桌面"],
    "促销":     ["促销", "醒目", "流量", "力量", "电商首屏", "电商运营", "直播预告"],
    "装饰":     ["装饰", "创意", "个性", "展示", "展览标题"],
    "个性":     ["个性", "创意", "装饰", "独立", "独立音乐", "手作品牌"],
    "创意":     ["创意", "个性", "装饰", "文艺", "文创市集", "展览标题"],
    "沉稳":     ["沉稳", "沉静", "正式", "学院", "大学出版社", "学术介绍"],
    "正式":     ["正式", "稳重", "可信", "专业", "法律文件", "政府服务"],
    "童趣":     ["童趣", "活泼", "圆润", "趣味", "儿童教育", "幼儿园海报"],
    "高冷":     ["高冷", "时尚", "对比", "杂志", "时尚杂志", "美妆大片"],

    # ===== 行业 / 应用场景关键词 =====
    "品牌":     ["品牌故事", "企业品牌", "企业VI", "Logo", "中小企业VI"],
    "官网":     ["企业官网", "企业站", "UI界面", "着陆页"],
    "海报":     ["海报", "海报标题", "活动海报", "极简海报", "促销横幅"],
    "标题":     ["醒目", "标题", "粗体", "力量", "海报标题", "展览标题", "新闻标题"],
    "正文":     ["正文排版", "阅读", "可读", "长文阅读", "阅读器"],
    "UI":       ["UI界面", "UI说明", "App", "现代", "SaaS后台", "组件库", "设计工具"],
    "APP":      ["移动App", "App界面", "UI界面", "APP导航", "APP界面"],
    "应用":     ["移动App", "App界面", "UI界面", "App"],
    "博客":     ["博客", "个人博客", "长文阅读", "文学网站", "阅读", "评论长文"],
    "杂志":     ["杂志", "杂志专栏", "杂志标题", "人文杂志", "编辑", "出版"],
    "婚礼":     ["婚礼请柬", "婚礼网站", "浪漫", "优雅", "邀请函"],
    "餐厅":     ["高端", "优雅", "精致", "咖啡馆品牌", "酒店"],
    "教育":     ["教育", "教材", "教育课件", "教育SaaS", "教育软件", "教学演示"],
    "儿童":     ["儿童", "童趣", "圆润", "活泼", "儿童教育", "儿童课件", "幼儿园海报"],
    "金融":     ["可信", "稳重", "正式", "专业", "金融数字", "理财入门App", "年报"],
    "护肤":     ["优雅", "精致", "时尚", "高端", "美妆品牌", "美妆Landing"],
    "美妆":     ["优雅", "精致", "时尚", "高冷", "美妆品牌", "美妆大片", "美妆Landing"],
    "SaaS":     ["SaaS", "SaaS后台", "B端SaaS", "UI界面", "现代", "仪表盘"],
    "代码":     ["代码", "等宽", "极客", "代码截图", "代码海报", "IDE", "终端"],
    "音乐":     ["音乐", "活泼", "都市", "独立音乐", "专辑封面", "音乐节目单"],
    "运动":     ["力量", "醒目", "运动", "运动品牌", "运动潮牌", "体育品牌"],
    "游戏":     ["醒目", "年轻", "力量", "电竞", "电竞标题", "游戏公告"],
    "电商":     ["促销", "醒目", "商业", "流量", "电商运营", "电商首屏", "精品电商"],
    "包装":     ["精致", "出版", "包装说明", "香水包装", "节庆贺卡"],
    "导视":     ["导视", "清晰", "功能", "导视系统", "路标导视", "铁路机场", "机场车站"],
    "医疗":     ["清晰", "可信", "专业", "友好", "医院APP", "无障碍标识"],
    "法律":     ["正式", "可信", "稳重", "学术", "法律文件", "法律引用", "律所文书感"],
    "视频":     ["醒目", "年轻", "短视频封面", "短视频花字", "视频字幕", "vlog片头字"],
    "直播":     ["促销", "醒目", "流量", "直播课", "直播预告", "直播贴片"],
    "新闻":     ["新闻", "可读", "稳重", "新闻站", "新闻标题", "新闻内文", "新闻评论"],
    "PPT":      ["清晰", "专业", "PPT", "PPT标题", "幻灯片", "高端PPT引言"],
    "简历":     ["清晰", "专业", "中性", "简历", "名片"],
    "名片":     ["精致", "专业", "名片", "简历"],
    "邮件":     ["实用", "中性", "邮件", "邮件HTML", "邮件模板"],
    "表格":     ["等宽", "清晰", "对齐", "表格", "对齐表格", "数据表格", "Excel"],
    "数据":     ["数据", "清晰", "等宽", "数据看板", "数据可视化", "数据表格", "仪表盘"],
    "汽车":     ["工业", "力量", "稳重", "汽车", "汽车广告", "工具品牌"],
    "文化":     ["文化", "人文", "传统", "文化机构", "博物馆", "博物馆导览"],
    "博物馆":   ["人文", "古典", "优雅", "博物馆", "博物馆导览", "博物馆解说", "艺术评论"],
    "咖啡":     ["温暖", "文艺", "独立", "咖啡馆", "咖啡馆品牌"],
    "酒店":     ["精致", "高端", "优雅", "酒店", "生活方式品牌"],
    "餐饮":     ["温暖", "亲和", "精致", "咖啡馆品牌", "酒店"],
    "旅游":     ["友好", "国际", "人文", "旅游品牌", "导视系统"],
    "出版":     ["出版", "阅读", "书籍", "正文排版", "图书正文"],
    "书籍":     ["书籍", "出版", "阅读", "书卷气", "图书正文", "长文阅读"],
    "诗词":     ["传统", "典雅", "书法感", "诗词排版", "诗词散文", "诗集"],
    "展览":     ["展示", "醒目", "创意", "展览标题", "展览导视", "展览主标题"],
    "摄影":     ["精致", "优雅", "编辑", "摄影展", "摄影集", "都市摄影展"],
    "Logo":     ["品牌故事", "企业品牌", "Logo", "Logo字标", "Startup Logo"],
    "logo":     ["品牌故事", "企业品牌", "Logo", "Logo字标", "Startup Logo"],
    "报纸":     ["新闻", "可读", "报刊", "大众", "报纸杂志", "新闻内文"],
    "公众号":   ["新媒体", "年轻", "醒目", "公众号头图", "B站封面", "社媒封面"],
    "小红书":   ["时尚", "年轻", "精致", "社媒封面", "美食探店"],
    "抖音":     ["醒目", "年轻", "流量", "短视频封面", "短视频花字", "直播预告"],
    "B站":      ["年轻", "活泼", "醒目", "B站封面", "短视频封面", "设计教程"],
    "微信":     ["中性", "清晰", "专业", "公众号头图", "社媒封面"],
    "政府":     ["正式", "稳重", "大众", "政务感", "政府服务", "政府表格"],
    "公文":     ["正式", "稳重", "正式", "政府表格", "政府服务"],
    "论文":     ["正式", "学术", "可读", "经济", "论文", "论文附录"],
    "编程":     ["等宽", "代码", "极客", "IDE", "终端", "代码截图"],
    "终端":     ["等宽", "代码", "极客", "终端", "终端模拟", "CLI工具"],
    "开发":     ["等宽", "技术", "开源", "IDE", "技术博客", "开源文档"],
    "技术":     ["技术", "代码", "极客", "现代", "技术博客", "技术文档", "API文档"],
    "文档":     ["可读", "清晰", "专业", "技术文档", "用户手册", "API文档", "文档站"],
    "无障碍":   ["清晰", "友好", "无障碍", "无障碍网页", "无障碍标识", "老年友好界面"],
    "老年":     ["清晰", "友好", "大众", "实用", "老年友好界面", "无障碍网页"],
    "印刷":     ["出版", "书籍", "阅读", "正文排版", "图书正文"],
    "屏幕":     ["屏显", "UI", "清晰", "UI界面", "移动App", "SaaS后台"],
    "中文":     ["正文排版", "多语言混排", "企业品牌"],
    "英文":     ["国际", "品牌故事", "企业官网"],
    "混排":     ["多语言混排", "国际", "中性"],
    "免费":     ["开源", "免费", "开源文档", "开源官网"],
    "商用":     ["品牌故事", "企业品牌", "企业VI"],

    # ===== English Style / Mood Keywords =====
    "elegant":      ["优雅", "精致", "出版", "高端品牌文案", "香水", "婚礼请柬"],
    "nice":         ["优雅", "友好", "精致", "亲和", "温暖", "品牌故事"],
    "beautiful":    ["优雅", "精致", "浪漫", "出版", "高端品牌文案"],
    "modern":       ["现代", "清晰", "中性", "UI界面", "企业品牌"],
    "minimal":      ["极简", "中性", "清晰", "现代", "导视系统", "极简海报"],
    "minimalist":   ["极简", "中性", "清晰", "现代", "导视系统"],
    "simple":       ["极简", "清晰", "中性", "现代", "导视系统"],
    "clean":        ["清晰", "中性", "现代", "极简", "UI界面"],
    "professional": ["专业", "中性", "稳重", "正式", "企业品牌", "企业官网"],
    "corporate":    ["专业", "中性", "稳重", "企业品牌", "企业VI", "企业官网"],
    "bold":         ["醒目", "力量", "粗体", "海报", "运动品牌", "活动海报"],
    "strong":       ["力量", "醒目", "粗体", "运动品牌", "活动海报"],
    "friendly":     ["友好", "亲和", "温暖", "圆润", "移动App", "社交产品"],
    "warm":         ["温暖", "亲和", "友好", "温润", "人文", "手帐风PPT"],
    "cool":         ["冷静", "中性", "理性", "现代", "科技", "数据看板"],
    "playful":      ["活泼", "年轻", "趣味", "圆润", "亲和", "社媒封面"],
    "fun":          ["活泼", "年轻", "趣味", "圆润", "社媒封面"],
    "cute":         ["圆润", "趣味", "活泼", "童趣", "儿童教育", "宠物店"],
    "serious":      ["正式", "稳重", "可信", "学术", "法律文件", "论文"],
    "formal":       ["正式", "稳重", "可信", "专业", "法律文件", "政府服务"],
    "vintage":      ["复古", "经典", "怀旧", "传统", "怀旧设计", "复古海报"],
    "retro":        ["复古", "经典", "怀旧", "传统", "怀旧设计"],
    "classic":      ["经典", "古典", "出版", "传统", "书籍", "经典名著再版"],
    "traditional":  ["传统", "古典", "典雅", "书卷气", "国学教育", "博物馆"],
    "romantic":     ["浪漫", "优雅", "手写感", "婚礼请柬", "婚礼网站"],
    "luxury":       ["优雅", "精致", "高端", "高冷", "时尚", "香水"],
    "premium":      ["优雅", "精致", "高端", "高冷", "品牌故事", "高端品牌文案"],
    "high-end":     ["优雅", "精致", "高端", "高冷", "品牌故事"],
    "fashionable":  ["时尚", "高冷", "现代", "精致", "时尚博客", "时尚电商"],
    "trendy":       ["时尚", "年轻", "现代", "都市", "时尚电商"],
    "stylish":      ["时尚", "精致", "现代", "高冷", "时尚品牌"],
    "fashion":      ["时尚", "高冷", "现代", "精致", "时尚博客", "时尚电商"],
    "geometric":    ["几何", "现代", "人文几何", "Startup Logo", "极简海报"],
    "feminine":     ["优雅", "精致", "温暖", "浪漫", "美妆品牌"],
    "masculine":    ["力量", "醒目", "工业", "稳重", "运动品牌"],
    "neutral":      ["中性", "清晰", "现代", "UI界面", "表单"],
    "creative":     ["创意", "个性", "装饰", "文艺", "文创市集", "展览标题"],
    "artistic":     ["文艺", "独立", "温暖", "人文", "独立音乐", "咖啡馆"],
    "sophisticated":["优雅", "精致", "高端", "出版", "品牌故事"],
    "refined":      ["精致", "优雅", "高端", "出版", "品牌故事"],
    "delicate":     ["精致", "纤细", "优雅", "时尚", "时尚电商"],
    "powerful":     ["力量", "醒目", "粗体", "运动品牌", "活动海报"],
    "energetic":    ["活泼", "年轻", "醒目", "运动", "运动品牌"],
    "dynamic":      ["活泼", "年轻", "醒目", "都市", "运动品牌"],
    "calm":         ["冷静", "中性", "理性", "极简", "导视系统"],
    "quiet":        ["冷静", "沉静", "极简", "人文", "博物馆"],
    "soft":         ["圆润", "亲和", "友好", "温暖", "健康App"],
    "gentle":       ["温暖", "亲和", "友好", "温润", "人文"],
    "sharp":        ["醒目", "力量", "现代", "科技", "海报标题"],
    "edgy":         ["都市", "醒目", "力量", "个性", "运动潮牌"],
    "urban":        ["都市", "醒目", "年轻", "现代", "运动潮牌"],
    "industrial":   ["工业", "理性", "标准", "冷静", "汽车"],
    "techy":        ["现代", "科技", "工程", "冷静", "数据看板", "B端SaaS"],
    "tech":         ["现代", "科技", "工程", "冷静", "数据看板", "B端SaaS"],
    "handwritten":  ["手写感", "温润", "日常", "书法感", "笔记软件"],
    "script":       ["手写感", "浪漫", "优雅", "婚礼请柬", "邀请函"],
    "decorative":   ["装饰", "创意", "个性", "展示", "展览标题"],
    "display":      ["醒目", "装饰", "创意", "海报标题", "展览标题"],
    "readable":     ["可读", "清晰", "正文排版", "长文阅读", "阅读器"],
    "legible":      ["可读", "清晰", "正文排版", "阅读", "阅读器"],
    "trustworthy":  ["可信", "稳重", "正式", "专业", "企业官网"],
    "reliable":     ["可信", "稳重", "正式", "专业", "企业品牌"],
    "approachable": ["友好", "亲和", "温暖", "圆润", "移动App"],
    "inviting":     ["友好", "亲和", "温暖", "移动App", "社交产品"],
    "youthful":     ["年轻", "活泼", "醒目", "都市", "短视频封面"],
    "mature":       ["稳重", "正式", "可信", "经典", "企业品牌"],
    "timeless":     ["经典", "古典", "出版", "传统", "书籍"],
    "innovative":   ["现代", "科技", "创意", "Startup Logo", "B端SaaS"],
    "futuristic":   ["现代", "科技", "几何", "极简", "科技品牌"],
    "nostalgic":    ["复古", "怀旧", "传统", "经典", "怀旧设计"],
    "cozy":         ["温暖", "亲和", "友好", "咖啡馆", "咖啡馆品牌"],
    "chic":         ["时尚", "精致", "高冷", "轻奢", "时尚电商"],
    "classy":       ["优雅", "经典", "高端", "出版", "品牌故事"],
    "graceful":     ["优雅", "精致", "浪漫", "出版", "高端品牌文案"],
    "striking":     ["醒目", "力量", "粗体", "海报标题", "活动海报"],
    "eye-catching": ["醒目", "力量", "促销", "海报标题", "电商首屏"],
    "subtle":       ["极简", "中性", "精致", "导视系统", "品牌故事"],

    # ===== English Industry / Use-Case Keywords =====
    "brand":        ["品牌故事", "企业品牌", "企业VI", "Logo"],
    "branding":     ["品牌故事", "企业品牌", "企业VI", "Logo", "中小企业VI"],
    "website":      ["企业官网", "UI界面", "着陆页", "企业站"],
    "web":          ["企业官网", "UI界面", "着陆页", "SaaS后台"],
    "poster":       ["海报", "海报标题", "活动海报", "极简海报"],
    "heading":      ["醒目", "标题", "粗体", "海报标题", "展览标题"],
    "headline":     ["醒目", "标题", "粗体", "海报标题", "新闻标题"],
    "body":         ["正文排版", "阅读", "可读", "长文阅读"],
    "paragraph":    ["正文排版", "阅读", "可读", "长文阅读"],
    "app":          ["移动App", "App界面", "UI界面", "APP导航"],
    "mobile":       ["移动App", "App界面", "UI界面", "APP导航"],
    "blog":         ["博客", "个人博客", "长文阅读", "文学网站"],
    "magazine":     ["杂志", "杂志专栏", "编辑", "出版"],
    "editorial":    ["杂志", "编辑", "出版", "杂志标题"],
    "wedding":      ["婚礼请柬", "婚礼网站", "浪漫", "优雅", "邀请函"],
    "invitation":   ["婚礼请柬", "邀请函", "优雅", "浪漫"],
    "restaurant":   ["高端", "优雅", "精致", "咖啡馆品牌"],
    "cafe":         ["温暖", "文艺", "独立", "咖啡馆", "咖啡馆品牌"],
    "coffee":       ["温暖", "文艺", "独立", "咖啡馆", "咖啡馆品牌"],
    "education":    ["教育", "教材", "教育课件", "教育SaaS"],
    "children":     ["儿童", "童趣", "圆润", "活泼", "儿童教育"],
    "kids":         ["儿童", "童趣", "圆润", "活泼", "儿童教育"],
    "finance":      ["可信", "稳重", "正式", "专业", "金融数字"],
    "banking":      ["可信", "稳重", "正式", "金融数字", "年报"],
    "skincare":     ["优雅", "精致", "时尚", "高端", "美妆品牌"],
    "beauty":       ["优雅", "精致", "时尚", "高冷", "美妆品牌"],
    "cosmetics":    ["优雅", "精致", "时尚", "高冷", "美妆品牌"],
    "code":         ["代码", "等宽", "极客", "代码截图", "IDE"],
    "coding":       ["代码", "等宽", "极客", "IDE", "终端"],
    "programming":  ["等宽", "代码", "极客", "IDE", "终端"],
    "music":        ["音乐", "活泼", "都市", "独立音乐", "专辑封面"],
    "sports":       ["力量", "醒目", "运动", "运动品牌", "体育品牌"],
    "gaming":       ["醒目", "年轻", "力量", "电竞", "电竞标题"],
    "game":         ["醒目", "年轻", "力量", "电竞", "电竞标题"],
    "ecommerce":    ["促销", "醒目", "商业", "电商运营", "电商首屏"],
    "shopping":     ["促销", "醒目", "商业", "电商运营", "精品电商"],
    "packaging":    ["精致", "出版", "包装说明", "香水包装"],
    "signage":      ["导视", "清晰", "功能", "导视系统", "铁路机场"],
    "wayfinding":   ["导视", "清晰", "功能", "导视系统", "铁路机场"],
    "medical":      ["清晰", "可信", "专业", "友好", "医院APP"],
    "healthcare":   ["清晰", "可信", "专业", "友好", "医院APP"],
    "legal":        ["正式", "可信", "稳重", "法律文件", "律所文书感"],
    "video":        ["醒目", "年轻", "短视频封面", "视频字幕"],
    "presentation": ["清晰", "专业", "PPT", "PPT标题", "幻灯片"],
    "slides":       ["清晰", "专业", "PPT", "PPT标题", "幻灯片"],
    "resume":       ["清晰", "专业", "中性", "简历", "名片"],
    "dashboard":    ["数据", "清晰", "密度", "仪表盘", "SaaS后台"],
    "data":         ["数据", "清晰", "等宽", "数据看板", "数据可视化"],
    "news":         ["新闻", "可读", "稳重", "新闻站", "新闻标题"],
    "book":         ["书籍", "出版", "阅读", "书卷气", "图书正文"],
    "print":        ["出版", "书籍", "阅读", "正文排版"],
    "exhibition":   ["展示", "醒目", "创意", "展览标题", "展览导视"],
    "photography":  ["精致", "优雅", "编辑", "摄影展", "摄影集"],
    "hotel":        ["精致", "高端", "优雅", "酒店", "生活方式品牌"],
    "travel":       ["友好", "国际", "人文", "旅游品牌", "导视系统"],
    "food":         ["温暖", "亲和", "精致", "咖啡馆品牌"],
    "startup":      ["现代", "科技", "创意", "Startup Logo", "着陆页"],
    "saas":         ["SaaS", "SaaS后台", "B端SaaS", "UI界面", "现代"],
    "landing":      ["现代", "醒目", "品牌故事", "着陆页", "企业官网"],
    "portfolio":    ["精致", "现代", "创意", "个人博客", "摄影集"],
    "card":         ["精致", "专业", "名片", "简历"],
    "email":        ["实用", "中性", "邮件", "邮件HTML"],
    "social":       ["年轻", "醒目", "新媒体", "社媒封面", "公众号头图"],
    "instagram":    ["时尚", "精致", "年轻", "社媒封面", "美食探店"],
    "youtube":      ["醒目", "年轻", "流量", "短视频封面"],
    "tiktok":       ["醒目", "年轻", "流量", "短视频封面", "短视频花字"],
    "advertising":  ["醒目", "品牌故事", "促销", "活动海报"],
    "ad":           ["醒目", "品牌故事", "促销", "活动海报"],
    "marketing":    ["品牌故事", "促销", "醒目", "着陆页", "社媒封面"],
    "nonprofit":    ["人文", "温暖", "友好", "公益海报", "非营利"],
    "charity":      ["人文", "温暖", "友好", "公益海报", "非营利"],
    "museum":       ["人文", "古典", "优雅", "博物馆", "博物馆导览"],
    "art":          ["文艺", "创意", "优雅", "展览标题", "艺术评论"],
    "wine":         ["优雅", "古典", "精致", "红酒品牌", "香水文案"],
    "pet":          ["友好", "圆润", "活泼", "童趣", "宠物店"],
    "movie":        ["醒目", "编辑", "电影标题", "海报标题"],
    "film":         ["醒目", "编辑", "电影标题", "纪录片标题"],
    "podcast":      ["现代", "都市", "友好", "播客封面", "个人博客"],
    "wellness":     ["友好", "温暖", "亲和", "健康App", "天气App"],
    "health":       ["清晰", "友好", "温暖", "健康App", "医院APP"],
    "fitness":      ["力量", "醒目", "运动", "运动品牌", "体育品牌"],
    "automotive":   ["工业", "力量", "稳重", "汽车", "汽车广告"],
    "car":          ["工业", "力量", "稳重", "汽车", "汽车广告"],
    "real estate":  ["高端", "稳重", "可信", "企业品牌", "企业官网"],
    "architecture": ["极简", "现代", "几何", "工业", "导视系统"],
    "interior":     ["精致", "极简", "现代", "优雅", "生活方式品牌"],
    "jewelry":      ["优雅", "精致", "高端", "轻奢", "高端品牌文案"],
    "watch":        ["精致", "高端", "经典", "工业", "高端品牌文案"],
    "perfume":      ["优雅", "精致", "高冷", "香水", "香水包装"],

    # ===== 中文场景补充 =====
    "电竞":     ["醒目", "力量", "年轻", "电竞", "电竞标题", "游戏公告"],
    "综艺":     ["活泼", "趣味", "醒目", "综艺感标题", "综艺字幕", "综艺包装"],
    "手写":     ["手写感", "温润", "日常", "书法感", "笔记软件", "手帐风PPT"],
    "笔记":     ["手写感", "温润", "日常", "笔记软件", "个人博客", "阅读器"],
    "古风":     ["传统", "典雅", "古典", "书法感", "诗词排版", "国学教育"],
    "国风":     ["传统", "典雅", "古典", "书法感", "博物馆", "文化机构"],
    "中国风":   ["传统", "典雅", "古典", "书法感", "博物馆", "国学教育"],
    "节日":     ["活泼", "促销", "醒目", "节日海报", "节庆贺卡"],
    "春节":     ["传统", "醒目", "促销", "节日海报", "节庆贺卡"],
    "圣诞":     ["装饰", "活泼", "节日海报", "节庆贺卡"],
    "情人节":   ["浪漫", "优雅", "婚礼请柬", "邀请函"],
    "课程":     ["教育", "清晰", "可读", "教育课件", "课程卖点", "知识付费讲义"],
    "知识付费": ["教育", "醒目", "新媒体", "知识付费", "知识付费讲义", "课程卖点"],
    "手账":     ["手写感", "趣味", "日常", "手帐风PPT", "文创周边"],
    "宠物":     ["友好", "圆润", "活泼", "童趣", "宠物店"],
    "红酒":     ["优雅", "古典", "精致", "红酒品牌", "香水文案"],
    "奶茶":     ["圆润", "活泼", "亲和", "年轻", "美食探店"],
    "潮牌":     ["都市", "醒目", "力量", "个性", "运动潮牌", "T恤字"],
    "电影":     ["醒目", "编辑", "电影标题", "纪录片标题", "海报标题"],
    "纪录片":   ["人文", "稳重", "沉静", "纪录片标题", "独立音乐"],
    "播客":     ["现代", "都市", "友好", "播客封面", "个人博客"],
    "简报":     ["清晰", "中性", "实用", "PPT", "幻灯片", "轻松简报"],
    "仪表盘":   ["数据", "清晰", "密度", "仪表盘", "SaaS后台", "数据看板"],
    "后台":     ["UI", "清晰", "密度", "SaaS后台", "B端SaaS", "组件库"],
    "小程序":   ["现代", "清晰", "UI界面", "移动App", "App界面"],
    "H5":       ["现代", "年轻", "醒目", "着陆页", "移动App"],
    "着陆页":   ["现代", "醒目", "品牌故事", "着陆页", "企业官网"],
    "公益":     ["人文", "温暖", "友好", "公益海报", "非营利"],
    "非营利":   ["人文", "温暖", "友好", "公益海报", "非营利"],
}


def extract_tags(description: str) -> list[str]:
    """从用户描述中提取关联标签"""
    tags = set()
    desc_lower = description.lower()
    for keyword, mapped_tags in KEYWORD_TO_TAGS.items():
        if keyword.lower() in desc_lower or keyword in description:
            tags.update(mapped_tags)
    return list(tags)


def score_font(font: dict, desired_tags: list[str], brief: DesignBriefRequest) -> float:
    """给一个字体打分：标签命中越多 + 不冲突 → 分越高"""
    all_font_tags = set(
        font.get("mood_tags", []) + font.get("suitable_for", [])
    )
    not_suitable = set(font.get("not_suitable_for", []))

    hit = len(set(desired_tags) & all_font_tags)
    conflict = len(set(desired_tags) & not_suitable)

    if not desired_tags:
        return 0.0

    score = (hit - conflict * 1.5) / max(len(desired_tags), 1)
    score = max(0.0, min(1.0, score))

    if brief.usage:
        usage_val = brief.usage.value if hasattr(brief.usage, "value") else str(brief.usage)
        if usage_val in str(all_font_tags):
            score = min(1.0, score + 0.1)

    return round(score, 3)


def _is_english_input(text: str) -> bool:
    """Detect if input is primarily English."""
    ascii_count = sum(1 for c in text if c.isascii() and c.isalpha())
    total_alpha = sum(1 for c in text if c.isalpha())
    return total_alpha > 0 and ascii_count / total_alpha > 0.5


def generate_reason(font: dict, matched_tags: list[str], brief: DesignBriefRequest) -> str:
    """Generate recommendation reason, auto-detect language."""
    name = font["font_name"]
    mood = font.get("mood_tags", [])[:3]
    suitable = font.get("suitable_for", [])[:2]
    lic = font.get("license", "")

    if _is_english_input(brief.description):
        mood_str = ", ".join(mood) if mood else "neutral"
        suitable_str = ", ".join(suitable) if suitable else "general use"
        matched_str = ", ".join(matched_tags[:3]) if matched_tags else ""

        parts = [f"{name} has a {mood_str} character"]
        if matched_str:
            parts.append(f"aligns well with your needs for \"{matched_str}\"")
        parts.append(f"great for {suitable_str}")

        if lic and "OFL" in lic:
            parts.append("open-source and free for commercial use")
        elif lic and "Apache" in lic:
            parts.append("Apache licensed, free for commercial use")
        elif lic and "免费商用" in lic:
            parts.append("free for commercial use")

        return ", ".join(parts) + "."
    else:
        mood_str = "、".join(mood) if mood else "中性"
        suitable_str = "、".join(suitable) if suitable else "通用场景"
        matched_str = "、".join(matched_tags[:3]) if matched_tags else ""

        parts = [f"{name} 具有{mood_str}的气质"]
        if matched_str:
            parts.append(f"与你描述中的「{matched_str}」需求高度吻合")
        parts.append(f"适合{suitable_str}")

        if lic and "OFL" in lic:
            parts.append("免费开源，商用无忧")
        elif lic and "Apache" in lic:
            parts.append("Apache 协议，可自由商用")
        elif lic and "免费商用" in lic:
            parts.append("免费商用")

        return "，".join(parts) + "。"


_FALLBACK_FONTS = [
    "helvetica", "inter", "roboto", "lato", "garamond",
    "montserrat", "open-sans", "playfair-display", "思源黑体", "georgia",
]


def _get_fallback_recommendations(all_fonts: list[dict], brief: DesignBriefRequest) -> list[tuple]:
    """Return versatile general-purpose fonts when no tags match."""
    fallback = []
    for font in all_fonts:
        if font["font_id"] in _FALLBACK_FONTS:
            tags = font.get("mood_tags", [])[:2]
            fallback.append((font, 0.3, tags))
    fallback.sort(key=lambda x: _FALLBACK_FONTS.index(x[0]["font_id"]) if x[0]["font_id"] in _FALLBACK_FONTS else 99)
    return fallback[:5]


def _is_chinese_font(font_name: str) -> bool:
    return any("\u4e00" <= c <= "\u9fff" for c in font_name)


def recommend(brief: DesignBriefRequest) -> FontRecommendationResult:
    """主推荐流程"""
    import time
    start = time.perf_counter()

    en = _is_english_input(brief.description)
    desired_tags = extract_tags(brief.description)
    all_fonts = database.get_all_fonts_with_tags()

    lang_val = ""
    if brief.language:
        lang_val = brief.language.value if hasattr(brief.language, "value") else str(brief.language)

    scored = []
    for font in all_fonts:
        if lang_val == "英文" and _is_chinese_font(font.get("font_name", "")):
            continue
        if lang_val == "中文" and not _is_chinese_font(font.get("font_name", "")):
            continue

        sc = score_font(font, desired_tags, brief)
        if sc > 0:
            all_font_tags = set(font.get("mood_tags", []) + font.get("suitable_for", []))
            matched = list(set(desired_tags) & all_font_tags)
            scored.append((font, sc, matched))

    scored.sort(key=lambda x: x[1], reverse=True)
    top = scored[:5]

    if not top:
        top = _get_fallback_recommendations(all_fonts, brief)
        if lang_val == "英文":
            top = [(f, s, t) for f, s, t in top if not _is_chinese_font(f.get("font_name", ""))]
        elif lang_val == "中文":
            top = [(f, s, t) for f, s, t in top if _is_chinese_font(f.get("font_name", ""))]

    recommendations = []
    for font, sc, matched in top:
        recommendations.append(
            FontRecommendation(
                font_id=font["font_id"],
                font_name=font["font_name"],
                match_score=sc,
                reason=generate_reason(font, matched, brief),
                tags_matched=matched,
            )
        )

    if desired_tags:
        if en:
            analysis = f"Core tags from your brief: {', '.join(desired_tags[:6])}."
        else:
            analysis = f"你的设计需求核心标签：{'、'.join(desired_tags[:6])}。"
    else:
        if en:
            analysis = (
                "No specific style keywords detected. Here are versatile general-purpose recommendations. "
                "Try describing your project with keywords like \"luxury brand website\", \"children's education app\", \"minimalist poster\", etc."
            )
        else:
            analysis = "未能从描述中提取到明确的风格标签，以下是通用推荐。请尝试用更具体的关键词描述你的项目，例如「科技品牌官网」「儿童教育APP」「文艺咖啡馆海报」等。"

    if brief.usage:
        usage_val = brief.usage.value if hasattr(brief.usage, "value") else str(brief.usage)
        analysis += f" {'Usage' if en else '用途'}：{usage_val}。"
    if brief.medium:
        medium_val = brief.medium.value if hasattr(brief.medium, "value") else str(brief.medium)
        analysis += f" {'Medium' if en else '媒介'}：{medium_val}。"

    elapsed = int((time.perf_counter() - start) * 1000)

    return FontRecommendationResult(
        recommendations=recommendations,
        brief_analysis=analysis,
        processing_time_ms=elapsed,
    )

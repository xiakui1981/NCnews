import json
import os
from datetime import datetime, timezone
import hashlib
import re

import requests
import feedparser

# -------------------------
# 0) 你可以改的地方（不懂编程也能改）
# -------------------------

# 关键词：用于“是不是涉华”过滤（标题里包含任意一个就算）
CHINA_KEYWORDS = [
    "中国", "中華", "北京", "習近平", "台湾", "臺灣", "香港", "新疆", "チベット",
    "上海", "深圳", "広東", "一帯一路", "人民元", "中国軍", "中国海警"
]

# 话题分类：命中哪个关键词就归哪一类（按顺序匹配，先匹配先归类）
TOPIC_RULES = [
    ("政治外交", [
        "外交", "外相", "首相", "外務省", "大使", "首脳", "会談", "条約", "制裁", "安保",
        "領空", "領海", "尖閣", "南シナ海", "東シナ海", "台湾海峡", "軍", "ミサイル",
        "国防", "防衛", "NATO", "国連", "人権", "抗議", "声明", "デモ", "政権"
    ]),
    ("经济产业", [
        "経済", "景気", "株", "為替", "円", "ドル", "人民元", "輸出", "輸入", "貿易",
        "関税", "企業", "工場", "投資", "不動産", "金融", "市場", "サプライチェーン",
        "半導体", "EV", "電池", "レアアース", "インフレ", "GDP", "失業"
    ]),
    ("科技", [
        "AI", "人工知能", "半導体", "量子", "宇宙", "ロケット", "衛星", "通信", "5G",
        "6G", "サイバー", "ハッキング", "データ", "ソフトウェア", "アプリ", "ロボット",
        "研究", "技術", "特許", "バイオ", "ワクチン"
    ]),
    ("社会治安", [
        "事件", "逮捕", "容疑", "起訴", "判決", "警察", "詐欺", "スパイ", "不正",
        "密輸", "麻薬", "暴力", "強盗", "殺人", "傷害", "放火", "入管", "在留",
        "難民", "治安", "デモ", "衝突"
    ]),
]

# RSS 源：最省心先用 Google News（日本/日文）
RSS_SOURCES = [
    ("GoogleNews-中国", "https://news.google.com/rss/search?q=中国+when:1d&hl=ja&gl=JP&ceid=JP:ja"),
    ("GoogleNews-中日", "https://news.google.com/rss/search?q=日中+OR+中日+when:1d&hl=ja&gl=JP&ceid=JP:ja"),
    ("GoogleNews-台湾中国", "https://news.google.com/rss/search?q=台湾+AND+中国+when:1d&hl=ja&gl=JP&ceid=JP:ja"),
    ("GoogleNews-香港中国", "https://news.google.com/rss/search?q=香港+AND+中国+when:1d&hl=ja&gl=JP&ceid=JP:ja"),
]

OUT_PATH = "data/news.json"
MAX_ITEMS = 300


# -------------------------
# 1) 小工具函数
# -------------------------
def _sha(s: str) -> str:
    return hashlib.sha1(s.encode("utf-8")).hexdigest()

def _load_existing():
    if os.path.exists(OUT_PATH):
        with open(OUT_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"items": [], "generated_at": ""}

def _save(data):
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def _keyword_hit(title: str) -> bool:
    t = title or ""
    return any(k in t for k in CHINA_KEYWORDS)

def _topic_of(title: str) -> str:
    t = title or ""
    for topic, kws in TOPIC_RULES:
        if any(k in t for k in kws):
            return topic
    return "其他"

def _normalize_title(t: str) -> str:
    t = (t or "").strip()
    t = re.sub(r"\s+", " ", t)
    return t


# -------------------------
# 2) 翻译（离线免费）：Argos Translate
# -------------------------
def _ensure_argos_ja_zh():
    from argostranslate import package, translate
    installed = translate.get_installed_languages()
    codes = {l.code for l in installed}
    if "ja" in codes and ("zh" in codes or "zh-CN" in codes):
        return
    package.update_package_index()
    avail = package.get_available_packages()
    pkg = next((p for p in avail if p.from_code == "ja" and p.to_code == "zh"), None)
    if not pkg:
        raise RuntimeError("未找到 Argos 日->中 模型包。")
    pkg_path = pkg.download()
    package.install_from_path(pkg_path)

def _translate_ja_to_zh(text: str) -> str:
    from argostranslate import translate
    langs = translate.get_installed_languages()
    ja = next((l for l in langs if l.code == "ja"), None)
    zh = next((l for l in langs if l.code in ("zh", "zh-CN")), None)
    if not ja or not zh:
        return ""
    tr = ja.get_translation(zh)
    return tr.translate(text)


# -------------------------
# 3) 抓取 RSS 并生成 JSON
# -------------------------
def _fetch_feed(url: str):
    r = requests.get(
        url,
        timeout=25,
        headers={"User-Agent": "JapanChinaNewsTitleBot/1.0 (title-only; non-commercial)"},
    )
    r.raise_for_status()
    return feedparser.parse(r.text)

def main():
    existing = _load_existing()
    seen_ids = {_sha((x.get("link","") + "|" + x.get("title_ja","")).strip()) for x in existing.get("items", [])}

    # 翻译模型（失败也没关系：就先显示日文标题）
    can_translate = True
    try:
        _ensure_argos_ja_zh()
    except Exception:
        can_translate = False

    new_items = []

    for feed_name, feed_url in RSS_SOURCES:
        d = _fetch_feed(feed_url)
        for e in d.entries[:120]:
            title_ja = _normalize_title(e.get("title") or "")
            link = (e.get("link") or "").strip()
            if not title_ja or not link:
                continue
            if not _keyword_hit(title_ja):
                continue

            item_id = _sha(link + "|" + title_ja)
            if item_id in seen_ids:
                continue

            # source（Google News RSS 有时提供 e.source.title）
            source = ""
            try:
                if hasattr(e, "source") and isinstance(e.source, dict):
                    source = (e.source.get("title") or "").strip()
            except Exception:
                source = ""

            published = e.get("published", "") or e.get("updated", "") or ""

            topic = _topic_of(title_ja)

            title_zh = ""
            if can_translate:
                try:
                    title_zh = _translate_ja_to_zh(title_ja).strip()
                except Exception:
                    title_zh = ""

            new_items.append({
                "title_ja": title_ja,
                "title_zh": title_zh,
                "topic": topic,
                "link": link,
                "source": source or feed_name,
                "published": published,
                "fetched_at": datetime.now(timezone.utc).isoformat(),
            })
            seen_ids.add(item_id)

    merged = new_items + existing.get("items", [])
    merged = merged[:MAX_ITEMS]

    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "items": merged,
    }
    _save(out)
    print(f"Added {len(new_items)} items; total {len(merged)}; translate={'on' if can_translate else 'off'}")

if __name__ == "__main__":
    main()

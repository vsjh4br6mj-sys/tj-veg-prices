#!/usr/bin/env python3
"""
天津滨海新区 · 蔬菜水果批发价格查询
──────────────────────────────
数据源：北京新发地农产品批发市场

用法:
  python3 fetch_prices.py                     # 生成完整HTML（含嵌入式数据）
  python3 fetch_prices.py --json              # 仅输出JSON数据到data.json
  python3 fetch_prices.py --json -o data.json
  python3 fetch_prices.py --open              # 生成HTML并打开浏览器
  
部署到 GitHub Pages + GitHub Actions 可实现手机端访问:
  详见 README.md
"""

import json
import os
import sys
import re
import argparse
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime
from html import escape

# ── 配置 ──
XINFADI_API = "http://www.xinfadi.com.cn/getPriceData.html"
REFERER = "http://www.xinfadi.com.cn/priceDetail.html"
DOWNLOAD_DIR = os.path.dirname(os.path.abspath(__file__))

SUGGESTIONS = [
    "大白菜", "娃娃菜", "小白菜", "圆白菜", "紫甘蓝",
    "芹菜", "菠菜", "莴笋", "生菜", "油菜", "香菜", "韭菜",
    "苦菊", "油麦菜", "菜花", "西兰花",
    "茄子", "黄瓜", "冬瓜", "苦瓜", "丝瓜", "西葫芦",
    "番茄", "辣椒", "青椒",
    "土豆", "红薯", "山药", "芋头", "胡萝卜", "白萝卜",
    "莲藕", "洋葱", "大蒜", "大葱", "生姜",
    "豆角", "豇豆", "荷兰豆", "毛豆", "黄豆芽", "绿豆芽",
    "香菇", "平菇", "金针菇", "杏鲍菇", "木耳",
    "玉米", "鸡蛋", "苹果", "梨", "香蕉", "葡萄",
    "草莓", "西瓜", "哈密瓜", "橙子", "橘子", "柚子",
    "芒果", "榴莲", "火龙果", "猕猴桃", "菠萝", "柠檬",
]


def fetch_prices(prod_name="", current=1, limit=200):
    """从新发地API获取批发价格"""
    params = f"current={current}&limit={limit}"
    if prod_name:
        params += f"&prodName={urllib.parse.quote(prod_name)}"

    url = f"{XINFADI_API}?{params}"
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "Referer": REFERER,
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "X-Requested-With": "XMLHttpRequest",
    }

    req = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as e:
        print(f"⚠️  网络请求失败: {e}")
        return None

    items = data.get("list", [])
    normalized = [
        {
            "name": i.get("prodName", ""),
            "category": i.get("prodCat", ""),
            "spec": i.get("specInfo", ""),
            "unit": i.get("unitInfo", ""),
            "low_price": float(i.get("lowPrice", 0)),
            "high_price": float(i.get("highPrice", 0)),
            "avg_price": float(i.get("avgPrice", 0)),
            "place": i.get("place", ""),
            "date": i.get("pubDate", ""),
        }
        for i in items
    ]
    return {
        "total": data.get("count", len(normalized)),
        "items": normalized,
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source": "北京新发地农产品批发市场",
    }


def generate_html(data):
    """生成完整的嵌入式HTML页面"""
    items_json = json.dumps(data["items"], ensure_ascii=False)
    suggestions_json = json.dumps(SUGGESTIONS, ensure_ascii=False)
    fetch_time = data.get("fetched_at", datetime.now().strftime("%Y-%m-%d %H:%M"))
    total = data["total"]

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>天津滨海新区 · 蔬菜水果批发价格</title>
<style>
:root {{
  --g50:#f0fdf4;--g100:#dcfce7;--g200:#bbf7d0;--g500:#22c55e;
  --g600:#16a34a;--g700:#15803d;--g800:#166534;
  --n50:#f9fafb;--n100:#f3f4f6;--n200:#e5e7eb;--n300:#d1d5db;
  --n400:#9ca3af;--n500:#6b7280;--n600:#4b5563;--n700:#374151;
  --n800:#1f2937;--r500:#f43f5e;--a500:#f59e0b;
  --rad:12px;--rads:8px;
}}
* {{ margin:0;padding:0;box-sizing:border-box; }}
body {{
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Hiragino Sans GB","Microsoft YaHei",sans-serif;
  background:var(--n50);color:var(--n800);line-height:1.5;
}}
.header {{
  background:linear-gradient(135deg,var(--g700),var(--g800));
  color:#fff;padding:24px 16px 20px;
}}
.inner {{ max-width:800px;margin:0 auto;display:flex;align-items:center;justify-content:space-between; }}
.header h1 {{ font-size:20px;font-weight:700; }}
.header .sub {{ font-size:13px;opacity:.8;margin-top:2px; }}
.main {{ max-width:800px;margin:0 auto;padding:16px; }}
.section {{ margin-bottom:16px; }}
.search {{ display:flex;gap:8px; }}
.wrap {{ flex:1;position:relative; }}
.wrap .ico {{ position:absolute;left:12px;top:50%;transform:translateY(-50%);color:var(--n400); }}
.inp {{ width:100%;padding:10px 12px 10px 38px;border:1px solid var(--n200);border-radius:var(--rads);
  font-size:15px;background:#fff;outline:none;transition:border-color .15s; }}
.inp:focus {{ border-color:var(--g500);box-shadow:0 0 0 3px rgba(34,197,94,.15); }}
.sugs {{ position:absolute;top:100%;left:0;right:0;background:#fff;border:1px solid var(--n200);
  border-radius:var(--rads);box-shadow:0 10px 15px -3px rgba(0,0,0,.1);z-index:50;max-height:240px;overflow-y:auto;display:none; }}
.sugs.show {{ display:block; }}
.si {{ padding:10px 14px;cursor:pointer;font-size:14px; }}
.si:hover {{ background:var(--g50); }}
.si+.si {{ border-top:1px solid var(--n100); }}
.btn {{
  display:inline-flex;align-items:center;gap:6px;padding:10px 18px;border:none;border-radius:var(--rads);
  font-size:14px;font-weight:500;cursor:pointer;transition:all .15s;white-space:nowrap;
}}
.btn:active {{ transform:scale(.97); }}
.btn-g {{ background:#fff;color:var(--g700); }}
.btn-g:hover {{ background:var(--g50); }}
.btn-gg {{ background:var(--g500);color:#fff; }}
.btn-gg:hover {{ background:var(--g600); }}
.btn-o {{ background:transparent;color:#fff;border:1px solid rgba(255,255,255,.3); }}
.btn-o:hover {{ background:rgba(255,255,255,.1); }}
.tags {{ display:flex;flex-wrap:wrap;gap:6px;margin-top:12px; }}
.tag {{
  display:inline-flex;align-items:center;padding:4px 12px;border:1px solid var(--n200);
  border-radius:20px;font-size:13px;color:var(--n600);background:#fff;cursor:pointer;transition:all .15s;
}}
.tag:hover {{ border-color:var(--g500);color:var(--g700);background:var(--g50); }}
.tag.on {{ border-color:var(--g500);color:#fff;background:var(--g500); }}
.bar {{
  display:flex;align-items:center;justify-content:space-between;padding:10px 14px;
  background:#fff;border:1px solid var(--n200);border-radius:var(--rads);margin-bottom:12px;
  font-size:13px;color:var(--n500);
}}
.bar .cnt {{ font-weight:600;color:var(--n700); }}
.pl {{ display:flex;flex-direction:column;gap:6px; }}
.pr {{
  display:flex;align-items:center;padding:10px 14px;background:#fff;border:1px solid var(--n200);
  border-radius:var(--rads);transition:all .15s;
}}
.pr:hover {{ border-color:var(--g200);box-shadow:0 1px 2px rgba(0,0,0,.05); }}
.pr .na {{ flex:1;min-width:0; }}
.pr .pn {{ font-size:15px;font-weight:600;color:var(--n800); }}
.pr .pm {{ font-size:12px;color:var(--n400);margin-top:1px; }}
.pa {{ display:flex;align-items:center;gap:16px;flex-shrink:0; }}
.pc {{ text-align:center;min-width:52px; }}
.pc .lb {{ font-size:11px;color:var(--n400); }}
.pc .vl {{ font-size:16px;font-weight:700; }}
.pc .vl.lo {{ color:var(--g600); }}
.pc .vl.av {{ color:var(--a500); }}
.pc .vl.hi {{ color:var(--r500); }}
.pc .un {{ font-size:11px;color:var(--n400);font-weight:400; }}
.es {{ text-align:center;padding:48px 16px;color:var(--n400); }}
.ft {{
  max-width:800px;margin:32px auto;padding:16px;text-align:center;
  font-size:12px;color:var(--n400);border-top:1px solid var(--n200);
}}
.ld {{ text-align:center;padding:32px;color:var(--n400); }}
.sp {{
  display:inline-block;width:28px;height:28px;border:3px solid var(--n200);
  border-top-color:var(--g500);border-radius:50%;animation:spin .7s linear infinite;margin-bottom:10px;
}}
@keyframes spin {{ to {{ transform:rotate(360deg); }} }}
@media(max-width:600px){{
  .header {{ padding:16px 12px 14px; }}
  .header h1 {{ font-size:17px; }}
  .main {{ padding:12px; }}
  .pr {{ padding:8px 10px; }}
  .pc {{ min-width:44px; }}
  .pc .vl {{ font-size:14px; }}
  .pr .pn {{ font-size:14px; }}
  .pa {{ gap:10px; }}
}}
</style>
</head>
<body>
<div class="header">
  <div class="inner">
    <div>
      <h1>🥬 滨海菜价</h1>
      <div class="sub">天津滨海新区 · 蔬菜水果批发价格</div>
    </div>
    <button class="btn btn-o" onclick="refresh()">
      <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 2v6h-6"/><path d="M3 12a9 9 0 0 1 15-6.7L21 8"/><path d="M3 22v-6h6"/><path d="M21 12a9 9 0 0 1-15 6.7L3 16"/></svg>
      刷新
    </button>
  </div>
</div>
<div class="main">
  <div class="section">
    <div class="search">
      <div class="wrap">
        <svg class="ico" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
        <input class="inp" id="s" type="text" placeholder="搜索蔬菜水果…" autocomplete="off">
        <div class="sugs" id="sugs"></div>
      </div>
      <button class="btn btn-gg" onclick="sr()">搜索</button>
    </div>
    <div class="tags" id="tags">
      <span class="tag on" data-n="">🔥 全部</span>
      <span class="tag" data-n="大白菜">大白菜</span>
      <span class="tag" data-n="黄瓜">黄瓜</span>
      <span class="tag" data-n="番茄">番茄</span>
      <span class="tag" data-n="土豆">土豆</span>
      <span class="tag" data-n="青椒">青椒</span>
      <span class="tag" data-n="大蒜">大蒜</span>
      <span class="tag" data-n="鸡蛋">鸡蛋</span>
      <span class="tag" data-n="苹果">苹果</span>
      <span class="tag" data-n="西瓜">西瓜</span>
    </div>
  </div>
  <div class="bar">
    <div>🕐 <span id="ut">{escape(fetch_time)}</span></div>
    <div>共 <span class="cnt" id="tc">{total}</span> 条</div>
  </div>
  <div id="ct"><div class="ld"><div class="sp"></div></div></div>
</div>
<div class="ft">
  <p>数据来源：<a href="http://www.xinfadi.com.cn/" target="_blank">北京新发地农产品批发市场</a> · 每日实时更新</p>
</div>
<script>
var D = {items_json};
var SG = {suggestions_json};
var N = '';
function r() {{
  var q = N, it = D;
  if (q) {{ q = q.toLowerCase(); it = it.filter(function(i){{return i.name.includes(q)||i.name.toLowerCase().includes(q);}}); }}
  document.getElementById('tc').textContent = it.length;
  if (!it.length) {{ document.getElementById('ct').innerHTML = '<div class=\"es\"><div style=\"font-size:40px\">🔍</div><div style=\"margin-top:8px;font-size:16px;color:#6b7280\">没有找到</div></div>'; return; }}
  document.getElementById('ct').innerHTML = '<div class=\"pl\">' + it.map(function(i){{
    var sp = i.spec ? ' · '+i.spec : '';
    return '<div class=\"pr\"><div class=\"na\"><div class=\"pn\">'+i.name+'</div><div class=\"pm\">📍 '+(i.place||'未知')+sp+'</div></div><div class=\"pa\"><div class=\"pc\"><div class=\"lb\">最低</div><div class=\"vl lo\">'+i.low_price.toFixed(2)+'</div></div><div class=\"pc\"><div class=\"lb\">均价</div><div class=\"vl av\">'+i.avg_price.toFixed(2)+'</div></div><div class=\"pc\"><div class=\"lb\">最高</div><div class=\"vl hi\">'+i.high_price.toFixed(2)+'</div></div><div class=\"pc\"><div class=\"un\">元/'+(i.unit||'斤')+'</div></div></div></div>';
  }}).join('') + '</div>';
}}
function sr() {{ N=document.getElementById('s').value.trim(); document.querySelectorAll('.tags .tag').forEach(function(t){{t.classList.toggle('on',t.dataset.n===N);}}); r(); hs(); }}
function hs() {{ document.getElementById('sugs').classList.remove('show'); }}
function dn(name) {{ document.getElementById('s').value=name; hs(); sr(); }}
var timer=null;
document.getElementById('s').addEventListener('input',function(){{
  var q=this.value.trim(); if(timer)clearTimeout(timer);
  if(!q){{hs();return;}}
  timer=setTimeout(function(){{
    var m=SG.filter(function(s){{return s.includes(q);}}).slice(0,20);
    if(!m.length){{hs();return;}}
    document.getElementById('sugs').innerHTML=m.map(function(s){{return '<div class=\"si\" onclick=\"dn(\\''+s+'\\')\">'+s+'</div>';}}).join('');
    document.getElementById('sugs').classList.add('show');
  }},150);
}});
document.getElementById('s').addEventListener('keydown',function(e){{if(e.key==='Enter'){{e.preventDefault();sr();}}if(e.key==='Escape')hs();}});
document.getElementById('s').addEventListener('focus',function(){{
  var q=this.value.trim();if(q){{
    var m=SG.filter(function(s){{return s.includes(q);}}).slice(0,20);
    if(m.length){{document.getElementById('sugs').innerHTML=m.map(function(s){{return '<div class=\"si\" onclick=\"dn(\\''+s+'\\')\">'+s+'</div>';}}).join('');document.getElementById('sugs').classList.add('show');}}
  }}
}});
document.addEventListener('click',function(e){{if(!e.target.closest('.wrap'))hs();}});
document.querySelectorAll('.tags .tag').forEach(function(t){{
  t.addEventListener('click',function(){{document.getElementById('s').value=t.dataset.n;N=t.dataset.n;sr();}});
}});
function refresh() {{
  var el=document.getElementById('ct');
  el.innerHTML = '<div class=\"ld\"><div class=\"sp\"></div><div>正在获取最新价格…</div></div>';
  fetch('data.json?'+Date.now()).then(function(r){{return r.json();}}).then(function(d){{
    D = d.items || d;
    document.getElementById('ut').textContent = d.fetched_at || new Date().toLocaleString('zh-CN');
    r();
  }}).catch(function(){{
    el.innerHTML='<div class=\"es\"><div style=\"font-size:40px\">⚠️</div><div style=\"margin-top:8px;font-size:16px\">刷新失败，请稍后再试</div></div>';
  }});
}}
r();
</script>
</body>
</html>"""
    return html


def main():
    parser = argparse.ArgumentParser(
        description="天津滨海新区蔬菜水果批发价格查询"
    )
    parser.add_argument(
        "-o", "--output",
        default="prices.html",
        help="输出文件路径"
    )
    parser.add_argument(
        "--json", action="store_true",
        help="输出JSON格式数据到 data.json"
    )
    parser.add_argument(
        "--open", action="store_true",
        help="生成后打开浏览器（仅HTML模式）"
    )
    args = parser.parse_args()

    print("🌐 正在获取批发市场价格数据...", flush=True)
    data = fetch_prices()

    if data is None or not data["items"]:
        print("❌ 数据获取失败！")
        sys.exit(1)

    print(f"📊 获取到 {len(data['items'])} 条价格记录", flush=True)

    if args.json:
        output_path = os.path.abspath(args.output if args.output != "prices.html" else "data.json")
        if not output_path.endswith(".json"):
            output_path += ".json"
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        print(f"✅ JSON已输出: {output_path}", flush=True)
    else:
        html = generate_html(data)
        output_path = os.path.abspath(args.output)
        if not output_path.endswith(".html"):
            output_path += ".html"
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(html)
        print(f"✅ HTML已生成: {output_path}", flush=True)

        if args.open:
            import subprocess
            subprocess.run(["open", output_path])
            print("🌐 已自动打开浏览器", flush=True)

    return output_path


if __name__ == "__main__":
    main()

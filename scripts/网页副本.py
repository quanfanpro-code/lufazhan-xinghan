"""将当前会话中已打开的单据主要字段重排为只读网页，用独立后台浏览器打印。"""
from decimal import Decimal, InvalidOperation
from html import escape
import re


def 显示(标题, 值):
    s = str(值 if 值 is not None else "").strip()
    if re.fullmatch(r"-?\d+\.\d+", s) and any(x in 标题 for x in ("金额", "合计", "借方", "贷方", "税额", "单价", "价格", "汇率", "数量")):
        整数, 小数 = s.split(".")
        位数 = max(0 if 标题 in ("数量", "汇率") else 2, len(小数.rstrip("0")))
        s = format(Decimal(s), f",.{位数}f")
    return escape(s)


def 核对(单, 数据):
    if not all(单.get(k) and 单[k] == 数据.get(k) for k in ("主键", "表单", "单号")):
        raise ValueError("网页副本与本张单据不匹配")
    fields = dict(数据["字段"])
    if 单["凭证"]:
        grid = next((x for x in 数据["表格"] if x["标题"] == "会计分录"), None)
        if not grid or not grid["行"] or "科目" not in grid["列"]:
            raise ValueError("未取得完整的会计分录")
        for key, col in (("借方合计", "本币借方"), ("贷方合计", "本币贷方")):
            if key not in fields or col not in grid["列"]:
                raise ValueError("未取得网页借贷合计或金额列")
            i = grid["列"].index(col)
            try:
                total = sum(Decimal(row[i] or "0") for row in grid["行"])
                if total != Decimal(fields[key]):
                    raise ValueError("分录金额与网页合计不符")
            except InvalidOperation:
                raise ValueError("分录金额无法核实") from None
    elif not 数据["表格"] and len(fields) < 2:
        raise ValueError("网页资料不足以生成单据副本")


样式 = """
*{box-sizing:border-box}body{margin:0;color:#1b3449;font:13px/1.55 'Microsoft YaHei',sans-serif}
header{border-top:5px solid #146964;display:flex;align-items:baseline;padding:13px 0 10px;gap:17px}
h1{margin:0;font-size:24px}strong{font-size:17px;color:#166763}header span{margin-left:auto;font-size:12px;color:#94601d}
section{display:grid;grid-template-columns:repeat(3,1fr);border-top:1px solid #c5d6db;margin-bottom:15px}
section div{display:flex;align-items:baseline;padding:7px 8px 7px 0;border-bottom:1px solid #dce6e9;break-inside:avoid}
label{flex:none;width:90px;color:#536f80;font-size:12px}b{font-weight:500;overflow-wrap:anywhere;white-space:pre-wrap}
h2{font-size:15px;background:#e6f2f1;border-left:4px solid #146964;padding:5px 10px;margin:14px 0 0;break-after:avoid}
small{font-size:11px;font-weight:400;margin-left:14px}table{border-collapse:collapse;width:100%;table-layout:fixed;font-size:12px}
thead{display:table-header-group}tr{break-inside:avoid}td,th{border:1px solid #d7e2e6;text-align:left;padding:6px 5px;overflow-wrap:anywhere;white-space:pre-wrap}
th{background:#f1f5f7;font-size:11px}th:first-child,td:first-child{width:37px;text-align:center;color:#617b85}
tr:nth-child(even){background:#f9fbfb}.num{text-align:right;font-variant-numeric:tabular-nums}
aside{margin-top:12px;color:#81521a;font-size:11px}footer{margin-top:18px;border-top:1px solid #aec6c9;padding-top:7px;color:#536f80;font-size:11px}
"""


def 生成网页(单, 数据):
    核对(单, 数据)
    标题 = escape(单["类型"])
    编号 = escape(单["单号"])
    out = ['<!doctype html><html lang="zh-CN"><meta charset="UTF-8">',
           '<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'">',
           f'<style>{样式}</style><body><header><h1>{标题}</h1><strong>{编号}</strong>',
           '<span>网页副本　·　主要字段重排</span></header><section>']
    for k, v in 数据["字段"]:
        宽 = 3 if len(v) > 26 or k in ("事由或摘要", "凭证说明", "备注", "合同名称") else 1
        out.append(f'<div style="grid-column:span {宽}"><label>{escape(k)}</label><b>{显示(k,v)}</b></div>')
    out.append('</section>')
    for grid in 数据["表格"]:
        行, 列 = grid["行"], grid["列"]
        if not 行 or not 列 or any(len(row) != len(列) for row in 行):
            raise ValueError("表格行列数不符")
        out.append(f'<h2>{escape(grid["标题"])}<small>共 {len(行)} 行</small></h2>')
        权重 = [2.6 if x in ("摘要","科目","核算维度","发票号码","商品名称","业务单号","付款单号","核心单号") else
                1.45 if x in ("本币借方","本币贷方","原币金额","开票日期") else 1 for x in 列]
        out.append('<table><colgroup><col style="width:37px">' +
                   ''.join(f'<col style="width:{96*w/sum(权重):.3f}%">' for w in 权重) +
                   '</colgroup><thead><tr><th>序号</th>' +
                   ''.join(f'<th>{escape(k)}</th>' for k in 列) + '</tr></thead><tbody>')
        for i, row in enumerate(行, 1):
            out.append(f'<tr><td>{i}</td>')
            for k, v in zip(列, row):
                cls = "num" if re.fullmatch(r"-?\d+\.\d+", v) else ""
                out.append(f'<td class="{cls}">{显示(k,v)}</td>')
            out.append('</tr>')
        out.append('</tbody></table>')
    if 数据["缺项"]:
        out.append('<aside>以下明细未能完整展示　' + escape("、".join(数据["缺项"])) + '</aside>')
    out.append('<footer>取自星瀚当前单据的可读业务字段。此页经本地浏览器重新排版，未取得系统原版打印件，签章与完整内容以系统为准。</footer></body></html>')
    return ''.join(out)


def 核验副本文字(单, 数据, 文件):
    """按页核对单号和标识，再核对来自本次表单的非空字段及表格内容。"""
    from io import BytesIO
    from html import unescape
    from pypdf import PdfReader
    def 紧凑(v):
        return "".join(v.split())
    pages = [紧凑(p.extract_text()) for p in PdfReader(BytesIO(文件)).pages]
    if not pages or not all("网页副本" in t and 紧凑(单["单号"]) in t for t in pages):
        raise ValueError("页脚或单号不符")
    def 值(k,v):
        return 紧凑(unescape(显示(k,v)))
    # 只比较本表正文。去掉每页重复的页脚、表头，避免其他表或重复值顶替缺行。
    text="".join(t.split("星瀚/网页副本",1)[0] for t in pages)
    grids=数据["表格"]
    starts=[]
    for g in grids:
        title=紧凑(g["标题"])+"共"+str(len(g["行"]))+"行"
        i=text.find(title,starts[-1]+1 if starts else 0)
        if i<0:
            raise ValueError("表格内容未完整显示，缺少标题或行数")
        starts.append(i)
    starts.append(len(text))
    header=text[:starts[0]]
    pos=0
    for k,v in 数据["字段"]:
        field=紧凑(k)+值(k,v)
        pos=header.find(field,pos)
        if pos<0:
            raise ValueError("单据字段未完整显示")
        pos+=len(field)
    for g,start,end in zip(grids,starts,starts[1:]):
        head="序号"+"".join(map(紧凑,g["列"]))
        part=text[start:end].replace(head,"")
        rows="".join(str(i)+"".join(值(k,v) for k,v in zip(g["列"],row))
                     for i,row in enumerate(g["行"],1))
        if not part.startswith(紧凑(g["标题"])+"共"+str(len(g["行"]))+"行"+rows):
            raise ValueError("表格内容未完整显示，行序或字段不符")


def 打印网页(环境, 单, 数据):
    内容 = 生成网页(单, 数据)
    try:
        from playwright.sync_api import sync_playwright
        if not hasattr(环境, "打印页"):
            p = 环境.enter_context(sync_playwright())
            browser = p.chromium.launch(channel="msedge", headless=True, timeout=16000)
            环境.callback(browser.close)
            环境.打印页 = browser.new_page(offline=True, java_script_enabled=False)
        page = 环境.打印页
        page.set_content(内容, timeout=10000)
        标识 = escape(数据.get("凭证标识", "") + "　　" + 单["类型"] + "  " + 单["单号"])
        页脚 = ('<div style="width:100%;margin:0 12mm;font:10px Microsoft YaHei;color:#526c7c;display:flex;justify-content:space-between">'
              f'<span>星瀚　/　网页副本　　{标识}</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')
        文件 = page.pdf(format="A4", landscape=True, print_background=True, display_header_footer=True,
                        header_template="<span></span>", footer_template=页脚,
                        margin=dict(top="10mm", bottom="15mm", left="12mm", right="12mm"))
        核验副本文字(单, 数据, 文件)
        return 文件
    except ValueError:
        raise
    except Exception as e:
        raise ValueError("后台浏览器未能生成副本（" + type(e).__name__ + "）") from None

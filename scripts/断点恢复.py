from zipfile import ZipFile
from hashlib import sha256
import json
from 凭证进度 import 文件有效,原件库
from 附件转换 import 页数
from 关联附件 import 账


def 恢复动作(原件有效,归档有效):
    return "补取" if not 原件有效 else "跳过" if 归档有效 else "仅整理"


def 核验归档(库):
    r=库.上次
    if not r.get("成果") or r.get("合并状态")!="完整" or not r.get("阅读件"):
        return False
    try:
        for name,h in r["成果"].items():
            p=库.根/name
            if not p.resolve().is_relative_to(库.根) or not 文件有效(p,h):
                return False
        if r["阅读件"] not in r["成果"] or r["原件包"] not in r["成果"]:
            return False
        if 页数((库.根/r["阅读件"]).read_bytes())!=r["页数"]:
            return False
        with ZipFile(库.根/r["原件包"]) as z:
            return sorted(sha256(z.read(x)).hexdigest() for x in z.infolist())==sorted(库.文件)
    except Exception:
        return False


def 固定标识(x):
    # 新记录使用确定的原因分类。兼容旧进度时才读取原版文案。
    if "固定标识" in x:
        return x["固定标识"]
    return {
        "金蝶提示当前凭证没有可调阅的归档":"无归档",
        "没有返回可核实的审批记录":"无审批记录",
        "系统明确提示当前账号无打印权限，已附网页副本（主要字段）":"无打印权限",
        "未核实该表单的打印预览入口，已附网页副本（主要字段）":"无预览入口"
    }.get(x.get("原因",""),"")


def 固定缺口(库):
    """只有已知稳定的缺口允许复用，超时、少票、漏页和旧版缺副本继续补取。"""
    r=库.上次
    info=r.get("明细",{})
    if r.get("下载状态")!="待核实" or info.get("缺口") or not info.get("凭证"):
        return False
    if any(r.get("分类",{}).get(k) not in ("已取得","明确不存在") for k in ("附件","发票")):
        return False
    网页={tuple(a["附件组"]["网页副本"]) for f in 库.文件.values() for a in f["来源组"]
        if a["类别"] in ("凭证","单据") and (a.get("附件组") or {}).get("网页副本")}
    单组=[info["凭证"],*info.get("源单组",[])]
    分项=info.get("分项",[])
    if len([x for x in 分项 if x["类别"] in ("凭证","单据")])!=len(单组):
        return False
    for x in 分项:
        if x["状态"] in ("已取得","明确不存在"):
            continue
        if x["状态"]!="待核实":
            return False
        标识=固定标识(x)
        if x["类别"]=="回单" and 标识=="无归档":
            continue
        if x["类别"]=="审批" and 标识=="无审批记录":
            continue
        if x["类别"] in ("凭证","单据") and 标识 in ("无打印权限","无预览入口"):
            关联=[d for d in 单组 if d["类型"]+"_"+d["单号"]==x["来源"]]
            if 关联 and all((d["表单"],d["主键"],d["单号"]) in 网页 for d in 关联):
                continue
        return False
    return bool(分项)


def 本地核验(库):
    """只读核验，不调用浏览器，不恢复文件，不产生批次、清单或成果。"""
    if 库.警告 or 库.损坏 or not 库.文件 or 库.上次.get("范围")!=库.任务:
        return "本地进度或原件需核对"
    if not 核验归档(库):
        return "需重新整理"
    if 库.上次.get("下载状态") in ("已下载完整","无关联资料"):
        return "校验通过"
    return "校验通过，保留待核实项" if 固定缺口(库) else "有缺项需补取"


def 恢复(库,离线,补查=False):
    r=库.上次
    if r and r["范围"]!=库.任务:
        raise 账.批次中断("任务日期、账簿命名或状态发生变化，不能直接沿用旧进度")
    库.从包恢复()
    if 库.警告 or (库.文件 and not 库.来源):
        if 离线:
            return "缺失"
        return "补取"
    if 补查 and not 离线:
        return "补取"
    可用=not 库.损坏 and bool(库.文件) and (r.get("下载状态") in ("无关联资料","已下载完整") or 固定缺口(库))
    if 离线 and not 可用:
        if 库.损坏 or not 库.文件:
            return "缺失"
        return "跳过" if 核验归档(库) else "仅整理"
    return 恢复动作(可用,可用 and 核验归档(库))


def 读取批次(a):
    from pathlib import Path
    root=a.输出目录
    tasks=从进度读取(root,a.入口)
    p=max((root/".星瀚进度").glob("批次*.json"),default=None)
    if not p:
        if not a.仅核验:
            raise ValueError("缺少原批次范围，请提供原清单或明确任务")
        return tasks,None
    b=json.loads(p.read_text(encoding="utf8"))
    if getattr(a,"续跑",False):
        a.补查凭证=b.get("补查凭证")
        a.补查行=b.get("补查行")
    rows=b.get("行映射")
    if not rows:
        return tasks,None
    if {tuple(账.凭证身份(a.入口,x)) for x in rows.values()}!={tuple(账.凭证身份(a.入口,t)) for t in tasks}:
        raise ValueError("历史清单行与凭证范围不一致")
    if not a.仅核验:
        f=Path(b.get("原清单",""))
        if f.suffix.lower() not in (".xlsx",".xlsm") or not f.is_file() or not 文件有效(f,b.get("原清单摘要")):
            raise ValueError("旧版未记录原清单、原文件已移动或发生变化，请直接指定原抽凭清单")
        a.抽凭清单=f
        a.原清单摘要=b["原清单摘要"]
    return tasks,rows


def 从进度读取(root,入口):
    tasks=[]
    manifests=sorted((root/".星瀚进度").glob("批次*.json"),reverse=True)
    if manifests:
        b=json.loads(manifests[0].read_text(encoding="utf8"))
        if b["入口"]!=入口:
            raise ValueError("批次业务入口不匹配")
        return [账.校验任务(t) for t in b["任务"]]
    for folder in sorted((root/".星瀚进度").glob("*")):
        p=next(folder.glob("*.json"),None)
        if not p:
            continue
        e=json.loads(p.read_text(encoding="utf8"))
        t=账.校验任务(e["范围"])
        if e["身份"]!=账.凭证身份(入口,t) or t.get("附件")!="关联附件" or 原件库(root,t,入口).目录!=folder.resolve():
            raise ValueError("发现不同来源或无法核对的历史任务")
        tasks.append(t)
    return tasks

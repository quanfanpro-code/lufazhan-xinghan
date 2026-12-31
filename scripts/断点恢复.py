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


def 恢复(库,离线):
    r=库.上次
    if r and r["范围"]!=库.任务:
        raise 账.批次中断("任务日期、账簿命名或状态发生变化，不能直接沿用旧进度")
    库.从包恢复()
    if 库.警告 or (库.文件 and not 库.来源):
        if 离线:
            return "缺失"
        return "补取"
    可用=not 库.损坏 and bool(库.文件) and r.get("下载状态") in ("无关联资料","已下载完整")
    if 离线 and not 可用:
        if 库.损坏 or not 库.文件:
            return "缺失"
        return "跳过" if 核验归档(库) else "仅整理"
    return 恢复动作(可用,可用 and 核验归档(库))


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

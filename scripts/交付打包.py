"""只收录本次凭证登记并核验的文件，保持清单相对链接有效。"""
from hashlib import sha256
from pathlib import Path, PurePosixPath
from zipfile import ZipFile, ZIP_DEFLATED
import json
from 凭证进度 import 原件库,文件有效
from 关联附件 import 账
from 归档凭证附件 import 新路径
from 星瀚抽凭清单 import 需要清单,回填抽凭清单


def 核对交付包(文件):
    with ZipFile(文件) as z:
        hashes=json.loads(z.read("文件校验.json"))
        if not hashes or set(z.namelist())!=set(hashes)|{"文件校验.json"} or len(z.namelist())!=len(hashes)+1:
            raise ValueError("交付包文件集合不符")
        for name,h in hashes.items():
            p=PurePosixPath(name)
            if p.is_absolute() or any(k.startswith(".") for k in p.parts) or ":" in name or chr(92) in name:
                raise ValueError("交付包目录异常")
            if sha256(z.read(name)).hexdigest()!=h:
                raise ValueError("交付包有缺失或变动")
    return len(hashes)


def 打包(a,任务,映射):
    root=a.输出目录.resolve()
    登记={}
    结果={}
    摘要=[]
    for key,t in 任务.items():
        库=原件库(root,t,a.入口)
        r=库.上次
        目录=账.凭证归档目录(root,t)
        if 库.警告 or 库.损坏 or not 库.文件 or r.get("范围")!=t or not r.get("成果"):
            raise ValueError(t["凭证号"]+" 缺少可核验成果，请先检查本地进度")
        if r.get("目录")!=目录.relative_to(root).as_posix() or any(x.startswith(".") for x in 目录.relative_to(root).parts):
            raise ValueError("凭证目录与本次任务不符")
        允许=set()
        for k in ("阅读件","原件包"):
            if r.get(k):
                允许.add(r[k])
        包内=set()
        if r.get("原件包"):
            p=root/r["原件包"]
            if p.resolve().parent!=目录 or not 文件有效(p,r["成果"].get(r["原件包"])):
                raise ValueError("原件包未通过核对")
            with ZipFile(p) as z:
                for member in z.infolist():
                    h=sha256(z.read(member)).hexdigest()
                    if h not in 库.文件 or h in 包内 or member.filename!=r["对应"].get(h):
                        raise ValueError("原件包与登记不符")
                    包内.add(h)
        for h in set(库.文件)-包内:
            rel=(目录/r["对应"][h]).relative_to(root).as_posix()
            if r["成果"].get(rel)!=h:
                raise ValueError("缺少未合并的原件")
            允许.add(rel)
        if 允许!=set(r["成果"]):
            raise ValueError("成果与登记文件集合不符")
        for name,h in r["成果"].items():
            p=root/name
            if p.resolve().parent!=目录 or 目录.resolve()!=目录 or not 文件有效(p,h) or name in 登记:
                raise ValueError("成果已变化、重名或超出本张凭证目录")
            登记[name]=(p,h)
        结果[key]=r
        摘要.append("　".join([*key[1:],r["下载状态"],"合并"+r["合并状态"],str(len(库.文件))+"份文件"]))
    if 需要清单(a.抽凭清单,len(任务)):
        if a.抽凭清单 and not 文件有效(a.抽凭清单,a.原清单摘要):
            raise ValueError("原清单已经发生变化")
        p=回填抽凭清单(a.抽凭清单,映射,root,入口=a.入口,结果=结果)
        登记[p.name]=(p,sha256(p.read_bytes()).hexdigest())
    target=新路径(root/"抽凭资料交付.zip")
    hashes={}
    with ZipFile(target,"x",compression=ZIP_DEFLATED,compresslevel=2) as z:
        for name,(p,h) in 登记.items():
            z.write(p,name)
            hashes[name]=h
        text=("请整体解压，再打开下载清单或各凭证的合并阅读件。网页副本仅供查阅。\n"+"\n".join(摘要)).encode("utf-8-sig")
        z.writestr("交付说明.txt",text)
        hashes["交付说明.txt"]=sha256(text).hexdigest()
        z.writestr("文件校验.json",json.dumps(hashes,ensure_ascii=False,indent=2))
    核对交付包(target)
    return target

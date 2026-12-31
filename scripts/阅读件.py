"""为归档副本制作目录、书签和未合并说明。"""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from itertools import accumulate
from pypdf import PdfReader,PdfWriter
from pypdf.annotations import Link
from reportlab.pdfgen.canvas import Canvas
from 附件转换 import 转阅读版,页数,字体,折行
from 展开压缩 import 展开附件


def 正文起页(页数,目录页数):
    return [目录页数+1+n for n in list(accumulate(页数,initial=0))[:-1]]


def 合成(材料,异常,标题):
    行=[]
    for i,(名,内容) in enumerate(材料):
        for j,句 in enumerate(折行(名,432)):
            行.append((句,i if not j else None,False))
    for 问题 in 异常:
        行.extend((x,None,True) for x in 折行("说明  "+问题,500))
    n=max(1,(len(行)+34)//35)
    counts=[页数(b) for _,b in 材料]
    位置=正文起页(counts,n)
    流=BytesIO()
    c=Canvas(流,pagesize=(595,842),invariant=True)
    链接=[]
    for p in range(n):
        c.setFillColorRGB(.05,.21,.35)
        c.setFont(字体(),17)
        c.drawString(40,790,"凭证资料目录")
        c.setFont(字体(),9)
        c.drawRightString(550,790,f"{p+1} / {n}")
        c.drawString(40,764,标题[:49])
        c.setFont(字体(),10)
        for j,(句,i,警示) in enumerate(行[p*35:(p+1)*35]):
            y=733-j*19
            c.setFillColorRGB(*((.62,.18,.05) if 警示 else (.03,.31,.53)))
            c.drawString(40,y,句)
            if i is not None:
                c.drawRightString(550,y,str(位置[i]))
                链接.append((p,(36,y-4,554,y+12),位置[i]-1))
        c.showPage()
    c.save()
    w=PdfWriter()
    w.append(PdfReader(BytesIO(流.getvalue())),import_outline=False)
    w.add_outline_item(title="目录",page_number=0)
    for i,(名,b) in enumerate(材料):
        w.append(PdfReader(BytesIO(b)),import_outline=False)
        w.add_outline_item(title=名,page_number=位置[i]-1)
    for p,rect,k in 链接:
        w.add_annotation(p,Link(rect=rect,target_page_index=k))
    out=BytesIO()
    w.write(out)
    b=out.getvalue()
    doc=PdfReader(BytesIO(b))
    if 页数(b)!=n+sum(counts) or [doc.get_destination_page_number(x) for x in doc.outline]!=[0]+[i-1 for i in 位置]:
        raise ValueError("阅读件页数或书签不正确")
    targets=[int(x.get_object()["/Dest"][0]) if isinstance(x.get_object()["/Dest"][0],int)
             else doc.get_page_number(x.get_object()["/Dest"][0].get_object())
             for page in list(doc.pages)[:n] for x in page.get("/Annots",[])]
    if targets!=[i-1 for i in 位置]:
        raise ValueError("阅读件链接校验失败")
    return b


def 生成阅读件(资料,目标,标题="",工作=None,说明=()):
    材料,异常,覆盖=[],[],[]
    出现=set()
    for 项 in 资料:
        b=项["内容"]
        名=项["原名"]
        if sha256(b).hexdigest()!=项["摘要"]:
            raise ValueError("原件摘要不一致")
        成员,问题=展开附件(名,b,工作)
        for 文件,数据 in 成员:
            h=sha256(数据).digest()
            if h in 出现:
                continue
            pdf,原因=转阅读版(文件,数据,工作)
            if not pdf:
                问题.append(文件+" "+原因)
            else:
                出现.add(h)
                材料.append((项["类别"]+"  "+项["来源"]+"  "+文件,pdf))
        if 成员 and not 问题:
            覆盖.append(项["摘要"])
        异常.extend("未合并  "+m for m in 问题)
    result=dict(页数=0,覆盖=覆盖,未合并=异常,合并状态="未合并")
    if 材料:
        文件=合成(材料,[*异常,*说明],标题)
        with 目标.open("xb") as f:
            f.write(文件)
        if 目标.read_bytes()!=文件:
            raise OSError("阅读件落盘校验失败")
        result.update(页数=页数(文件),合并状态="不完整" if 异常 else "完整")
    return result

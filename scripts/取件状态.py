类别组=("凭证","单据","附件","发票","回单","审批")


def 汇总下载(分项,明确无关联=False):
    if "未下载完整" in 分项:
        return "未下载完整"
    if not 分项 or set(分项)-{"已取得","明确不存在"}:
        return "待核实"
    return "无关联资料" if 明确无关联 else "已下载完整"


def 统计(信息):
    分项=信息["分项"]
    说明=list(信息["缺口"])
    结果={}
    for 类别 in 类别组:
        状态=[x["状态"] for x in 分项 if x["类别"]==类别]
        if not 状态 and 类别=="单据" and not 信息["源单组"] and not 说明:
            状态=["明确不存在"]
        结果[类别]=next((k for k in ("未下载完整","待核实","已取得","明确不存在") if k in 状态),"待核实")
    if 说明 and 结果["单据"]!="未下载完整":
        结果["单据"]="待核实"
    if any("未核实源单" in reason or "明细未齐" in reason for reason in 说明):
        结果["单据"]="未下载完整"
    关联不明=any("取件失败" not in reason for reason in 说明)
    if 关联不明 and 结果["附件"]!="未下载完整":
        结果["附件"]="待核实"
    def 计数(n,未知):
        return n if not 未知 else ("至少"+str(n) if n else "待核实")
    单组=[信息["凭证"],*信息["源单组"]]
    应取={no for d in 单组 for no in d.get("发票号码",[])}
    实收={no for x in 分项 if x["类别"]=="发票" for no in x.get("实收票号",[])}
    if 应取-实收:
        结果["发票"]="未下载完整"
        说明.append(f"单据列有 {len(应取-实收)} 张发票尚未匹配到原件")
    if any(d.get("发票待核实") or d.get("发票附件待核实") for d in 单组):
        if 结果["发票"]!="未下载完整":
            结果["发票"]="待核实"
        说明.append("单据发票明细或独立附件仍需核实")
    说明.extend(" ".join((x.get("来源",""),x["类别"],x["原因"])).strip() for x in 分项 if x.get("原因"))
    无关联=all(结果[k]=="明确不存在" for k in ("单据","附件","发票","回单"))
    return dict(分类=结果,下载状态=汇总下载(list(结果.values()),无关联),
                关联单数=计数(len(信息["源单组"]),关联不明),
                附件数=计数(sum(len(x["附件"]) for x in [信息["凭证"],*信息["源单组"]]),关联不明 or 结果["附件"]=="待核实"),
                异常=list(dict.fromkeys(说明)),明细=信息)

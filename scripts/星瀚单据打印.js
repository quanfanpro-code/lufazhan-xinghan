async function (动作,{批号,索引,单号,站点}) {
    const s=window.__集团星瀚取件, doc=s?.items[索引];
    if(location.origin+"/ierp/"!==站点||!doc||s.批号!==批号||doc.info.单号!==单号)
        return {错误:"单据已切换"};
    const {z,a}=doc;
    if(动作==="网页副本"){
        // 仅取已验证单据的指定业务字段，不传递表单配置和下载地址。
        const {q,info}=doc;
        if(!q || String(q.billno??q.number)!==单号 || z.formId!==info.表单 || !info.主键)
            return {错误:"网页单据身份不符"};
        const header=`org 组织 company 公司 booktype 账簿 period 会计期间 vouchertype 凭证字 bizdate 业务日期 bookeddate 记账日期
            bookdate 记账日期 transdate 交易日期 applydate 申请日期 paydate 付款日期 receivedate 收票日期
            applyorg 申请组织 payorg 付款组织 settleorg 结算组织 costcompany 费用承担公司 costdept 费用承担部门
            applier 申请人 payeename 收款人 payee 收款方 payername 付款人 oppunit 对方单位 asstact 往来单位
            asstactname 往来单位名称 buyername 购买方 sellername 销售方 invoiceno 发票号码 sourcebillnumber 来源单号 sourcebillno 来源单号
            description 事由或摘要 vdescription 凭证说明 remark 备注 newapplycause 申请事由
            currency 币别 localcur 本位币 paycurrency 付款币别 settletype 结算方式 exchangerate 汇率
            debitamount 借方金额 creditamount 贷方金额 localamount 本位币金额 amount 金额 applyamount 申请金额 approvalamount 审批金额
            reimburseamount 报销金额 approveamount 核准金额 actpayamt 实付金额 actrecamt 实收金额 debitlocamount 借方合计 creditlocamount 贷方合计 payamount 付款金额 payeeamount 收款金额 localamt 本位币金额
            fxyz_contractno 合同编号 fxyz_contractname 合同名称 fxyz_honour_date 履约日期 fxyz_end_date 结束日期
            fxyz_currency 合同币别 fxyz_totalamount 总金额 fxyz_taxamount 税额
            creator 制单人 auditor 审核人 auditdate 审核日期 poster 过账人`;
        const groups={
            entries:"会计分录 edescription 摘要 account 科目 assgrp 核算维度 descflexes 辅助信息 measureunit 单位 quantity 数量 price 单价 currency 币别 oriamount 原币金额 localrate 汇率 debitlocal 本币借方 creditlocal 本币贷方",
            tripentry:"行程 startdate 开始日期 enddate 结束日期 tripday 天数 traveler 出差人 travelers 同行人员 tripamount 金额",
            entryentity:"费用明细 travelexpenseitem 差旅项目 expenseitem 费用项目 travelhappendate 发生日期 entrycurrency 币别 entryamount 金额 taxamount 税额 comment 说明",
            expenseentryentity:"费用明细 entrycostcompany 费用承担公司 expenseitem 费用项目 happendate 发生日期 expenseamount 费用金额 taxamount 税额 remark 备注",
            jcy_jsmxentry:"酒水明细 jcy_jsdata 酒水 jcy_ggxh 规格型号 jcy_jssl1 数量 jcy_jldw 单位 jcy_jsamount 金额",
            invoiceentry:"发票信息 invoiceno 发票号码 invoicedate 开票日期 invoicegoodsname 商品名称 totalamount 价税合计 taxamount_invoice 税额",
            invoiceitementry:"发票项目 invoiceno_item 发票号码 goodsname 商品名称 specmodel 规格型号 num 数量 unit 单位 unitprice 单价 excludeamount 不含税金额 totalamount_item 价税合计",
            clearloanentry:"借款核销 loanbillno 借款单号 loanbizdate 日期 loanclearamount 核销金额 loandescription 说明",
            accountentry:"收付款信息 paymode 付款方式 payername 名称 accountcurrency 币别 accpayedamount 已付金额 orireceiveamount 收款原币金额",
            caspayentry:"付款记录 targetbillno 付款单号 targetpaydate 付款日期 targetcurrency 币别 targetpayamt 金额",
            recedbillentry:"收付关联 e_recedbillnumber 业务单号 e_amount 金额",
            cas_transferapply_entry:"调拨明细 e_payorg 付款组织 e_payee 收款方 e_paybillno 付款单号 e_fundflowitem 现金流量项目 e_remark 备注",
            fxyz_bdw:"合同标的 fxyz_itemname 项目 fxyz_materielname 物料名称 fxyz_modelnum 规格型号 fxyz_unit 单位 fxyz_qty 数量 fxyz_price 价格 fxyz_applyamount 金额 fxyz_rowremarks 备注"
        };
        groups.entry=groups.detailentry="业务明细 e_oppunit 对方单位 e_fundflowitem 现金流量项目 e_corebillno 核心单号 corebillno 核心单号 e_srcbillno 来源单号 e_material 物料 materialname 物料名称 e_quantity 数量 quantity 数量 e_price 单价 price 单价 e_amount 金额 e_actamt 实际金额 e_applyamount 申请金额 e_tax 税额 e_pricetaxtotal 价税合计 e_remark 备注";
        const pairs=t=>Array.from(t.matchAll(/(\w+)\s+(\S+)/gu),m=>[m[1],m[2]]);
        const hidden=new Set();
        for(const x of a.filter(x=>x.a==="setVisible").flatMap(x=>x.p)){
            for(const k of x.keys??[x.k])if(x.visible===false||x.v===false)hidden.add(k);else if(x.visible===true)hidden.delete(k);
        }
        const text=x=>{
            if(Array.isArray(x)){
                if(x[0]?.alias)return x.map(v=>v.alias).filter(Boolean).join("，");
                if(Array.isArray(x[0]))return x.map(text).join("，");
                x=x[1];
            }
            if(typeof x==="object"&&x)x=x.name??x.text;
            return ["string","number"].includes(typeof x)?String(x).trim():"";
        };
        const fields=pairs(header).filter(([k])=>!hidden.has(k)).map(([k,n])=>[n,text(q[k])]).filter(x=>x[1]);
        const tables=[],missing=[];
        for(const [k,conf]of Object.entries(groups)){
            const g=q[k];
            if(!Array.isArray(g?.rows)||!g.datacount||hidden.has(k))continue;
            const title=conf.split(" ")[0],ix=g.dataindex||{},total=Number(g.datacount);
            const cols=pairs(conf).filter(([col])=>Number.isInteger(ix[col])&&!hidden.has(col));
            if(!cols.length){missing.push(title);continue}
            let rows=g.rows.slice();
            for(let page=2;page<=Number(g.pagecount)&&rows.length<total;page++){
                let next=doc.发票页?.[page];
                if(k!=="invoiceentry"||!next){
                    const acts=await s.call(z,k,"setPageIndex",[page]);
                    const hit=acts.filter(x=>x.a==="u").flatMap(x=>x.p).filter(x=>x.k===k);
                    next=hit.length===1?(hit[0].data??hit[0].v):null;
                }
                if(!Array.isArray(next?.rows)||!next.rows.length||Number(next.pageindex)!==page||Number(next.datacount)!==total||
                    cols.some(([c])=>next.dataindex?.[c]!==ix[c]))break;
                rows.push(...next.rows);
            }
            if(rows.length!==total||Number(g.pageindex||1)!==1||
                (Number.isInteger(ix.id)&&rows.every(r=>r[ix.id])&&new Set(rows.map(r=>String(r[ix.id]))).size!==total)){
                missing.push(title+"页数或行数未核实");continue;
            }
            const used=cols.filter(([col])=>rows.some(r=>text(r[ix[col]])));
            if(!used.length){missing.push(title);continue}
            tables.push({标题:title,列:used.map(x=>x[1]),行:rows.map(r=>used.map(([col])=>{
                const v=r[ix[col]];
                if(col==="account"&&Array.isArray(v))return [v[0],v[1]].filter(Boolean).join(" ");
                return text(v);
            }))});
        }
        const unmapped=Object.keys(q).filter(k=>!hidden.has(k)&&!Object.hasOwn(groups,k)&&
            k!=="billlistap"&&Array.isArray(q[k]?.rows)&&q[k].rows.length&&Number(q[k].datacount)>0);
        if(unmapped.length)missing.push("另有"+unmapped.length+"个明细区未映射");
        if(window.__集团星瀚取件!==s||s.items[索引]!==doc)return {错误:"网页取件会话已改变"};
        const v=s.V.q;
        const 凭证标识=[text(v.org),text(v.period),text(v.vouchertype)+v.billno+"号"].join("　");
        return {主键:info.主键,单号,表单:z.formId,字段:fields,表格:tables,缺项:missing,凭证标识};
    }
    if(动作==="审批"){
        const groups=a.filter(x=>x.a==="SHOW_APPROVALRECORD").flatMap(x=>x.p.map(v=>v.approvalRecordItems));
        if(!groups.length||groups.some(g=>!Array.isArray(g)))return {节点:null};
        const nodes=[];
        for(const group of groups.flat()){
            if(!Array.isArray(group.children))return {节点:null};
            for(const x of group.children)nodes.push({
                编号:x.taskId?String(x.taskId):String(x.activityId||"节点")+"_"+nodes.length,
                节点:x.activityName||group.activityName||"",人员:x.assignee||"",
                时间:x.time||"",结果:x.result||"",意见:x.message||""
            });
        }
        return {节点:nodes};
    }
    if(动作!=="预览")return {错误:"未知动作"};
    try{
        // 仅使用本站已核对的预览操作，绝不调用打印机或打印设置。
        const tools=new Map([["gl_voucher","tbsave"],["er_publicreimbursebill","tbmain"]]);
        let bar=tools.get(z.formId),key="bar_print";
        if(!bar){
            function visit(m,parent){
                if(!m||typeof m!=="object")return;
                if(parent?.type==="toolbar"&&m.opk==="printpreview"&&m.id){bar=parent.id;key=m.id}
                for(const v of Object.values(m))visit(v,Array.isArray(m)?parent:m);
            }
            for(const f of window.store.getState().get("forms").values())
                if(f.getIn(["config","formId"])===z.formId)visit(f.get("meta")?.toJS());
        }
        if(!bar)return {原因:"未核实该表单的打印预览入口",标识:"无预览入口"};
        let acts=await s.call(z,bar,"itemClick",[key,"printpreview"]);
        if(acts.some(x=>x.a==="ShowNotificationMsg"&&x.p?.some(v=>/无.{0,60}打印.{0,5}权限/.test(v.content))))
            return {原因:"系统明确提示当前账号无打印权限",标识:"无打印权限"};
        const sub=acts.filter(x=>x.a==="showForm").map(x=>x.p[0]).filter(x=>x.formId==="bos_printpreview"&&x.parentPageId===z.pageId);
        if(sub.length!==1||!sub[0].pageId)return {原因:"没有唯一匹配当前单据的预览表单"};
        acts=await s.call(sub[0],"","loadData",[],[]);
        const urls=new Set(),covered=[];
        let conflict=false,coverage=false;
        function find(x){
            if(!x||typeof x!=="object")return;
            if(x.billPkId!=null&&String(x.billPkId)!==doc.info.主键)conflict=true;
            for(const [k,v] of Object.entries(x)){
                if(typeof v==="string"&&/^(?:pdfurl|previewpdfurl)$/i.test(k))urls.add(v);
                if(k==="approvalRecordItems"&&Array.isArray(v)){
                    coverage=true;
                    for(const g of v)for(const n of g.children||[])if(n.taskId)covered.push(String(n.taskId));
                }
                if(!/attachment/i.test(k))find(v);
            }
        }
        find(acts);
        if(conflict||urls.size!==1)return {原因:"预览没有返回唯一可验证的 PDF"};
        const u=new URL([...urls][0],location.href);
        if(u.origin!==location.origin||!u.pathname.startsWith("/ierp/")||u.pathname.includes("/attachment/")||u.username||u.password)return {原因:"未核实打印件地址"};
        const r=await fetch(u,{credentials:"same-origin",redirect:"error",signal:AbortSignal.timeout(45000)});
        if(!r.ok||window.__集团星瀚取件!==s)return {原因:"预览服务异常"};
        const b=await r.blob();
        if(await b.slice(0,5).text()!=="%PDF-")return {原因:"预览未取得 PDF"};
        s.当前=索引;s.blob=b;
        return {大小:b.size,已覆盖节点:coverage?covered:null};
    }catch{return {原因:"系统未提供可用的打印预览"}}
}

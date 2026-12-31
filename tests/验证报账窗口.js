// 只模拟业务接口。环境不提供任何网页元素或鼠标操作。
const assert = require("node:assert/strict");
const fs = require("node:fs");
const file = require("node:path").join(__dirname, "../scripts/星瀚关联附件.js");
const run = Function("return ("+fs.readFileSync(file, "utf8")+")")();
global.location=new URL("http://example.invalid/ierp/?formId=home_page");
const t={组织:"示例",账簿:"主账簿",期间:"2026年3期",凭证类型:"记",凭证号:"00005",起日:"2026-03-05",止日:"2026-03-05"};
const row={gl_voucher_id:"10",billno:t.凭证号,bookeddate:t.起日,period_name:t.期间,booktype_name:t.账簿,org_name:t.组织,vouchertype_name:"记",billstatus:"B",rk:0,entries_id:"20",org_id:"30"};
const list={pagecount:1,rows:[Object.values(row)],dataindex:Object.fromEntries(Object.keys(row).map((k,i)=>[k,i]))};
const show=(formId,parentPageId,pageId)=>[{a:"sendDynamicFormAction",p:[{actions:[{a:"showForm",p:[{formId,parentPageId,pageId,appId:"gl"}]}]}]}];
const update=obj=>[{a:"u",p:Object.entries(obj).map(([k,v])=>({k,v}))}];
const fid="er_publicreimbursebill";
let mode="",count=0,single=0;
const sdk={postApi:async(u,{pageId,params:[{methodName:m,key,args}]})=>{
    if(m==="addRowSelection"&&key==="billlistap"){
        assert.deepEqual(args,[[0],[["10","20","30","B","00005"]],"billno"]);
        return show("gl_voucher",pageId,"V");
    }
    if(m==="hyperLinkClick"&&key==="entryentity")return show(mode==="异名"?"cas_paybill_synonym":mode==="误配"?"other":"cash",pageId,"P");
    if(m==="selectTab")return show("gl_vchralt_form",pageId,"R");
    if(m==="hyperLinkClick"&&key==="entryentity2")return show(fid,pageId,"D"+args[1]);
    if(m==="setPageIndex"&&key==="invoiceentry"){
        assert.deepEqual(args,[2]);
        return update({invoiceentry:{pageindex:2,pagecount:2,datacount:2,dataindex:{invoiceno:0},rows:[[mode==="重页"?"101":"102"]]}});
    }
    assert.equal(m,"loadData");
    if(pageId==="V")return update({org:[1,t.组织],period:[1,t.期间],billno:t.凭证号,booktype:[1,t.账簿],vouchertype:[1,"记"],bookeddate:t.起日});
    if(pageId==="R")return update({entityid:mode==="异名"||mode==="误配"?"cas_paybill":"cash",billtype:"付款处理",entryentity:{rowcount:1,datacount:1,dataindex:{rk:0,billid:1,billno:2},rows:[[0,"p","P1"]]},entityid2:fid,billtype2:mode==="无源"?"其他":"对公报销单",entryentity2:{rowcount:2,datacount:mode==="少行"?3:2,dataindex:{rk:0,billid2:1,billno2:2},rows:[[0,"a","A"],[1,"b","B"]]}});
    if(pageId==="P")return update({billno:"P1",attachmentpanel:[],invoiceentry:{pageindex:1,pagecount:2,datacount:2,dataindex:{invoiceno:0},rows:[["101"]]}});
    let first=pageId==="D0";
    return update({billno:first?"A":"B",attachmentpanel:[{uid:"u",name:"测试.pdf",size:3,visible:mode==="无权"?"1011":"1111",status:"success",billPkId:mode==="串单"?"c":first?"a":"b",url:"http://example.invalid/ierp/attachment/download.do?x=1"}]});
}};
const rec={config:{billFormId:"gl_voucher",formId:"bos_list",appId:"gl",pageId:"L"},data:{billlistap:{value:list}}};
const im={getIn:path=>path.reduce((a,b)=>a?.[b],rec),get:k=>rec[k],toJS:()=>rec};
global.window={store:{getState:()=>({get:()=>new Map([["L",im]])})},"webpackJsonp_bos-platform":{push:([a,b,f])=>f({c:{a:{exports:sdk},b:{exports:{joinUrl:u=>u}}}})}};
global.fetch=async(u,o)=>{
    if(u==="http://example.invalid/ierp/attachment/download.do?x=1"){
        single++;
        return new Response(single===1?"ABC":"文件长度不符");
    }
    count++;assert.equal(u,"/ierp/attachment/downloadAll.do");assert.equal(o.method,"POST");assert.equal(JSON.parse(o.body.get("fileInfo")).length,1);return new Response("ABC")};
(async()=>{
    const read=(任务=t)=>run("读取",{任务,站点:"http://example.invalid/ierp/",批号:"T",现有:true});
    const result=await read();
    assert.deepEqual(result.源单组.map(x=>x.单号),["P1","A","B"]);
    assert.equal(count,0);
    assert.equal((await run("下载",{站点:"http://example.invalid/ierp/",批号:"T",索引:1})).单件,true);
    assert.equal(single,1);
    assert.equal(count,0);
    assert.equal((await run("下载",{站点:"http://example.invalid/ierp/",批号:"T",索引:1})).大小,3);
    assert.equal((await run("分片",{站点:"http://example.invalid/ierp/",批号:"T",索引:1,起点:0})).内容,"QUJD");
    assert.ok((await run("分片",{站点:"http://example.invalid/ierp/",批号:"T",索引:0,起点:0})).错误);
    assert.ok((await read({...t,组织:"错误"})).错误);
    assert.deepEqual(result.源单组[0].发票号码,["101","102"]);
    assert.equal(result.源单组[0].发票待核实,false);
    mode="重页";
    assert.equal((await read()).源单组[0].发票待核实,true);
    mode="异名";
    assert.equal((await read()).源单组[0].表单,"cas_paybill_synonym");
    for(mode of ["无权","少行","串单","误配"])assert.ok((await read()).缺口.length,mode);
    assert.equal(count,1);
    await run("释放",{站点:"http://example.invalid/ierp/",批号:"T"});
    console.log("关联源单接口校验通过");
})().catch(e=>{console.error(e);process.exitCode=1});

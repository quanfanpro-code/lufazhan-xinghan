const assert=require("node:assert/strict");
const script=require("node:fs").readFileSync(require("node:path").join(__dirname,"../scripts/星瀚后台取数.js"),"utf8");
const run=Function("return ("+script+")")();
global.location=new URL("http://example.invalid/ierp/index.html?formId=bos_list&billFormId=gl_voucher");
global.document={querySelectorAll:()=>[],querySelector:()=>null};
const task={组织:"示例",账簿:"主账簿",期间:"2026年3期",凭证类型:"记",凭证号:"00005",附件:"关联附件"};
const D={gl_voucher_id:0,org_name:1,booktype_name:2,period_name:3,vouchertype_name:4,billno:5,rk:6,billstatus:7};
const row=["1","示例","主账簿","2026年3期","记","00005",0,"C"];
global.window={__星瀚取数:{列:D,分段:new Map([[1,[row]],[2,[row]]])}};
const r=run({动作:"附件定位",任务:task,标识:"gl_voucher",类别:"列表"});
assert.equal(r.完成,true,JSON.stringify(r));
assert.equal(window.__星瀚取数.附件.跨页,true);
console.log("同一凭证跨页定位通过")

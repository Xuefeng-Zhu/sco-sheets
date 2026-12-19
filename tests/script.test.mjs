import test from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import fs from 'node:fs';

const read = n => JSON.parse(fs.readFileSync(new URL('./fixtures/'+n+'.json', import.meta.url)));
const base = read('base'), plan = read('20');
const context = vm.createContext({});
vm.runInContext(fs.readFileSync('apps-script/Code.gs','utf8'),context);
const batch = ['base','supplier_on_time','humidity_risk','list_issues','PART001','PART004','PART001-friday','PART004-friday'].map(read);
context.get_ = route => {
  if(route.startsWith('simulate_')) return plan;
  if(route.startsWith('next_lot')) return read(route.match(/PART\d+/)[0]+(route.endsWith('2026-12-11')?'-friday':''));
  return read(route);
};
const rows = base.blocked_orders.map((o,i)=>[o.id,o.ship_by,o.packs,0,i<12?'Ready':'Waiting']);
const capacity = plan.calls.map((c,i)=>[c.name,[8,18,12,10][i]]);
const advice = 'Extra call for 13 packs · Golden Oven Bakery   /   See capacity in row 34';
let banner = advice;
const sheet = {plan:{getRange:key=>({getDisplayValue:()=>banner,
  getValues:()=>key==='B36:C39'?capacity:[[20,135,129,11,33,13]]})},
  orders:{getRange:()=>({getValues:()=>rows})}};
test('two additional orders over priority, four gained and two displaced',()=>{
  const review=context.review_(sheet);
  assert.deepEqual([review.priority,review.gained,review.displaced,review.short],[127,4,2,13]);
  assert.deepEqual(Array.from(review.payload.unlocked),plan.unlocked.map(o=>o.id).sort());
});
test('read-only custom formulas',()=>{
  assert.equal(context.SCO_WHATIF('Candy Cane',20),129);
  assert.equal(context.SCO_SUPPLIER_ONTIME('Cocoa Ridge'),.67);
  assert.equal(context.SCO_NEXT_LOT('Gingerbread'),batch[5].lot.id);
  assert.equal(context.SCO_HUMIDITY(),.89);
  assert.throws(()=>context.SCO_WHATIF('Gingerbread',20));
  assert.throws(()=>context.SCO_SUPPLIER_ONTIME(''));
  for(const n of [null,'',false,-1,20.5,51]) assert.throws(()=>context.packs_(n));
});
test('strict expiry cutoff, supplier KPI and high-humidity issue join',()=>{
  const data=context.rows_(batch);
  assert.equal(data.calls[0][4],.67);
  assert.equal(data.orders.length,23);
  assert.deepEqual(Array.from(data.open,r=>r[0]),[0,0,1,1,1,0,0]);
  const bad=structuredClone(batch);
  bad[5].lot.expiry='2027-01-04';
  assert.throws(()=>context.rows_(bad));
  bad[5].lot=null;
  assert.equal(context.rows_(bad).picks[1][2],'No eligible lot');
});
test('reject duplicate orders and unsafe text from upstream',()=>{
  const bad=structuredClone(batch);
  bad[0].blocked_orders[1].id=bad[0].blocked_orders[0].id;
  assert.throws(()=>context.rows_(bad));
  const unsafe=structuredClone(batch);
  unsafe[1].suppliers[5].name='=1+1';
  assert.throws(()=>context.rows_(unsafe));
});
test('revalidate after dialog and never post on cancel or sheet-only approval',()=>{
  const calls=[];
  context.sheets_=()=>({...sheet,book:{toast(){}},log:{appendRow:r=>calls.push(r)}});
  context.locked_=fn=>fn();
  const ui={ButtonSet:{YES_NO:1},Button:{YES:1},alert:()=>0};
  context.SpreadsheetApp={getUi:()=>ui};
  context.approveInSheet();
  assert.equal(calls.length,0);
  ui.alert=()=>1;
  context.approveInSheet();
  assert.match(calls[0][5],/^Sheet only .*Golden Oven Bakery for 13/);
  ui.alert=()=>{rows[0][4]='Waiting';return 1};
  assert.throws(()=>context.approveInSheet(),/disagree/);
  assert.equal(calls.length,1);
  rows[0][4]='Ready';
});

test('Friday expiry excludes Jan 1, Monday excludes Jan 4, planner still uses Monday',()=>{
  const data=context.rows_(batch);
  assert.deepEqual(Array.from(data.picks,r=>r[0]),[10,50,10,93]);
  assert.equal(context.SCO_NEXT_LOT('PART004','Friday'),batch[7].lot.id);
  assert.equal(context.SCO_NEXT_LOT('PART004','Monday'),batch[5].lot.id);
  assert.throws(()=>context.SCO_NEXT_LOT('PART004','Sunday'));
  assert.throws(()=>context.lot_(batch[7],'PART004','Monday'));
  const bad=structuredClone(batch);
  bad[7].lot.expiry='2027-01-01';
  assert.throws(()=>context.rows_(bad));
  assert.equal(context.SCO_WHATIF('Candy Cane',20),129);
});

test('send matches B11 and uses the selected shipment. Refuse stale, split and changed plans',()=>{
  const posted=[], logged=[];
  const ui={ButtonSet:{YES_NO:1},Button:{YES:1},alert:()=>1};
  context.SpreadsheetApp={getUi:()=>ui};
  context.sheets_=()=>({...sheet,book:{toast(){}},log:{appendRow:r=>logged.push(r)}});
  context.locked_=fn=>fn();
  context.connection_=()=>({url:'https://demo.invalid/approve',token:'demo'});
  context.UrlFetchApp={fetch:(url,opts)=>{
    posted.push(JSON.parse(opts.payload));
    return {getResponseCode:()=>200,getContentText:()=>JSON.stringify({id:plan.unlocked[0].id})};
  }};
  context.sendToSco();
  assert.equal(posted[0].supplier,'SUP-0002');
  assert.equal(posted[0].shipment,plan.calls[1].shipment);
  assert.equal(posted[0].extra,13);
  assert.match(logged[0][5],/Golden Oven Bakery for 13/);
  ui.alert=()=>{capacity[1][1]=17;return 1};
  assert.throws(()=>context.sendToSco(),/Plan changed/);
  capacity[1][1]=12;
  assert.throws(()=>context.sendToSco(),/Recommendation changed/);
  banner='No single supplier covers the gap. Review split options below.';
  assert.throws(()=>context.sendToSco(),/No single supplier/);
  capacity[1][1]=18;
  banner=advice;
  assert.equal(posted.length,1);
});

test('preview shows full IDs and promised dates, oldest displaced order first',()=>{
  let message;
  context.SpreadsheetApp={getUi:()=>({alert:m=>{message=m}})};
  context.sheets_=()=>sheet;
  context.previewPlan();
  assert.match(message,/Budget quotes are separate/);
  assert.match(message,/2026-12-11 · ee05a91c-f442-4a86-847b-0d0cd7c277d9 · 4 packs/);
  assert.match(message,/2026-12-12 · 7e794f03-e6cc-460f-9b90-50519840aaa2 · 3 packs/);
  assert.ok(message.indexOf('ee05a91c') < message.indexOf('7e794f03'));
  for (const id of plan.comparison[2].gained) assert.ok(message.includes(id));
  assert.throws(()=>context.impact_({displaced:[plan.unlocked[0].id],gained:[]},plan));
});

test('split proposal uses only the remaining gap and cannot send multiple orders',()=>{
  const original = banner;
  const previousUI = context.SpreadsheetApp, previousSheets = context.sheets_;
  context.SpreadsheetApp={getUi:()=>({alert:()=>assert.fail('Split must stop before confirmation')})};
  context.sheets_=()=>sheet;
  try {
    capacity[1][1]=12;
    banner='Split 13 packs across suppliers. Review H36:H39 before calling.';
    const r=context.review_(sheet);
    assert.match(r.action,/Cocoa Ridge Chocolatiers × 8, Harvest Hollow Nut Co. × 5/);
    assert.equal(r.payload.supplier,'');
    assert.throws(()=>context.sendToSco(),/No single supplier/);
  } finally {
    capacity[1][1]=18;
    banner=original;
    context.SpreadsheetApp=previousUI;
    context.sheets_=previousSheets;
  }
});

test('single supplier wins, ties keep sheet order, incomplete capacity is explicit',()=>{
  const offers=[{name:'A',limit:8,rate:80},{name:'B',limit:12,rate:80},{name:'C',limit:0,rate:90}];
  assert.equal(context.sourcing_(11,offers).winner.name,'B');
  assert.equal(context.sourcing_(0,offers).requests.length,0);
  const split=context.sourcing_(13,offers);
  assert.deepEqual(Array.from(split.requests,o=>[o.name,o.qty]),[['A',8],['B',5]]);
  assert.equal(split.remaining,0);
  assert.equal(context.sourcing_(27,offers).remaining,7);
  assert.equal(context.sourcing_(5,[]).remaining,5);
});

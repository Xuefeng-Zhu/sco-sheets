/** @OnlyCurrentDoc */
const API = 'https://sco-mcp.developer.iris-cloud.app/rush/api/';
const SITE = 'LOC-WARE-001';
const SIM = 'simulate_replenishment?strategy=most_orders&extra_packs=';
const SUPPLIERS = ['SUP-0003','SUP-0002','SUP-0004','SUP-0005'];
const UUID = /^[a-f0-9]{8}-(?:[a-f0-9]{4}-){3}[a-f0-9]{12}$/i;

function onOpen() {
  SpreadsheetApp.getUi().createMenu('SCO Sheets')
    .addItem('Refresh warehouse data', 'refreshWarehouse')
    .addItem('Preview plan', 'previewPlan')
    .addSeparator()
    .addItem('Review and approve in sheet', 'approveInSheet')
    .addItem('Review and send to SCO', 'sendToSco')
    .addToUi();
}

function require_(ok, message) {
  if (!ok) throw new Error(message || 'Unexpected SCO snapshot. Refresh before reviewing.');
}

function decode_(response) {
  require_(response.getResponseCode() === 200, 'SCO returned HTTP ' + response.getResponseCode());
  const value = JSON.parse(response.getContentText());
  require_(!value.error);
  return value;
}

function get_(route) {
  return decode_(UrlFetchApp.fetch(API + route, {followRedirects:false, muteHttpExceptions:true}));
}

function item_(item) {
  const key = String(item).trim().toLowerCase();
  const id = {'candy cane':'PART001','candy canes':'PART001',gingerbread:'PART004'}[key] || key.toUpperCase();
  require_(typeof id === 'string' && /^PART[0-9]{3}$/.test(id), 'Use an item code such as PART004.');
  return id;
}

function pickDay_(day) {
  const key = String(day === undefined ? 'Monday' : day).trim().toLowerCase();
  if (key === 'friday' || key === '2026-12-11') return '2026-12-11';
  if (key === 'monday' || key === '2026-12-14') return '2026-12-14';
  throw new Error('Choose Friday or Monday for the lot check.');
}

function lotRoute_(id, day) {
  return 'next_lot?product=' + id + '&location=' + SITE + '&today=' + pickDay_(day);
}

function lot_(r, id, day) {
  const pick = pickDay_(day);
  require_(r.product === id && r.today === pick && r.excluded_through === (pick === '2026-12-11' ? '2027-01-01' : '2027-01-04'));
  const l = r.lot;
  if (l === null) return null;
  require_(l.location === SITE && UUID.test(l.id) && l.expiry > r.excluded_through && l.quantity > 0);
  return l;
}

/** Returns the eligible Friday or Monday (default) lot ID, or No eligible lot.
 * @customfunction */
function SCO_NEXT_LOT(item, day) {
  const id = item_(item);
  const l = lot_(get_(lotRoute_(id, day)), id, day);
  return l ? l.id : 'No eligible lot';
}

/** On-time receipts as a fraction. Format as percent.
 * @customfunction */
function SCO_SUPPLIER_ONTIME(name) {
  const key = String(name).trim().toLowerCase();
  const rows = get_('supplier_on_time').suppliers.filter(s =>
    s.name.toLowerCase() === key || s.supplier.toLowerCase() === key ||
    (key === 'cocoa ridge' && s.supplier === 'SUP-0003'));
  require_(rows.length === 1 && rows[0].received > 0, 'Use a unique supplier name or ID.');
  return rows[0].percent / 100;
}

/** Peak forecast humidity as a fraction. Format as percent.
 * @customfunction */
function SCO_HUMIDITY() {
  const days = get_('humidity_risk').forecast.filter(d => d.location === SITE);
  require_(days.length > 0);
  return Math.max(...days.map(d => d.humidity)) / 100;
}

function packs_(n) {
  require_(Number.isInteger(n) && n >= 0 && n <= 50, 'Enter 0 to 50 whole packs.');
  return n;
}

function check_(p, n) {
  require_(p.today === '2026-12-11' && p.ship_by === '2026-12-14' && p.location === SITE &&
    p.product === 'PART001' && p.basis === 'committed' && p.strategy === 'most_orders' &&
    p.extra_packs === n && p.hold_lot === '' && p.orders === 140 && p.gap === 50 &&
    p.baseline_blocked === 23 && p.ready === 117 + p.unlocked.length && !p.newly_blocked.length &&
    p.ready + p.blocked === p.orders && p.calls.length === SUPPLIERS.length &&
    SUPPLIERS.every(id=>p.calls.some(c=>c.supplier===id && UUID.test(c.shipment))));
  return p;
}

/** Total ready orders with extra PART001 packs, protecting stock-only promises.
 * @customfunction */
function SCO_WHATIF(item, packs) {
  require_(item_(item) === 'PART001', 'This simulation covers candy cane packs only.');
  return check_(get_(SIM + packs_(packs)), packs).ready;
}

function sheets_() {
  const book = SpreadsheetApp.getActiveSpreadsheet();
  const [plan,orders,log] = ['Plan','Orders','Approvals'].map(name => book.getSheetByName(name));
  require_(plan && orders && log && plan.getRange('B5').getValue() === 'Extra candy cane packs' &&
    orders.getRange('B5').getValue() === 'Sales order ID' && log.getRange('B5').getValue() === 'Reviewed at (UTC)',
    'Open the SCO Sheets template and keep its original headers.');
  return {book,plan,orders,log};
}

function locked_(fn) {
  const lock = LockService.getDocumentLock();
  lock.waitLock(10000);
  try { return fn(); }
  finally { SpreadsheetApp.flush(); lock.releaseLock(); }
}

function day_(iso) {
  require_(/^\d{4}-\d{2}-\d{2}$/.test(iso) && Number.isFinite(Date.parse(iso)));
  return Date.parse(iso) / 86400000 + 25569;
}

function rows_([base,suppliers,weather,issues,...lots]) {
  check_(base,0);
  require_([suppliers,weather,issues].every(r => r.today === base.today));
  const queue = base.blocked_orders;
  require_(queue.length === 23 && new Set(queue.map(o=>o.id)).size === 23 &&
    queue.reduce((sum,o)=>sum+o.packs,0) === 50 && queue.every((o,i) =>
      UUID.test(o.id) && Number.isInteger(o.packs) && o.packs > 0 &&
      (!i || o.packs >= queue[i-1].packs) && Object.keys(o.missing).length === 1 &&
      o.missing.PART001 === o.packs));
  const calls = base.calls.map(c => {
    const s = suppliers.suppliers.find(s=>s.supplier === c.supplier);
    require_(s && s.percent === c.on_time_pct && /^[A-Za-z]/.test(s.name) &&
      [s.percent,c.overdue_days,c.packs,c.additional_ready].every(Number.isFinite));
    return [s.name,day_(c.due),c.overdue_days,c.packs,s.percent/100,c.additional_ready];
  });
  const picks = lots.map((r,i) => {
    const id = ['PART001','PART004'][i % 2], l = lot_(r,id,i < 2 ? 'Monday' : 'Friday');
    return l ? [l.quantity,day_(l.expiry),l.id] : [0,'','No eligible lot'];
  });
  const days = weather.forecast.filter(d=>d.location === SITE);
  require_(calls.length === 4 && picks.length === 4 && days.length === 7 &&
    days.every((d,i)=>day_(d.day) === day_(base.today)+i && Number.isFinite(d.humidity)) &&
    weather.threshold === 75 && days.filter(d=>d.humidity>weather.threshold).length ===
      weather.high_days.find(k=>k.label===SITE).value);
  return {orders:queue.map(o=>[o.id,day_(o.ship_by),o.packs]),calls,picks,
    weather:days.map(d=>[day_(d.day),d.humidity/100]),
    open:days.map(d=>[issues.issues.filter(x=>x.category==='Humidity' && x.location===SITE &&
      x.description.startsWith(d.day)).length])};
}

function refreshWarehouse() {
  const routes = [SIM+0,'supplier_on_time','humidity_risk','list_issues',lotRoute_('PART001'),lotRoute_('PART004'),
    lotRoute_('PART001','Friday'),lotRoute_('PART004','Friday')];
  const data = rows_(UrlFetchApp.fetchAll(routes.map(route =>
    ({url:API+route,followRedirects:false,muteHttpExceptions:true}))).map(decode_));
  locked_(()=>{
    const {plan,orders,book} = sheets_();
    const picker = plan.getRange('B19').getValue() === 'Lot check · pick day';
    if (picker) pickDay_(plan.getRange('C19').getValue());
    orders.getRange('B6:D28').setValues(data.orders);
    plan.getRange('B14:G17').setValues(data.calls);
    if (picker) plan.getRange('D45:F48').setValues(data.picks);
    else plan.getRange('D21:F22').setValues(data.picks.slice(0,2));
    plan.getRange('B26:C32').setValues(data.weather);
    plan.getRange('F26:F32').setValues(data.open);
    plan.getRange('C3').setValue('Dec 11, 2026 snapshot. Refreshed ' + new Date().toISOString());
    book.toast('Refreshed orders, calls, lots and humidity. Your inputs are unchanged.');
  });
}

// Allocate hypothetical additional packs only. One supplier takes precedence.
// When splitting, exhaust higher on-time rates first. Ties keep sheet order.
function sourcing_(gap, offers) {
  const ranked = offers.slice().sort((a,b)=>b.rate-a.rate);
  const single = gap > 0 && ranked.find(o=>o.limit >= gap);
  const requests = [];
  let remaining = gap;
  for (const offer of single ? [single] : ranked) {
    if (!remaining) break;
    const qty = Math.min(remaining,offer.limit);
    if (qty) requests.push({name:offer.name,qty});
    remaining -= qty;
  }
  return {requests, remaining, winner:single || null};
}

function impact_(trade, plan) {
  const ready = new Map(plan.unlocked.map(o=>[o.id,o]));
  const waiting = new Map(plan.blocked_orders.map(o=>[o.id,o]));
  function detail(id, source) {
    const o = source.get(id);
    require_(UUID.test(id) && o && Number.isFinite(day_(o.ship_by)) &&
      Number.isInteger(o.packs) && o.packs>0,'Review the order IDs and ship dates in SCO.');
    return {id,shipBy:o.ship_by,packs:o.packs};
  }
  const byDate = (a,b)=>a.shipBy.localeCompare(b.shipBy) || a.id.localeCompare(b.id);
  return {
    deferred:trade.displaced.map(id=>detail(id,waiting)).sort(byDate),
    added:trade.gained.map(id=>detail(id,ready)).sort(byDate)
  };
}

function describeOrders_(label,orders) {
  if (!orders.length) return '';
  return '\n'+label+'\n'+orders.map(o=>o.shipBy+' · '+o.id+' · '+o.packs+
    (o.packs===1?' pack':' packs')).join('\n');
}

function review_(s) {
  const [packs,target,ready,waiting,minimum,short] = s.plan.getRange('B6:G6').getValues()[0];
  require_(Number.isInteger(target) && target >= 117 && target <= 140,'Enter a target of 117 to 140.');
  const p = check_(get_(SIM + packs_(packs)),packs);
  const unlocked = p.unlocked.map(o=>o.id).sort();
  const rows = s.orders.getRange('B6:G28').getValues();
  const selected = rows.filter(row=>row[4]==='Ready').map(row=>row[0]).sort();
  const costs = p.unlocked.concat(p.blocked_orders).map(o=>o.packs).sort((a,b)=>a-b);
  const needed = costs.slice(0,target-117).reduce((sum,v)=>sum+v,0);
  require_(ready === p.ready && waiting === p.blocked && minimum === needed &&
    short === Math.max(0,needed-packs) && JSON.stringify(selected) === JSON.stringify(unlocked),
    'The sheet and SCO disagree. Refresh and check the order list and formulas.');
  const priority = p.comparison.find(c=>c.strategy==='priority').ready;
  const trade = p.comparison.find(c=>c.strategy==='most_orders');
  const capacities = s.plan.getRange('B36:C39').getValues();
  const impact = impact_(trade,p);
  require_(priority+impact.added.length-impact.deferred.length===ready);
  const offers = SUPPLIERS.map((id,i)=>{
    const call = p.calls.find(c=>c.supplier===id);
    const [name,limit] = capacities[i];
    require_(name===call.name && Number.isFinite(call.on_time_pct));
    return {name,limit:packs_(limit),rate:call.on_time_pct,supplier:id,shipment:call.shipment};
  });
  const capacity = offers.map(o=>o.limit);
  const {requests,remaining,winner} = sourcing_(short,offers);
  const advice = short===0 ? 'Target covered. No extra call.' :
    winner ? 'Extra call for '+short+' packs · '+winner.name+' / See capacity in row 34' :
    remaining ? 'Capacity short by '+remaining+' packs. Review H36:H39 before calling.' :
    'Split '+short+' packs across suppliers. Review H36:H39 before calling.';
  const banner = s.plan.getRange('B11').getDisplayValue().trim().replace(/\s+/g,' ');
  const legacy = !winner && short>0 && banner==='No single supplier covers the gap. Review split options below.';
  require_(banner===advice || legacy,'Recommendation changed. Check Plan B11 and refresh before approval.');
  const action = winner ? 'Call '+winner.name+' for '+short+' extra PART001 by Dec 14.' :
    !short ? advice : 'No single supplier covers the gap. '+
    (requests.length ? 'Proposed calls · '+requests.map(o=>o.name+' × '+o.qty).join(', ')+'. ' : '')+
    (remaining ? remaining+' packs still needed. ' : '')+'Review only. No SCO request will be sent.';
  return {payload:{packs,target,ready,shipment:winner ? winner.shipment : '',
    supplier:winner ? winner.supplier : '',extra:short,capacity,unlocked},priority,action,impact,
    gained:trade.gained.length,displaced:trade.displaced.length,short};
}

function decide_(mode) {
  const ui = SpreadsheetApp.getUi(), before = review_(sheets_()), p = before.payload;
  let message = 'Plan approval uses capacity and delivery performance. Budget quotes are separate.\n' + before.action + '\n' + p.packs + ' usable packs assumed. ' +
    p.ready + ' of 140 ready, versus ' + before.priority + ' by ship date.\n' +
    before.gained + ' move in and ' + before.displaced + ' move out versus that priority.\n' +
    describeOrders_('Moves out · review these ship dates first',before.impact.deferred) +
    describeOrders_('Moves in',before.impact.added) + '\n' +
    'Target ' + p.target + ' needs ' + before.short + ' more packs.' +
    (p.shipment ? '\nReference shipment '+p.shipment : '');
  if (mode === 'preview') return ui.alert(message);
  const send = mode === 'send';
  if (send) require_(p.supplier, before.action);
  const config = send ? connection_() : null;
  message += send ? '\nOpen an Operations issue in SCO? Stock stays unchanged.\n' + config.url
                  : '\nRecord this approval in the sheet only?';
  if (ui.alert('Review replenishment',message,ui.ButtonSet.YES_NO) !== ui.Button.YES) return;
  // UI dialogs suspend Apps Script. Acquire the document lock only after confirmation.
  locked_(()=>{
    const s = sheets_();
    require_(JSON.stringify(review_(s)) === JSON.stringify(before),'Plan changed. Review again.');
    let label = 'Sheet only', ref = p.shipment;
    if (send) {
      const r = UrlFetchApp.fetch(config.url,{method:'post',contentType:'application/json',
        headers:{Authorization:'Bearer '+config.token},payload:JSON.stringify(p),
        followRedirects:false,muteHttpExceptions:true});
      const result = decode_(r);
      require_(UUID.test(result.id),'Check the issue in SCO before retrying.');
      label = result.reused ? 'Existing SCO issue' : 'SCO issue opened';
      ref = result.id;
    }
    s.log.appendRow(['',new Date().toISOString(),p.packs,p.target,p.ready,label + " · " + before.action,ref]);
    s.book.toast(label + ' — see Approvals.');
  });
}

function connection_() {
  const props = PropertiesService.getScriptProperties();
  const url = props.getProperty('BRIDGE_URL'), token = props.getProperty('BRIDGE_TOKEN');
  require_(url && /^https:\/\/[a-z0-9.-]+\/approve$/i.test(url) && token && token.length >= 32,
    'No private bridge configured. Use sheet-only approval or follow the README.');
  return {url,token};
}
function previewPlan() { decide_('preview'); }
function approveInSheet() { decide_('sheet'); }
function sendToSco() { decide_('send'); }

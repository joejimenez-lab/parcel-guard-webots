const fs = require("fs");
const { JSDOM } = require("../demo-studio/node_modules/jsdom");

// Exercise the exact window module against the real HTML, including its blob export.
module.exports = function checkReceipts(html) {
  const source = fs.readFileSync("plugins/robot_windows/lockbox_window/receipts.js", "utf8");
  const dom = new JSDOM(html, {runScripts:"dangerously", url:"http://localhost/"});
  const w = dom.window;
  w.eval(source.replaceAll("export function ", "function ") +
    "\nwindow.renderOwnerHistory = renderOwnerHistory; window.receiveReceipts = receiveReceipts;");
  const sent = [], checks = {}, panel = w.document.getElementById("owner-history");
  let file, filename;
  w.URL.createObjectURL = blob => { file = blob; return "blob:test"; };
  w.HTMLAnchorElement.prototype.click = function() { filename = this.download; };
  const state = {session:"d33ff110", security:{enabled:true}, events:[{id:12}], pending:0};
  const update = token => w.renderOwnerHistory(state, token, (action,data) => sent.push({action,...data}));
  update(null);
  checks.signed_out_history_unavailable = !sent.length && panel.hidden;
  update("private-token");
  update("private-token");
  checks.receipts_requested_once_per_change = sent.length === 1 && sent[0].action === "delivery_receipts";
  const first = {session:state.session, event_id:5, detected_s:3, secured_s:5, collected_s:7,
    acknowledged:true, tracking_ended:null};
  const reply = {session:state.session, ok:true, request_id:sent[0].request_id,
    receipts:[{...first, event_id:12, detected_s:11, secured_s:13, collected_s:null}, first]};
  w.receiveReceipts({...reply, request_id:"earlier"});
  checks.unrelated_receipt_response_ignored = panel.hidden;
  w.receiveReceipts(reply);
  checks.newest_delivery_first = panel.textContent.includes("13.000 s") && panel.textContent.includes("Awaiting pickup");
  const select = panel.querySelector("select");
  select.value = "5";
  select.dispatchEvent(new w.Event("change"));
  checks.previous_delivery_has_own_collection = panel.textContent.includes("7.000 s");
  panel.querySelector("button").click();
  checks.offline_receipt_prepared = file?.type.startsWith("text/html") && file.size > 300 &&
    filename === "Parcel-Guard-d33ff110-5.html";
  state.pending = 1;
  update("private-token");
  w.receiveReceipts({...reply, request_id:sent.at(-1).request_id, receipts:[
    {...first, collected_s:null, tracking_ended:"sensor_fault", acknowledged:false}]});
  checks.interruption_breaks_association = panel.textContent.includes("Tracking ended") &&
    panel.textContent.includes("Awaiting acknowledgment") && !panel.textContent.includes("7.000 s");
  state.pending = 0;
  update("private-token");
  update(null);
  w.receiveReceipts({...reply,request_id:sent.at(-1).request_id});
  checks.logout_discards_inflight_receipts = panel.hidden && !panel.textContent;
  dom.window.close();
  return checks;
};

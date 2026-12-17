"""Build a network-free, single-file classroom replay from measured Webots states.

Run python3 scripts/build_walkthrough.py after the full evaluation. The optional
--security and --fault paths allow playback of an isolated evaluation.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "plugins/robot_windows/lockbox_window"
OUTPUT = ROOT / "output/final/Parcel Guard - Interactive Demo.html"

# Whitelist measurements and events. Never bundle the interactive controller,
# passwords, owner sessions, security credentials, or simulator state files.
FIELDS = """
    time session phase door latch parcel link secured fault parcel_check
    overhead_frozen overhead_present side_present parcel_distances_m side_distances_m
    door_angle_rad latch_position_m motion_peak_m_s2 events pending delivered_ids
    endpoint_ids endpoint_duplicate_packets endpoint_storage_fault
""".split()


def readings(path, key, steps):
    report = json.loads(path.read_text(encoding="utf-8"))
    if not report["passed"]:
        raise ValueError(f"Cannot publish a failed run: {path}")
    states = {}
    for step in steps:
        data = report[key][step]
        states[step] = {field: data[field] for field in FIELDS}
        if len(data["parcel_distances_m"]) != 25 or len(data["side_distances_m"]) != 5:
            raise ValueError(f"Expected both sensor arrays in {step}")
    return report, states


def span(source, start, end):
    """Copy a named section verbatim. Fail loudly if its source has moved."""
    a = source.index(start)
    return source[a:source.index(end, a + len(start))]


def inline(data):
    return json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c")


STYLE = """
      #replay-label { color:var(--gold); font-size:14px; font-weight:600; }
      .instrument header { gap:12px; }
      .instrument nav { order:initial; width:auto; gap:10px; }
      .instrument button { font:inherit; font-weight:600; border-radius:6px; color:#d2e2ec;
        border:1px solid #40627a; background:transparent; padding:9px 14px; }
      .instrument button:hover:enabled { background:#21435a; color:#fff; filter:none; }
      .instrument button:focus-visible { outline:3px solid #ffca5a; }
      .instrument button:disabled { color:#809aa9; border-color:#2b485e; }
      .instrument button[aria-pressed=true] { background:var(--aqua); color:var(--navy); border-color:var(--aqua); }
      .replay-controls,.walk,.layers { display:flex; align-items:center; gap:12px; }
      .replay-controls { justify-content:space-between; margin-top:16px; }
      .walk { gap:7px; }
      .walk #next { background:#ffca63; color:#162d41; border-color:#ffca63; }
      .walk #next:hover { background:#ffda87; }
      #steps { display:flex; margin:17px 0 0; gap:8px; }
      #steps button { flex:1; text-align:left; color:#a7c1d2; border:none; border-radius:0;
        border-top:3px solid #304d63; min-height:34px; padding:8px 0 0; font-size:15px; }
      #steps button[aria-current=step] { color:#fcffff; border-top-color:var(--aqua); }
      #steps button:hover { color:white; background:none; }
      #steps b { font:500 13px var(--mono); color:var(--aqua); padding-right:7px; }
      .deck { padding:6px 0 18px; min-height:400px; }
      .scene { max-width:450px; }
      .status-copy { min-width:0; }
      h1 { font-size:clamp(31px,3.8vw,48px); max-width:19ch; }
      #summary { min-height:4.2em; max-width:49ch; font-size:clamp(16px,1.6vw,18px); }
      .cards { margin-top:16px; padding-top:12px; }
      .layers { justify-content:center; flex-wrap:wrap; gap:6px; }
      .layers button { padding:6px 12px; min-height:34px; font-size:14px; }
      .layers button[aria-pressed=true] { background:#325267; color:white; border-color:#7599ae; }
      figcaption { margin:0 0 10px; }
      #cutaway[data-view=grid] .side-ray,
      #cutaway[data-view=side] .grid-ray { display:none; }
      #cutaway[data-view=side] #parcel-surface { opacity:.23; }
      .motion small { margin-top:0; width:auto; }
      #impact-track { background:var(--gold); }
      .gauges { padding:14px 0 17px; }
      .jump { display:flex; gap:15px; align-items:center; justify-content:space-between; margin-top:16px; }
      .jump p { margin:0; max-width:62ch; font-size:15px; color:var(--muted); }
      #receipts { flex:none; }
      .columns { margin-top:16px; }
      #owner-history { border-left:4px solid var(--teal); }
      #owner-history header { padding:0; border:none; }
      .events { max-height:270px; }
      .events li { grid-template-columns:68px 1fr; }
      #link { text-transform:none; }
      footer { border-top:1px solid var(--line); padding-top:16px; font-size:13px; }
      @media(max-width:900px) {
        .deck { min-height:0; }
        .replay-controls { margin-top:10px; }
        .instrument button { font-size:14px; padding:8px 10px; }
        .layers button { font-size:13px; padding:5px 7px; }
        #steps button { font-size:13px; }
        #steps b { display:none; }
        #summary { min-height:0; }
        .jump p { font-size:14px; }
      }
      @media(max-width:680px) {
        .instrument header { padding:12px 0; gap:8px; }
        .instrument .brand { font-size:19px; }
        #replay-label { font-size:13px; }
        .head-info { width:100%; }
        .replay-controls { flex-wrap:wrap; gap:10px; }
        .instrument nav { width:100%; gap:7px; }
        .instrument nav button { flex:1; }
        .deck { grid-template-columns:1fr; }
        .walk { width:100%; justify-content:space-between; }
        .walk #next { flex:1; }
        #steps { margin-top:11px; }
        #steps button { text-align:center; font-size:13px; line-height:1.2; }
        .scene { max-width:360px; }
        h1 { margin:6px 0; font-size:29px; max-width:none; }
        .jump { align-items:stretch; flex-direction:column; gap:10px; }
        .jump p { order:1; }
        .columns { gap:12px; }
        .gauge span { font-size:13px; }
        .gauges { grid-template-columns:1fr 1fr 1.22fr; }
      }
"""

CONTROLS = """
        <div class="replay-controls">
          <nav aria-label="Recorded scenarios">
            <button id="normal">Delivery &amp; security</button>
            <button id="freeze">Frozen grid</button>
          </nav>
          <div class="walk">
            <button id="prev" aria-label="Previous step">← Back</button>
            <button id="next">Next →</button>
          </div>
        </div>
        <nav id="steps" aria-label="Steps in this recording"></nav>
"""

LAYERS = """
            <div class="layers" role="group" aria-label="Show sensor layers">
              <button data-view="all" aria-pressed="true">Both views</button>
              <button data-view="grid" aria-pressed="false">Overhead</button>
              <button data-view="side" aria-pressed="false">Side beams</button>
            </div>
"""

REPLAY = """
      const cases = [
        [
          ["deliveries","Delivery","Parcel inside. Box secured.",
            "The box detected the parcel at " + receipts[0].detected_s.toFixed(3) +
            " s. The box confirmed delivery at " + receipts[0].secured_s.toFixed(3) +
            " s, once the door closed and the bolt locked."],
          ["protected","Expired code","An expired code fails.",
            "The box denied an expired collection code. The owner issued a new one. The door stayed closed and the parcel stayed inside."],
          ["lockdown","Impact","An impact triggers lockdown.",
            "Door acceleration reached " + states.lockdown.motion_peak_m_s2.toFixed(1) +
            " m/s². The controller revoked every code and signed the owner out, even though the bolt was still locked."],
          ["recovered","Pickup","The owner collects the parcel.",
            "Lockdown survived a restart. After signing in and clearing it, the owner needed a fresh code to collect the parcel. Both views now show an empty box."]
        ],
        [
          ["frozen_empty","Freeze the grid","The readings freeze.",
            "A courier has opened the empty box. This test holds all 25 overhead readings at their current values. The five side beams keep measuring."],
          ["hidden_parcel","Place a parcel","The sensors disagree.",
            "A parcel blocks three side beams. The grid still shows an empty box. The controller closes and locks the door, denies access and withholds delivery confirmation."],
          ["restored","Restore the grid","The parcel comes into view.",
            "After three matching samples, the box confirms a parcel is inside. The transfer happened while the sensors disagreed, so the log flags tampering and records no delivery."]
        ]
      ];
      const order = cases.flat();
      let scenario = -1, current = 0;
      const select = (i) => {
        current = i;
        const run = i < cases[0].length ? 0 : 1;
        if (scenario !== run) {
          scenario = run;
          $("normal").setAttribute("aria-pressed",run===0);
          $("freeze").setAttribute("aria-pressed",run===1);
          $("steps").replaceChildren(...cases[run].map((entry,index) => {
            const button = document.createElement("button");
            const num = document.createElement("b");
            num.textContent = String(index+1).padStart(2,"0");
            button.append(num,entry[1]);
            button.addEventListener("click",()=>go(order.indexOf(entry)));
            return button;
          }));
        }
        const [key,,headline,summary] = order[i];
        const s = states[key];
        [...$("steps").children].forEach((button,index) => {
          if(cases[run][index][0]===key) button.setAttribute("aria-current","step");
          else button.removeAttribute("aria-current");
        });
        $("prev").disabled = i === 0;
        setText("next", i===order.length-1 ? "Start over ↻" :
          i===cases[0].length-1 ? "Try frozen grid →" : "Next →");
        $("hero").classList.toggle("state-fault", s.fault || s.phase==="LOCKDOWN");
        $("hero").classList.toggle("state-moving", !s.secured && !s.fault);
        for(const field of ["phase","door","latch","parcel"]) setText(field,s[field]);
        setText("link","Simulated link " + s.link);
        setText("headline",headline);
        setText("summary",summary);
        setText("clock",s.time.toFixed(3)+" s SIM");
        setText("angle",Math.round(s.door_angle_rad*180/Math.PI)+"°");
        setText("bolt",Math.round(s.latch_position_m*1000)+" mm");
        setText("motion",s.motion_peak_m_s2.toFixed(1)+" m/s²");
        const meter = (id,value) => $(id).style.width = clip(value,1)*100+"%";
        meter("door-track",s.door_angle_rad/1.2);
        meter("bolt-track",s.latch_position_m/.08);
        meter("impact-track",s.motion_peak_m_s2/20);
        setText("hint",run===0
          ? "Select a sensor layer to compare the views. The parcel shape is estimated from the overhead readings."
          : "Watch the amber beams stop short when the parcel arrives. The frozen grid cannot show its shape until the readings recover.");
        renderSensing(s);
        displayEvents(s);
        $("events").scrollTop=0;
        $("owner-history").hidden=key!=="deliveries";
        setText("receipts",i===0 ? "Review sample receipts ↓" : "Return to delivery receipts");
      };
      function go(i) {
        select(i);
        window.scrollTo(0,0);
      }
      $("normal").onclick=()=>go(0);
      $("freeze").onclick=()=>go(cases[0].length);
      $("prev").onclick=()=>go(Math.max(0,current-1));
      $("next").onclick=()=>go((current+1)%order.length);
      $("receipts").onclick=()=>{
        if(current!==0) select(0);
        $("owner-history").scrollIntoView({block:"center"});
        $("owner-history").querySelector("select").focus({preventScroll:true});
      };
      $("back-top").onclick=()=>{window.scrollTo(0,0); $("next").focus({preventScroll:true});};
      document.querySelectorAll(".layers button").forEach(button=>{
        button.onclick=()=>{
          $("cutaway").dataset.view=button.dataset.view;
          document.querySelectorAll(".layers button").forEach(b=>b.setAttribute("aria-pressed",b===button));
        };
      });
      document.addEventListener("keydown",event=>{
        if(event.target.closest("select,input,textarea") || event.ctrlKey || event.altKey || event.metaKey) return;
        if(event.key==="ArrowRight" || event.key==="ArrowLeft"){
          event.preventDefault();
          go(event.key==="ArrowRight" ? Math.min(order.length-1,current+1) : Math.max(0,current-1));
        }
      });
      // These are exported samples from the delivery snapshot. The local adapter
      // answers only this receipt query. There is no connection to a controller.
      renderOwnerHistory({...states.deliveries, security:{enabled:true}}, "offline-sample", (action,query)=>{
        if(action==="delivery_receipts") receiveReceipts({
          session:states.deliveries.session,request_id:query.request_id,ok:true,receipts
        });
      });
      const entry = order.findIndex(([key])=>key===location.hash.slice(1));
      select(entry<0 ? 0 : entry);
"""


def build(security, fault, panel=PANEL):
    owner_report, states = readings(
        security, "snapshots", ("deliveries", "protected", "lockdown", "recovered")
    )
    _, extras = readings(
        fault, "parcel_evidence", ("frozen_empty", "hidden_parcel", "restored")
    )
    states.update(extras)
    receipts = owner_report["owner_receipts"]
    if len(receipts) != 2 or any(r["session"] != states["deliveries"]["session"] for r in receipts):
        raise ValueError("Expected two receipts from the displayed delivery run")
    conflict = states["hidden_parcel"]
    if conflict["parcel_check"] != "disagree" or sum(d < .52 for d in conflict["side_distances_m"]) != 3:
        raise ValueError("The frozen-grid measurements do not match the recorded scenario")

    # Reuse the shipped drawing, meter styles and export module without loading
    # the Webots bridge or including password and fault-injection controls.
    source = (panel / "lockbox_window.html").read_text(encoding="utf-8")
    module = (panel / "receipts.js").read_text(encoding="utf-8")
    model = span(source, "      // Axonometric cutaway", "      const samples =")
    model = model.replace(
        """        document.querySelector('[data-action="freeze_overhead"]').disabled = !!frozen;""", ""
    )
    if "freeze_overhead" in model:
        raise ValueError("Update cutaway extraction to omit the interactive freeze control")
    # Annotate the actual SVG elements for independent layer visibility.
    model = model.replace("return { rays, beams };", """
        for(const node of sensorLayer.children) {
          const part = node.compareDocumentPosition(rays[0].ray);
          node.classList.add(part & Node.DOCUMENT_POSITION_FOLLOWING ? "side-ray" : "grid-ray");
        }
        return { rays, beams };""")
    if "side-ray" not in model:
        raise ValueError("Missing layer controls")
    events = (
        '      function displayEvents(s) {\n'
        + span(source, '        setText("queue",', '        const blocked =')
        + span(source, '        // The controller publishes', '      };\n    </script>')
        + "      }\n"
    )
    head = span(source, "<!doctype html>", "    </style>")
    head = head.replace("Delivery box controls", "Recorded Webots replay")
    body = span(source, "    </style>", '          <nav aria-label="Jump to controls">')
    body += '          <span id="replay-label">Recorded Webots replay</span>\n'
    body += span(source, '          <div class="head-info">', '        <section class="deck"')
    body += CONTROLS
    body += span(source, '        <section class="deck"', "          </figure>").replace(
        "Live sensor cutaway", "Recorded sensor cutaway"
    )
    body += LAYERS
    body += span(source, "          </figure>", '            <svg\n              viewBox="0 0 160 36"')
    body += """
            <div class="track"><i id="impact-track"></i></div>
            <small>Peak on a 0–20 m/s² scale</small>
          </div>
        </div>
      </div>
      <div class="jump">
        <p id="hint"></p>
        <button id="receipts">Review sample receipts ↓</button>
      </div>
      <div class="columns">
        <section class="panel" id="owner-history" hidden></section>
"""
    body += span(source, '        <section class="panel sensing"', '          <button class="secondary full" id="export">')
    body += """
        </section>
      </div>
      <footer>
        <span>CS 5650 · Webots R2025a · Two recorded runs, each with its own simulation clock</span>
        <span>Use ← and → to change steps.</span>
        <button id="back-top" class="secondary compact">Back to steps ↑</button>
      </footer>
      <noscript>Open this file in a browser with JavaScript enabled to explore the recordings.</noscript>
    </main>
    <script>
      const $ = id => document.getElementById(id);
      const setText = (id,text) => $(id).textContent = text;
      const displayNumber = n => n.toFixed(3);
"""
    body += "      const states = " + inline(states) + ";\n"
    body += "      const receipts = " + inline(receipts) + ";\n"
    body += model + events
    body += "      (() => {\n" + module.replace("export function ", "function ") + REPLAY + "\n      })();"
    body += "\n    </script>\n  </body>\n</html>\n"
    page = head + STYLE + body
    for unwanted in ("<script src=", 'type="module"', "fetch(", "WebSocket(", "owner-password"):
        if unwanted in page:
            raise ValueError(f"Unexpected live control or network dependency: {unwanted}")
    return "\n".join(line.rstrip() for line in page.splitlines()) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--security", type=Path, default=ROOT / "results/webots_security.json")
    parser.add_argument("--fault", type=Path, default=ROOT / "results/webots_progress2.json")
    args = parser.parse_args()
    page = build(args.security, args.fault)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(page, encoding="utf-8")
    print(f"Wrote {OUTPUT}")

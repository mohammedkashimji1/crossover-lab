"use strict";
const el = id => document.getElementById(id);
const usd = (n, digits = 0) => n.toLocaleString("en-US", {style:"currency", currency:"USD",
  minimumFractionDigits:digits, maximumFractionDigits:digits});
const pct = n => (n > 0 ? "+" : "") + n.toFixed(2) + "%";
const dateLabel = iso => new Date(iso + "T00:00:00Z").toLocaleDateString("en-GB",
  {day:"numeric", month:"short", year:"numeric", timeZone:"UTC"});
const fields = ["symbol","fast","slow","fee"];
const colors = {value:"#00755f",hold:"#bb6c31",close:"#9aa9ac",short:"#00755f",long:"#b56630"};
let sample, result, mode = "equity", cursor = 0, focusPoint;
const text = (id, value) => {el(id).textContent = value;};

function update() {
  const [symbol, fast, slow, fee] = fields.map(id => el(id).value);
  result = simulate(sample[symbol], +fast, +slow, +fee);
  const {curve, trades, net, benchmark, drawdown} = result;
  text("net", pct(net));
  el("net").className = net >= 0 ? "up" : "down";
  text("benchmark", pct(benchmark));
  text("ending", usd(curve.at(-1).value) + " ending value");
  text("delta", "Strategy " + (net >= benchmark ? "ahead by " : "behind by ") +
       Math.abs(net - benchmark).toFixed(2) + " pp");
  text("drawdown", pct(drawdown));
  text("count", trades.length);
  text("wins", trades.length ? (100 * trades.filter(t => t.pnl > 0).length / trades.length).toFixed(1) +
      "% win rate" : "No closed trades");
  text("dates", "Synthetic data · " + dateLabel(curve[0].date) + " – " + dateLabel(curve.at(-1).date));
  text("badge", trades.length);
  el("rows").innerHTML = trades.map(t => '<tr><td>' + dateLabel(t.entryDate) + '</td><td>' + usd(t.buy,2) +
    '</td><td>' + dateLabel(t.exitDate) + '</td><td>' + usd(t.sell,2) + '</td><td class="' +
    (t.pnl >= 0 ? 'up' : 'down') + '">' + usd(t.pnl,2) + '</td><td>' + pct(t.pct) + '</td></tr>').join("");
  const headings = [...document.querySelectorAll(".ledger th")].map(cell=>cell.textContent);
  for(const row of el("rows").rows) {
    for (const cell of row.cells) cell.dataset.label = headings[cell.cellIndex];
  }
  el("download").disabled = !trades.length;
  cursor = curve.length - 1;
  draw();
}

function draw() {
  if (!result) return;
  const {curve, trades} = result;
  const equity = mode === "equity";
  const metrics = equity ? {value:"Strategy", hold:"Buy and hold"} :
    {close:"Close", short:el("fast").value + "-day SMA", long:el("slow").value + "-day SMA"};
  const keys = Object.keys(metrics);
  for (const id of ["equity","signals"]) el(id).setAttribute("aria-pressed", String(mode === id));
  text("chartTitle", equity ? "Account value" : "Price & crossovers");
  text("summary", equity ? "Both accounts start with $100,000. Returns include fees. The gap is measured in percentage points (pp)." :
    "Triangles mark actual purchases and sales. Signals from the close trade at the next open. Any open position is sold at the end.");
  el("legend").innerHTML = keys.map(k=>'<span><i style="--tone:' + colors[k] + '"></i>' + metrics[k] + '</span>').join("") +
    (equity ? "" : '<span class="up">▲ Buy</span><span class="down">▼ Sell</span>');
  const width = el("plot").clientWidth, height = el("plot").clientHeight;
  const left = 51, right = width - 15, top = 18, bottom = height - 32;
  const values = curve.flatMap(r=>keys.map(k=>r[k])).filter(v=>v !== null);
  if (!equity) for (const t of trades) values.push(t.buy,t.sell);
  const unit = equity ? 5000 : 5;
  const min = Math.floor(Math.min(...values) / unit) * unit;
  const step = Math.max(unit, Math.ceil((Math.max(...values) - min) / (4 * unit)) * unit);
  const x = i => left + i * (right - left) / (curve.length - 1);
  const y = v => bottom - (v - min) / (4 * step) * (bottom - top);
  let svg = '<defs><linearGradient id="wash" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#119678" stop-opacity=".14"/><stop offset="1" stop-color="#119678" stop-opacity="0"/></linearGradient></defs>';
  for (let j = 0; j <= 4; j++) {
    const v = min + step * j, yy = y(v);
    svg += '<path stroke="#e4eae7" d="M' + left + ' ' + yy + 'H' + right + '"/>' +
      '<text x="' + (left-8) + '" y="' + (yy+4) + '" text-anchor="end">' + (equity ? "$" + v/1000 + "k" : usd(v)) + '</text>';
  }
  const ticks = width < 480 ? 3 : 6;
  for(let j=0; j<ticks; j++) {
    const i = Math.round((curve.length-1)*j/(ticks-1));
    const label = new Date(curve[i].date+"T00:00:00Z").toLocaleDateString("en-GB",
      {month:"short",year:"2-digit",timeZone:"UTC"});
    const anchor = j === 0 ? "start" : j === ticks-1 ? "end" : "middle";
    svg += '<text text-anchor="' + anchor + '" x="' + x(i) + '" y="' + (height-7) + '">' + label + '</text>';
  }
  for(const key of equity ? ["hold","value"] : keys) {
    const points = curve.map((r,i)=>r[key] === null ? "" : x(i).toFixed(2) + "," + y(r[key]).toFixed(2)).join(" ");
    if (key === "value") svg += '<polygon fill="url(#wash)" points="' + points + ' ' + right + ',' + bottom + ' ' + left + ',' + bottom + '"/>';
    svg += '<polyline fill="none" stroke="' + colors[key] + '" stroke-width="' +
      (key === "close" ? 1.2 : key === "hold" ? 1.65 : 2.25) + '" stroke-linejoin="round" points="' + points + '"/>';
  }
  if (!equity) for (const trade of trades) {
    for (const [index, price, buy] of [[trade.start,trade.buy,true],[trade.end,trade.sell,false]]) {
      svg += '<path transform="translate(' + x(index) + ',' + y(price) + ') scale(1,' + (buy ? 1 : -1) +
        ')" d="M0 -6L6 5H-6Z" fill="' + (buy ? "#006b58" : "#b44127") + '" stroke="white"><title>' +
        (buy ? "Buy " : "Sell ") + usd(price,2) + '</title></path>';
    }
  }
  el("graph").innerHTML = svg + '<g id="guide"></g>';
  el("tip").hidden = true;
  focusPoint = position => {
    cursor = Math.max(0,Math.min(curve.length-1, position));
    const row = curve[cursor], xx = x(cursor);
    const active = keys.filter(k=>row[k] !== null);
    el("guide").innerHTML = '<path stroke="#6f8581" stroke-dasharray="3 3" d="M' + xx + ' ' + top + 'V' + bottom + '"/>' +
      active.map(k=>'<circle r="4" fill="' + colors[k] + '" stroke="white" cx="' + xx + '" cy="' + y(row[k]) + '"/>').join("");
    const tip = el("tip");
    tip.innerHTML = "<b>" + dateLabel(row.date) + "</b>" + active.map(k=>"<br>" + metrics[k] + " &nbsp; " + usd(row[k],2)).join("");
    if (!equity) for (const t of trades) {
      if (t.start === cursor) tip.innerHTML += "<br>Buy &nbsp; " + usd(t.buy,2);
      if (t.end === cursor) tip.innerHTML += "<br>Sell &nbsp; " + usd(t.sell,2);
    }
    tip.hidden = false;
    tip.style.left = Math.max(0,xx + 12 + tip.offsetWidth <= width ? xx + 12 : xx - tip.offsetWidth - 12) + "px";
  };
  el("plot").onpointermove = el("plot").onpointerdown = e => {
    const dx = e.clientX - el("plot").getBoundingClientRect().left - left;
    focusPoint(Math.round(dx * (curve.length - 1) / (right - left)));
  };
}
function hideGuide() {
  el("tip").hidden = true;
  if(el("guide")) el("guide").replaceChildren();
}
el("plot").onpointerleave = el("plot").onblur = hideGuide;
el("plot").onkeydown = e => {
  if(e.key === "Escape") hideGuide();
  if(["ArrowLeft","ArrowRight"].includes(e.key)){
    e.preventDefault();
    focusPoint(cursor + (e.key === "ArrowLeft" ? -1 : 1));
  }
};
for (const id of fields) el(id).onchange = update;
el("reset").onclick = () => {
  fields.forEach((id,i)=>el(id).value = ["CYCLE","20","50","0.001"][i]);
  mode = "equity";
  update();
};
for (const id of ["equity","signals"]) el(id).onclick = () => {mode = id; draw();};
el("download").onclick = () => {
  const symbol = el("symbol").value;
  const lines = ["symbol,entry_date,entry_price,exit_date,exit_price,shares,pnl,return_pct"];
  for (const t of result.trades) lines.push([symbol,t.entryDate,t.buy,t.exitDate,t.sell,t.shares,t.pnl,t.pct].join(","));
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([lines.join("\r\n")+"\r\n"], {type:"text/csv"}));
  a.download = fields.map(id=>el(id).value).join("-") + "-trades.csv";
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
window.addEventListener("resize",draw);
async function boot(){
  try {
    const response = await fetch("sample.csv");
    if (!response.ok) throw Error("Sample unavailable");
    sample = parseSample(await response.text());
    el("lab").hidden = false;
    update();
    el("status").hidden = true;
  } catch (error) {
    el("lab").hidden = true;
    text("status","The demo could not load its sample. Refresh this page or serve the docs folder over HTTP.");
    console.error(error);
  }
}
boot();

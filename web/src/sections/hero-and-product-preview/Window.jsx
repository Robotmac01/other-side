// The three panel window from Superlist's hero, as the working screen of the app.
import { useState } from "react";

const VIEWS = [
  ["screen", "Side by side", <path key="a" d="M2.5 3.5h5v10h-5zM9.5 3.5h5v10h-5z" />],
  ["phone", "On a phone", <path key="b" d="M5 1.8h7v13.4H5zM7.6 13h1.8" />],
  ["print", "Printed", <path key="c" d="M4.5 6V2.5h8V6M4.5 11.5h-2V6h12v5.5h-2M4.5 9.5h8v5h-8z" />],
];
const Icon = ({ children }) => <svg viewBox="0 0 17 17" width="17" height="17" fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" strokeLinecap="round" aria-hidden="true">{children}</svg>;
const many = (n, kind) => `${n} ${kind === "slides" ? "slide" : "page"}${n === 1 ? "" : "s"}`;

function Sheets({ base, side, data, print, who }) {
  return <div className="sheets">{data.pages.map((p, i) => <img key={i} src={`${base}/${side}/${i + 1}${print ? "-print" : ""}.webp`} width={p.w} height={p.h} alt={`${who}, page ${i + 1}`} />)}
    {data.count > data.pages.length && <p>First {data.pages.length} shown</p>}</div>;
}

export default function Window({ report: r, base, choose, tall }) {
  const [view, setView] = useState("screen");
  const [safe, setSafe] = useState(false);
  const print = view === "print", phone = view === "phone";
  const showSafe = safe && r.fixed && !phone;
  const theirs = showSafe ? r.fixed : r.theirs;
  const badge = (k) => r.findings.filter((f) => (f.view || "screen") === k).length;
  return <div className={`window ${tall ? "tall" : ""} ${r.kind}`}>
    <aside className="rail">
      <div className="dots" aria-hidden="true"><i /><i /><i /></div>
      <div className="views" role="group" aria-label="View">{VIEWS.map(([k, name, path]) => <button key={k} aria-pressed={view === k} onClick={() => setView(k)}><Icon>{path}</Icon><span>{name}</span>{badge(k) > 0 && <b className={k === view ? "on" : ""}>{badge(k)}</b>}</button>)}</div>
      <p className="rail-title">Found</p>
      {r.findings.length ? <ul className="found">{r.findings.map((f) => <li key={f.title} className={f.level}><button onClick={() => { setView(f.view || "screen"); setSafe(false); }}><strong>{f.title}</strong>{f.detail && <span>{f.detail}</span>}</button></li>)}</ul> : <p className="clear">Nothing changed</p>}
      <button className="plus" onClick={choose} aria-label="Check another file"><svg viewBox="0 0 16 16" width="16" height="16" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true"><path d="M8 2.5v11M2.5 8h11" /></svg></button>
    </aside>
    <section className="pane">
      <div className="pane-head"><h2>Yours <small>{many(r.yours.count, r.kind)}</small></h2><p className="name">{r.name}</p></div>
      {phone ? <div className="phone"><img src={`${base}/yours/1.webp`} width={r.yours.pages[0].w} height={r.yours.pages[0].h} alt="Your computer, fitted to a phone" /></div> : <Sheets base={base} side="yours" data={r.yours} print={print} who="Your computer" />}
    </section>
    <section className="pane other">
      <div className="pane-head"><h2>Theirs <small className={theirs.count !== r.yours.count ? "off" : ""}>{many(theirs.count, r.kind)}</small></h2>
        {r.fixed && !phone ? <div className="pills" role="group" aria-label="Which copy"><button aria-pressed={!safe} onClick={() => setSafe(false)}>Original</button><button aria-pressed={safe} onClick={() => setSafe(true)}>Safe copy</button></div> : <p className="name">{phone ? "Same phone" : "Office fonts only"}</p>}</div>
      {phone ? <div className="phone"><img src={`${base}/theirs/1.webp`} width={r.theirs.pages[0].w} height={r.theirs.pages[0].h} alt="Their computer, fitted to a phone" /></div> : <Sheets base={base} side={showSafe ? "fixed" : "theirs"} data={theirs} print={print} who="Their computer" />}
    </section>
  </div>;
}

import { useEffect, useState } from "react";
import Logo from "./Logo.jsx";
import { getCheck } from "./api.js";

const pages = (n, kind) => `${n} ${kind === "slides" ? "slide" : "page"}${n === 1 ? "" : "s"}`;

function Pages({ job, side, data, print, label, tone, count }) {
  return <div className="paper">
    <p className={`tag ${tone}`}>{label}<small>{count}</small></p>
    {data.pages.map((p, i) => <img key={i} src={`/api/check/${job}/${side}/${i + 1}${print ? "-print" : ""}.webp`} width={p.w} height={p.h} alt={`${label}, page ${i + 1}`} loading={i ? "lazy" : "eager"} />)}
    {data.count > data.pages.length && <p className="more">Showing the first {data.pages.length}.</p>}
  </div>;
}

export default function Result({ job, home, choose, sending, error }) {
  const [data, setData] = useState(null);
  const [lost, setLost] = useState("");
  const [view, setView] = useState("screen");
  const [fixed, setFixed] = useState(false);

  useEffect(() => {
    let timer, stop = false, misses = 0;
    const look = async () => {
      try {
        const d = await getCheck(job);
        if (stop) return;
        misses = 0;
        setData(d);
        if (d.state === "working") timer = setTimeout(look, 500);
      } catch (e) {
        if (stop) return;
        if (e.status === 404 || ++misses > 5) setLost(e.message);
        else timer = setTimeout(look, 1500);
      }
    };
    look();
    return () => { stop = true; clearTimeout(timer); };
  }, [job]);

  const head = <header className="app-head"><Logo onClick={home} /><button className="again" onClick={choose} disabled={sending}>Check another file</button></header>;
  const failed = lost || (data?.state === "failed" && data.error);
  if (failed) return <>{head}<main className="wait"><h1 className="small">That did not work</h1><p>{failed}</p>{error && <p className="error" role="alert">{error}</p>}</main></>;
  if (data?.state !== "done") return <>{head}<main className="wait" aria-live="polite"><div className="twins" aria-hidden="true"><i /><i /></div><p>{data?.step || "Sending your file"}</p></main></>;

  const r = data.report;
  const different = r.verdict === "different";
  const reader = fixed ? r.fixed : r.theirs;
  const print = view === "print";
  const word = r.copies.find((c) => c.tested);
  return <>{head}
    <main className="result">
      <p className="file">{r.name}</p>
      <h1 className="small">{different ? "It looks different on their computer." : "It looks the same on their computer."}</h1>
      {error && <p className="error" role="alert">{error}</p>}

      <ul className="found">{r.findings.map((f) => <li key={f.title} className={f.level}>
        <h2>{f.title}</h2>
        {f.detail && <p>{f.colours && f.colours.map((c) => <i key={c} style={{ background: c }} />)}{f.detail}</p>}
        {f.view && <button onClick={() => { setView(f.view); document.getElementById("compare").scrollIntoView(); }}>Show me</button>}
      </li>)}</ul>

      {r.copies.length > 0 && <section className="copies">
        <div><h2>{different ? "Send this instead" : "Ready to send"}</h2>
          <p>{word ? "We put the missing fonts inside the Word file, then opened it on their computer again. It matched yours." : "A PDF carries its fonts with it."}</p></div>
        <div className="buttons">{r.copies.map((c, i) => <a key={c.file} className={i ? "plainlink" : "start"} href={`/api/check/${job}/${c.file}`} download={c.name}><span>{c.tested ? "Download safe Word file" : "Download PDF"}</span></a>)}</div>
      </section>}

      <section id="compare" className="compare">
        <div className="tabs" role="group" aria-label="View">
          {[["screen", "Side by side"], ["phone", "On a phone"], ["print", "Printed"]].map(([k, t]) => <button key={k} aria-pressed={view === k} onClick={() => setView(k)}>{t}</button>)}
          {r.fixed && view !== "phone" && <label><input type="checkbox" checked={fixed} onChange={(e) => setFixed(e.target.checked)} />Show the safe copy</label>}
        </div>
        {view === "phone"
          ? <div className="phone"><img src={`/api/check/${job}/theirs/1.webp`} width={r.theirs.pages[0].w} height={r.theirs.pages[0].h} alt="First page at real size on a phone" /></div>
          : <div className={`pair ${r.kind}`}>
            <Pages job={job} side="yours" data={r.yours} print={print} label="Your computer" tone="yours" count={pages(r.yours.count, r.kind)} />
            <Pages job={job} side={fixed ? "fixed" : "theirs"} data={reader} print={print} label={fixed ? "Their computer, safe copy" : "Their computer"} tone={fixed ? "safe" : "theirs"} count={pages(reader.count, r.kind)} />
          </div>}
      </section>

      {r.notes.length > 0 && <section className="notes"><h2>Good to know</h2>{r.notes.map((n) => <p key={n}>{n}</p>)}</section>}
    </main>
    <footer className="app-foot"><p>This page and your file are deleted 30 minutes after you sent it.</p></footer>
  </>;
}

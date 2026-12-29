import { useEffect, useState } from "react";
import { Brand } from "./sections/header-navigation/App.jsx";
import Window from "./sections/hero-and-product-preview/Window.jsx";
import Footer from "./sections/footer/App.jsx";
import { getCheck } from "./api.js";

export default function Result({ job, ...props }) {
  const { home, choose, sending, error } = props;
  const [data, setData] = useState(null);
  const [lost, setLost] = useState("");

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

  const head = <header className="head app"><nav aria-label="App"><Brand home={home} /><span className="nav-links" /><div className="account show"><button className="signup" onClick={choose} disabled={sending}>New file</button></div></nav></header>;
  const alert = error && <p className="error" role="alert">{error}</p>;
  const failed = lost || (data?.state === "failed" && data.error);
  if (failed) return <>{head}<main className="wait"><h1>That did not work</h1><p>{failed}</p>{alert}</main><Footer {...props} /></>;
  if (data?.state !== "done") return <>{head}<main className="wait" aria-live="polite"><div className="twins" aria-hidden="true"><i /><i /></div><p>{data?.step || "Sending"}</p></main></>;

  const r = data.report;
  const word = r.copies.find((c) => c.tested), pdf = r.copies.find((c) => !c.tested);
  const link = (c) => ({ href: `/api/check/${job}/${c.file}`, download: c.name });
  return <>{head}
    <main className="top">
      <h1>{r.verdict === "different" ? "They will see something else." : "They will see the same."}</h1>
      <div className="actions">
        {word && <a className="start safe" {...link(word)}><span>Get the safe copy</span></a>}
        {pdf && (word ? <a className="learn" {...link(pdf)}>Get a PDF</a> : <a className="start safe" {...link(pdf)}><span>Get a PDF</span></a>)}
      </div>
      {alert}
      <Window report={r} base={`/api/check/${job}`} choose={choose} tall />
      <p className="notes">{[...r.notes, "Opened with LibreOffice, not Microsoft Word."].join(" ")}</p>
    </main>
    <Footer {...props} />
  </>;
}

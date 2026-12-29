import { useEffect, useState } from "react";
import Hero from "./sections/hero-and-product-preview/App.jsx";
import Logo from "./Logo.jsx";
import { getStatus } from "./api.js";

const REPO = "https://github.com/Robotmac01/other-side";

const CHECKS = [
  ["red", "Missing fonts", "Letters change, lines break in new places, and one page becomes two."],
  ["gold", "Black and white printing", "Colours that turn into the same grey, and text that fades."],
  ["violet", "Phones", "How tall your words really are when a page fits a small screen."],
];

function ago(seconds) {
  const m = Math.max(1, Math.round((Date.now() / 1000 - seconds) / 60));
  return m < 60 ? `${m} min ago` : m < 2880 ? `${Math.round(m / 60)} h ago` : `${Math.round(m / 1440)} days ago`;
}

export default function Landing(props) {
  const [box, setBox] = useState(null);
  useEffect(() => { getStatus().then((s) => setBox(s.box)).catch(() => {}); }, []);
  return <>
    <header className="site-head"><Logo /><nav aria-label="Site"><a href="#checks">What it checks</a><a href="#box">Box folder</a><a href={REPO}>Code</a></nav></header>
    <main>
      <Hero {...props} />
      <section className="block" id="checks">
        <h2>Three ways a good file goes wrong</h2>
        <div className="checks">{CHECKS.map(([c, t, d]) => <div key={t} className={c}><h3>{t}</h3><p>{d}</p></div>)}</div>
      </section>
      <section className="block boxed" id="box">
        <div>
          <h2>Or let it work while you sleep</h2>
          <p>Connect Box once. Save files in a folder called Outbox and the agent checks each one by itself.</p>
          {box?.connected && <p className="live">Box is connected. {box.checked} {box.checked === 1 ? "file" : "files"} checked, {box.repaired} repaired{box.last_run ? `, last look ${ago(box.last_run)}` : ""}.</p>}
        </div>
        <ol>
          <li><b>Outbox</b>You save a file here.</li>
          <li><b>Other Side</b>It wakes up, opens the file on two computers and repairs what it can.</li>
          <li><b>Ready</b>You find a safe copy, a picture of what they would have seen, and a short report.</li>
        </ol>
      </section>
      <section className="block plain">
        <h2>What it cannot tell you</h2>
        <p>Your file is opened with LibreOffice, not Microsoft Word, so small details can differ from what Word shows. "Their computer" means one with the usual Office fonts and nothing extra.</p>
      </section>
    </main>
    <footer className="site-foot"><Logo /><p>Files are deleted after 30 minutes.</p><nav aria-label="Footer"><a href={REPO}>Code</a><a href={`${REPO}/blob/main/SECURITY.md`}>Privacy and safety</a><a href="https://fly.io/hackmas/">Built for Hack-mas 2026</a></nav></footer>
  </>;
}

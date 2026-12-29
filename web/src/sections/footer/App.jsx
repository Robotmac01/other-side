// Adapted from Superlist's footer, 21st.dev Sites.
import { Brand } from "../header-navigation/App.jsx";

const REPO = "https://github.com/Robotmac01/other-side";

function Group({ title, color, items }) {
  return <section className="group"><h2 style={{ color }}>{title}</h2><ul>{items.map(([text, to]) => <li key={text}>{typeof to === "string" ? <a href={to}>{text}</a> : <button onClick={to}>{text}</button>}</li>)}</ul></section>;
}

export default function Footer({ home, choose, sample }) {
  return <footer className="foot"><div className="footer-inner">
    <nav className="footer-grid" aria-label="Footer">
      <div className="foot-brand"><Brand home={home} /><p>See your file<br />the way they will.</p></div>
      <div className="middle-groups">
        <Group title="Try it" color="#f58bf5" items={[["Check a file", choose], ["Sample CV", () => sample("cv")], ["Sample slides", () => sample("slides")]]} />
        <Group title="Project" color="#fbe74e" items={[["GitHub", REPO], ["How it works", `${REPO}/blob/main/docs/ARCHITECTURE.md`], ["Privacy", `${REPO}/blob/main/SECURITY.md`]]} />
        <Group title="Runs on" color="#5bbcff" items={[["Fly.io Sprites", "https://fly.io/sprites/"], ["Box", "https://www.box.com/"], ["LibreOffice", "https://www.libreoffice.org/"]]} />
      </div>
      <button className="update-card" onClick={choose}><small>Word, slides, PDF</small><strong>Check a file before you send it</strong><span>Choose a file</span></button>
    </nav>
    <div className="legal"><span>© 2026 Other Side</span><span>Files are deleted after 30 minutes</span></div>
  </div></footer>;
}

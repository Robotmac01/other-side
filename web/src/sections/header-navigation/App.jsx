// Adapted from Superlist's header, 21st.dev Sites.
import { useState } from "react";

export function Brand({ home }) {
  return <a className="brand" href="/" onClick={(e) => { e.preventDefault(); home(); }}>
    <svg viewBox="0 0 28 28" width="28" height="28" aria-hidden="true"><rect width="17" height="22" rx="4" fill="#8f89fa" /><rect x="11" y="6" width="17" height="22" rx="4" fill="#ff3e17" /></svg>Other Side
  </a>;
}

export default function Header({ home, choose, sending, links }) {
  const [open, setOpen] = useState(false);
  return <header className={`head ${open ? "mobile-open" : ""}`}><nav aria-label="Main">
    <Brand home={home} />
    <button className="mobile-toggle" aria-expanded={open} onClick={() => setOpen(!open)}>{open ? "Close" : "Menu"}</button>
    <div className="nav-links">{links.map(([text, href]) => <a key={text} className="nav-link" href={href} onClick={() => setOpen(false)}><span>{text}</span></a>)}</div>
    <div className="account"><button className="signup" onClick={() => { setOpen(false); choose(); }} disabled={sending}>Choose a file</button></div>
  </nav></header>;
}

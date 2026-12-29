import { useEffect, useState } from "react";
import Hero from "./sections/hero-and-product-preview/App.jsx";
import Header from "./sections/header-navigation/App.jsx";
import Footer from "./sections/footer/App.jsx";
import { getStatus } from "./api.js";

const LINKS = [["How it works", "#box"], ["GitHub", "https://github.com/Robotmac01/other-side"]];

export default function Landing(props) {
  const [box, setBox] = useState(null);
  useEffect(() => { getStatus().then((s) => setBox(s.box)).catch(() => {}); }, []);
  return <>
    <Header links={LINKS} {...props} />
    <main>
      <Hero {...props} />
      <section className="works" id="box">
        <h2>Or leave it to Box</h2>
        <ol>
          <li><b>Outbox</b>Save your file here.</li>
          <li><b>Other Side</b>It wakes up, checks and repairs.</li>
          <li><b>Ready</b>Pick up the safe copy.</li>
        </ol>
        {box?.connected && <p className="live">{box.checked} checked, {box.repaired} repaired</p>}
      </section>
    </main>
    <Footer {...props} />
  </>;
}

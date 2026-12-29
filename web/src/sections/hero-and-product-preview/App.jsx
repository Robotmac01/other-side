// Adapted from Superlist's hero, 21st.dev Sites. Words, pictures and fonts are our own.
import Window from "./Window.jsx";
import report from "../../sample.json";

function SketchUnderline() {
  return <span className="underline-mask" aria-hidden="true"><svg className="sketch" viewBox="0 0 128 37"><path d="M 38 10 L 111 7" pathLength="1" /></svg></span>;
}

export default function Hero({ choose, sample, sending, error }) {
  return <div className="hero-section">
    <section className="hero" aria-labelledby="headline">
      <p className="eyebrow">For CVs, proposals and slides</p>
      <div className="headline-wrap"><h1 id="headline">See your file<br />the way <span className="marked">they<SketchUnderline /></span> will.</h1></div>
      <p className="description">Drop a file to see it on their computer before you send it.</p>
      <div className="actions">
        <button className="start" onClick={choose} disabled={sending}><span>{sending ? "Sending" : "Choose a file"}</span></button>
        <button className="learn" onClick={() => sample("cv")} disabled={sending}>Try a sample</button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <Window report={report} base="/preview" choose={choose} />
    </section>
    <div className="reassurance"><p>No account</p><p>Word · Slides · PDF</p></div>
  </div>;
}

// Layout adapted from Superlist's hero, found on 21st.dev Sites. Words, pictures and fonts are our own.
function SketchUnderline() {
  return <span className="underline-mask" aria-hidden="true"><svg className="sketch" viewBox="0 0 128 37"><path d="M 38 10 L 111 7" pathLength="1" /></svg></span>;
}

export default function Hero({ choose, sample, sending, error }) {
  return <div className="hero-section">
    <section className="hero" aria-labelledby="headline">
      <p className="eyebrow">For CVs, proposals, slides and anything you send.</p>
      <div className="headline-wrap"><h1 id="headline">See your file<br />the way <span className="marked">they<SketchUnderline /></span> will.</h1></div>
      <p className="description">Your file can look different on someone else's computer. Drop it here to see what they see, then send a copy that holds together.</p>
      <div className="actions">
        <button className="start" onClick={choose} disabled={sending}><span>{sending ? "Sending" : "Choose a file"}</span></button>
        <button className="learn" onClick={() => sample("cv")} disabled={sending}>Try a sample CV</button>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      <figure className="product-preview">
        <div className="bar" aria-hidden="true"><i /><i /><i /><span>sample-cv.docx</span></div>
        <div className="sides">
          <div className="side"><p className="tag yours">Your computer</p><img src="/preview/yours.webp" width="910" height="1287" alt="A sample CV that fits neatly on one page" /></div>
          <div className="side two"><p className="tag theirs">Their computer</p>
            <div><img src="/preview/theirs-1.webp" width="910" height="1287" alt="The same CV on another computer, in a different font" /><img src="/preview/theirs-2.webp" width="910" height="1287" alt="A second page that was not there before" /></div>
          </div>
        </div>
        <figcaption>1 page becomes 2 pages</figcaption>
      </figure>
    </section>
    <div className="reassurance"><p>No account. Nothing to install.</p><p>Word · Slides · PDF</p></div>
  </div>;
}

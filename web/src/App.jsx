import { useCallback, useEffect, useRef, useState } from "react";
import Landing from "./Landing.jsx";
import Result from "./Result.jsx";
import { sendFile, sendSample } from "./api.js";

const jobFrom = () => location.pathname.match(/^\/check\/([\w-]{16})$/)?.[1];

export default function App() {
  const [job, setJob] = useState(jobFrom);
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);
  const [over, setOver] = useState(false);
  const picker = useRef(null);
  const busy = useRef(false);

  const go = useCallback((id) => {
    history.pushState(null, "", id ? `/check/${id}` : "/");
    setJob(id);
    scrollTo(0, 0);
  }, []);

  const start = useCallback(async (request) => {
    if (busy.current) return;
    busy.current = true;
    setError("");
    setSending(true);
    try {
      go((await request()).id);
    } catch (e) {
      setError(e.message);
      scrollTo(0, 0);
    } finally {
      busy.current = false;
      setSending(false);
    }
  }, [go]);

  useEffect(() => {
    const back = () => setJob(jobFrom());
    let depth = 0;
    const hasFile = (e) => e.dataTransfer?.types?.includes("Files");
    const enter = (e) => { if (hasFile(e)) { depth += 1; setOver(true); } };
    const leave = (e) => { if (hasFile(e) && --depth <= 0) { depth = 0; setOver(false); } };
    const hover = (e) => { if (hasFile(e)) e.preventDefault(); };
    const drop = (e) => {
      if (!hasFile(e)) return;
      e.preventDefault();
      depth = 0;
      setOver(false);
      const file = e.dataTransfer.files[0];
      if (file) start(() => sendFile(file));
    };
    const all = [["popstate", back], ["dragenter", enter], ["dragleave", leave], ["dragover", hover], ["drop", drop]];
    all.forEach(([n, f]) => addEventListener(n, f));
    return () => all.forEach(([n, f]) => removeEventListener(n, f));
  }, [start]);

  const choose = () => picker.current.click();
  const sample = (name) => start(() => sendSample(name));
  const props = { choose, sample, sending, error, home: () => go(null) };

  return <>
    <input ref={picker} type="file" hidden accept=".docx,.pptx,.pdf" aria-label="Choose a file"
      onChange={(e) => { const f = e.target.files[0]; e.target.value = ""; if (f) start(() => sendFile(f)); }} />
    {job ? <Result key={job} job={job} {...props} /> : <Landing {...props} />}
    {over && <div className="drop-cover"><p>Drop it here</p></div>}
  </>;
}

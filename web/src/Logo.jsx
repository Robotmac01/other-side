export default function Logo({ onClick }) {
  return <a className="logo" href="/" onClick={onClick && ((e) => { e.preventDefault(); onClick(); })}>
    <svg viewBox="0 0 24 22" width="24" height="22" aria-hidden="true"><rect x="0" y="0" width="13" height="18" rx="2.5" fill="#8f89fa" /><rect x="11" y="4" width="13" height="18" rx="2.5" fill="#f84f39" /></svg>
    Other Side
  </a>;
}

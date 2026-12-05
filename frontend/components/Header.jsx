export default function Header() {
  return <header className="siteHeader"><div className="shell headerInner">
    <a className="brand" href="#top" aria-label="Match Predictor home"><span className="brandMark" aria-hidden="true">✦</span><span>match<span className="brandLight">predictor</span></span></a>
    <nav aria-label="Main navigation"><a href="#predictor">Predictor</a><a href="#methodology">Methodology</a></nav>
    <span className="projectTag">ICTAK DATA SCIENCE PROJECT</span>
  </div></header>;
}

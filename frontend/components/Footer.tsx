import Link from "next/link";

export default function Footer() {
  return (
    <footer className="bg-navy-950 text-slate-400 border-t border-navy-800 mt-16">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 grid grid-cols-1 md:grid-cols-3 gap-8 text-xs leading-relaxed">
        <div>
          <div className="text-sm font-bold text-white tracking-wide mb-2">
            GSR — Global Synchronisation Risk
          </div>
          <p>
            Understanding Global Energy Disruptions and Economic Vulnerability.
            An empirical, reproducible Python AI research platform backed by authentic
            World Bank Commodity Markets and WDI datasets.
          </p>
        </div>
        <div>
          <div className="font-semibold text-slate-200 uppercase tracking-wider mb-2">
            Explore Platform
          </div>
          <ul className="space-y-1.5">
            <li><Link href="/dashboard" className="hover:text-white">Global Intelligence Dashboard</Link></li>
            <li><Link href="/predict" className="hover:text-white">AI Prediction Laboratory</Link></li>
            <li><Link href="/verification" className="hover:text-white">Historical Verification</Link></li>
            <li><Link href="/evidence" className="hover:text-white">Research Evidence & Downloads</Link></li>
          </ul>
        </div>
        <div>
          <div className="font-semibold text-slate-200 uppercase tracking-wider mb-2">
            Research Integrity Notice
          </div>
          <p>
            All metrics and predictions are served live from persisted Ridge Regression
            pipelines via FastAPI. Correlations do not establish causation.
            Transportation (NV.SRV.TRAN.KN) and China Manufacturing (NV.IND.MANF.KN)
            are excluded where unavailable in World Bank WDI.
          </p>
        </div>
      </div>
    </footer>
  );
}

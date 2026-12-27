import { AlertCircle, AlertTriangle, Info, Loader2 } from "lucide-react";

export function KpiCard({
  label,
  value,
  sub,
}: {
  label: string;
  value: string;
  sub?: string;
}) {
  return (
    <div className="gsr-card p-4 sm:p-5 h-full flex flex-col justify-between">
      <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
        {label}
      </div>
      <div className="text-2xl font-bold text-navy-900 mt-1.5 tracking-tight">
        {value}
      </div>
      {sub && <div className="text-xs text-slate-500 mt-1.5 leading-snug">{sub}</div>}
    </div>
  );
}

export function PageHeader({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string;
  title: string;
  description: string;
}) {
  return (
    <div className="bg-gradient-to-br from-navy-900 via-navy-800 to-tealaccent-600 text-white rounded-2xl p-6 sm:p-8 mb-6 shadow-sm">
      <div className="text-[11px] font-semibold uppercase tracking-[0.14em] text-cyan-200 mb-1.5">
        {eyebrow}
      </div>
      <h1 className="text-2xl sm:text-3xl font-bold tracking-tight">{title}</h1>
      <p className="text-sm sm:text-[15px] text-slate-200 mt-2 max-w-3xl leading-relaxed">
        {description}
      </p>
    </div>
  );
}

export function LoadingState({ label = "Loading live research data from FastAPI backend..." }: { label?: string }) {
  return (
    <div className="gsr-card p-10 flex flex-col items-center justify-center text-slate-500 gap-3">
      <Loader2 className="h-6 w-6 animate-spin text-tealaccent-600" />
      <p className="text-sm">{label}</p>
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="rounded-xl border border-rose-200 bg-rose-50 text-rose-900 p-5 flex items-start gap-3">
      <AlertCircle className="h-5 w-5 text-rose-600 shrink-0 mt-0.5" />
      <div className="text-sm leading-relaxed">
        <div className="font-semibold mb-0.5">Unable to load backend data</div>
        <div>{message}</div>
      </div>
    </div>
  );
}

export function CautionBanner({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-amber-200 bg-amber-50 text-amber-950 px-4 py-3.5 flex items-start gap-3 text-sm mb-6">
      <AlertTriangle className="h-4 w-4 text-amber-600 shrink-0 mt-0.5" />
      <div>
        <span className="font-semibold">{title}: </span>
        {children}
      </div>
    </div>
  );
}

export function InfoBanner({
  title,
  children,
}: {
  title: string;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-cyan-200 bg-cyan-50/70 text-navy-900 px-4 py-3.5 flex items-start gap-3 text-sm mb-6">
      <Info className="h-4 w-4 text-tealaccent-600 shrink-0 mt-0.5" />
      <div>
        <span className="font-semibold">{title}: </span>
        {children}
      </div>
    </div>
  );
}

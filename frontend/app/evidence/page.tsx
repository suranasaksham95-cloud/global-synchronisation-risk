"use client";

import { useEffect, useState } from "react";
import { Download, FileText, Search } from "lucide-react";
import { apiGet, evidenceDownloadUrl, fmtBytes } from "@/lib/api";
import { ErrorState, InfoBanner, LoadingState, PageHeader } from "@/components/UI";

interface EvidenceFile {
  id: string;
  title: string;
  category: string;
  filename: string;
  media_type: string;
  size_bytes: number;
}

export default function EvidencePage() {
  const [files, setFiles] = useState<EvidenceFile[]>([]);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("ALL");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiGet<{ files: EvidenceFile[] }>("/api/evidence")
      .then((d) => setFiles(d.files))
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load evidence catalog"));
  }, []);

  if (error) return <ErrorState message={error} />;
  if (!files.length) return <LoadingState />;

  const categories = ["ALL", ...Array.from(new Set(files.map((f) => f.category)))];
  const filtered = files.filter((f) => {
    const matchCat = category === "ALL" || f.category === category;
    const q = query.trim().toLowerCase();
    const matchQ =
      !q ||
      f.title.toLowerCase().includes(q) ||
      f.filename.toLowerCase().includes(q) ||
      f.category.toLowerCase().includes(q);
    return matchCat && matchQ;
  });

  return (
    <div className="space-y-6">
      <PageHeader
        eyebrow="Research Evidence & Documentation"
        title="Downloadable Experimental Artefacts & Reports"
        description="Every file listed below is a genuine computed dataset, experimental comparison table, chart, or documentation report served via a strict backend allowlist."
      />

      <InfoBanner title="Public Read-Only Access">
        Visitors can inspect and download all permitted CSV tables, PNG visualisations, Markdown methodology reports, and the verified evidence ZIP bundle without modifying backend datasets or trained models.
      </InfoBanner>

      {/* Search & Filter */}
      <div className="gsr-card p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            placeholder="Search evidence files, metrics, reports..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            className="w-full pl-9 pr-3 py-2 border border-slate-300 rounded-lg text-sm"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
          {categories.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategory(cat)}
              className={`px-3 py-1.5 rounded-full text-xs font-medium transition-colors ${
                category === cat
                  ? "bg-navy-900 text-white"
                  : "bg-slate-100 text-slate-700 hover:bg-slate-200"
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* File List */}
      <div className="gsr-card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr>
                <th className="gsr-table-th">Evidence Document / Dataset</th>
                <th className="gsr-table-th">Category</th>
                <th className="gsr-table-th">Filename</th>
                <th className="gsr-table-th">Size</th>
                <th className="gsr-table-th text-right">Action</th>
              </tr>
            </thead>
            <tbody>
              {filtered.map((f) => (
                <tr key={f.id} className="hover:bg-slate-50/70">
                  <td className="gsr-table-td font-medium text-navy-900 flex items-center gap-2">
                    <FileText className="h-4 w-4 text-tealaccent-600 shrink-0" />
                    {f.title}
                  </td>
                  <td className="gsr-table-td">
                    <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-xs">
                      {f.category}
                    </span>
                  </td>
                  <td className="gsr-table-td font-mono text-xs text-slate-500">{f.filename}</td>
                  <td className="gsr-table-td text-xs text-slate-500">{fmtBytes(f.size_bytes)}</td>
                  <td className="gsr-table-td text-right">
                    <a
                      href={evidenceDownloadUrl(f.id)}
                      download={f.filename}
                      className="inline-flex items-center gap-1.5 text-xs font-semibold text-tealaccent-600 hover:text-navy-900"
                    >
                      <Download className="h-3.5 w-3.5" />
                      Download
                    </a>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

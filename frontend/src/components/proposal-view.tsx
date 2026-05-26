"use client";

import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { proposalsApi, type Proposal } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import { Download, Edit3, Save, RotateCcw, Eye } from "lucide-react";
import toast from "react-hot-toast";

interface Props {
  proposal: Proposal;
  onRefresh: () => void;
}

export default function ProposalView({ proposal, onRefresh }: Props) {
  const { token } = useAuth();
  const [editing, setEditing] = useState(false);
  const [markdown, setMarkdown] = useState(proposal.content_markdown);
  const [saving, setSaving] = useState(false);
  const [regenerating, setRegenerating] = useState(false);

  const save = async () => {
    if (!token) return;
    setSaving(true);
    try {
      await proposalsApi.update(token, proposal.project_id, {
        content_markdown: markdown,
      });
      toast.success("Proposal saved");
      setEditing(false);
      onRefresh();
    } catch {
      toast.error("Failed to save");
    } finally {
      setSaving(false);
    }
  };

  const regenerate = async () => {
    if (!token) return;
    setRegenerating(true);
    try {
      await proposalsApi.regenerate(token, proposal.project_id);
      toast.success("Regeneration started — refresh in a moment");
      onRefresh();
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : "Failed");
    } finally {
      setRegenerating(false);
    }
  };

  const downloadPdf = async () => {
    if (!token) return;
    try {
      const res = await fetch(proposalsApi.pdfUrl(proposal.project_id), {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error("Failed to generate PDF");
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${proposal.title.replace(/[^a-z0-9]/gi, "_")}_Proposal.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      toast.error("PDF download failed");
    }
  };

  return (
    <div className="space-y-4">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center gap-2">
        {!editing ? (
          <button
            onClick={() => setEditing(true)}
            className="flex items-center gap-1.5 rounded-md border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 dark:hover:bg-gray-800"
          >
            <Edit3 className="h-4 w-4" /> Edit
          </button>
        ) : (
          <>
            <button
              onClick={save}
              disabled={saving}
              className="flex items-center gap-1.5 rounded-md bg-indigo-600 px-3 py-1.5 text-sm text-white hover:bg-indigo-700 disabled:opacity-50"
            >
              <Save className="h-4 w-4" /> {saving ? "Saving…" : "Save"}
            </button>
            <button
              onClick={() => {
                setMarkdown(proposal.content_markdown);
                setEditing(false);
              }}
              className="flex items-center gap-1.5 rounded-md border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 dark:hover:bg-gray-800"
            >
              <Eye className="h-4 w-4" /> Cancel
            </button>
          </>
        )}

        <button
          onClick={regenerate}
          disabled={regenerating}
          className="flex items-center gap-1.5 rounded-md border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-50 disabled:opacity-50 dark:border-gray-700 dark:text-gray-300 dark:hover:bg-gray-800"
        >
          <RotateCcw className="h-4 w-4" />{" "}
          {regenerating ? "Regenerating…" : "Regenerate"}
        </button>

        <button
          onClick={downloadPdf}
          className="flex items-center gap-1.5 rounded-md border border-gray-300 px-3 py-1.5 text-sm text-gray-700 hover:bg-gray-50 dark:border-gray-700 dark:text-gray-300 dark:hover:bg-gray-800"
        >
          <Download className="h-4 w-4" /> PDF
        </button>
      </div>

      {/* Content */}
      <div className="rounded-xl border border-gray-200 bg-white shadow-sm dark:border-gray-800 dark:bg-gray-900">
        {editing ? (
          <textarea
            value={markdown}
            onChange={(e) => setMarkdown(e.target.value)}
            className="h-[70vh] w-full resize-none rounded-xl p-6 font-mono text-sm focus:outline-none dark:bg-gray-900 dark:text-gray-200"
          />
        ) : (
          <div className="prose prose-indigo dark:prose-invert max-w-none p-6">
            <ReactMarkdown>{proposal.content_markdown}</ReactMarkdown>
          </div>
        )}
      </div>
    </div>
  );
}

"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter, useParams } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import {
  projectsApi,
  transcriptsApi,
  proposalsApi,
  type Project,
  type Transcript,
  type Proposal,
} from "@/lib/api";
import Navbar from "@/components/navbar";
import ProposalView from "@/components/proposal-view";
import {
  ArrowLeft,
  Trash2,
  Loader2,
  AlertCircle,
  FileText,
} from "lucide-react";
import toast from "react-hot-toast";

export default function ProjectDetailPage() {
  const { token, loading: authLoading } = useAuth();
  const router = useRouter();
  const params = useParams();
  const projectId = params.id as string;

  const [project, setProject] = useState<Project | null>(null);
  const [transcript, setTranscript] = useState<Transcript | null>(null);
  const [proposal, setProposal] = useState<Proposal | null>(null);
  const [loading, setLoading] = useState(true);
  const [deleting, setDeleting] = useState(false);

  const fetchAll = useCallback(async () => {
    if (!token) return;
    try {
      const p = await projectsApi.get(token, projectId);
      setProject(p);

      // Only fetch transcript/proposal when the status indicates they may exist
      const hasTranscript = ["transcribed", "generating_proposal", "proposal_ready"].includes(p.status);
      const hasProposal = ["proposal_ready"].includes(p.status);

      if (hasTranscript) {
        try {
          setTranscript(await transcriptsApi.get(token, projectId));
        } catch {
          setTranscript(null);
        }
      } else {
        setTranscript(null);
      }

      if (hasProposal) {
        try {
          setProposal(await proposalsApi.get(token, projectId));
        } catch {
          setProposal(null);
        }
      } else {
        setProposal(null);
      }
    } finally {
      setLoading(false);
    }
  }, [token, projectId]);

  useEffect(() => {
    if (authLoading) return;
    if (!token) {
      router.replace("/login");
      return;
    }
    fetchAll();
  }, [token, authLoading, router, fetchAll]);

  // Poll for status changes while processing
  useEffect(() => {
    if (
      !project ||
      !["uploaded", "transcribing", "transcribed", "generating_proposal"].includes(
        project.status
      )
    )
      return;

    const interval = setInterval(fetchAll, 5000);
    return () => clearInterval(interval);
  }, [project, fetchAll]);

  const handleDelete = async () => {
    if (!token || !confirm("Delete this project and all its data?")) return;
    setDeleting(true);
    try {
      await projectsApi.delete(token, projectId);
      toast.success("Project deleted");
      router.push("/dashboard");
    } catch {
      toast.error("Delete failed");
      setDeleting(false);
    }
  };

  if (authLoading || loading) {
    return (
      <div className="flex min-h-screen items-center justify-center dark:bg-gray-950">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
      </div>
    );
  }

  if (!project) {
    return (
      <div className="flex min-h-screen items-center justify-center dark:bg-gray-950">
        <p className="text-gray-500 dark:text-gray-400">Project not found</p>
      </div>
    );
  }

  const isProcessing = [
    "uploaded",
    "transcribing",
    "transcribed",
    "generating_proposal",
  ].includes(project.status);

  return (
    <div className="min-h-screen dark:bg-gray-950">
      <Navbar />
      <main className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
        {/* Header */}
        <div className="mb-6 flex items-start justify-between">
          <div>
            <button
              onClick={() => router.push("/dashboard")}
              className="mb-2 flex items-center gap-1 text-sm text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
            >
              <ArrowLeft className="h-4 w-4" /> Back to Dashboard
            </button>
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">
              {project.title}
            </h1>
            <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
              {project.original_filename} ·{" "}
              {(project.file_size / (1024 * 1024)).toFixed(1)} MB
            </p>
          </div>
          <button
            onClick={handleDelete}
            disabled={deleting}
            className="flex items-center gap-1 rounded-md border border-red-200 px-3 py-1.5 text-sm text-red-600 hover:bg-red-50 disabled:opacity-50 dark:border-red-800 dark:text-red-400 dark:hover:bg-red-950"
          >
            <Trash2 className="h-4 w-4" />{" "}
            {deleting ? "Deleting…" : "Delete"}
          </button>
        </div>

        {/* Processing state */}
        {isProcessing && (
          <div className="mb-6 flex items-center gap-3 rounded-lg border border-blue-200 bg-blue-50 px-4 py-3 dark:border-blue-800 dark:bg-blue-950/50">
            <Loader2 className="h-5 w-5 animate-spin text-blue-600 dark:text-blue-400" />
            <div>
              <p className="text-sm font-medium text-blue-800 dark:text-blue-300">
                Processing your meeting recording…
              </p>
              <p className="text-xs text-blue-600 dark:text-blue-400">
                Status: {project.status.replace(/_/g, " ")} — this page
                auto-refreshes
              </p>
            </div>
          </div>
        )}

        {/* Error state */}
        {project.status === "failed" && (
          <div className="mb-6 flex items-start gap-3 rounded-lg border border-red-200 bg-red-50 px-4 py-3 dark:border-red-800 dark:bg-red-950/50">
            <AlertCircle className="mt-0.5 h-5 w-5 text-red-600 dark:text-red-400" />
            <div>
              <p className="text-sm font-medium text-red-800 dark:text-red-300">
                Processing failed
              </p>
              {project.error_message && (
                <p className="mt-1 text-xs text-red-600 dark:text-red-400">
                  {project.error_message}
                </p>
              )}
            </div>
          </div>
        )}

        {/* Transcript section */}
        {transcript && (
          <details className="mb-6 rounded-xl border border-gray-200 bg-white shadow-sm dark:border-gray-800 dark:bg-gray-900">
            <summary className="flex cursor-pointer items-center gap-2 px-5 py-3 text-sm font-medium text-gray-700 dark:text-gray-300">
              <FileText className="h-4 w-4" /> View Transcript
              {transcript.language && (
                <span className="ml-2 rounded bg-gray-100 px-1.5 py-0.5 text-xs text-gray-500 dark:bg-gray-800 dark:text-gray-400">
                  {transcript.language}
                </span>
              )}
            </summary>
            <div className="border-t px-5 py-4 dark:border-gray-800">
              <p className="whitespace-pre-wrap text-sm leading-relaxed text-gray-600 dark:text-gray-300">
                {transcript.content}
              </p>
            </div>
          </details>
        )}

        {/* Proposal */}
        {proposal ? (
          <ProposalView proposal={proposal} onRefresh={fetchAll} />
        ) : (
          !isProcessing &&
          project.status !== "failed" && (
            <div className="rounded-xl border border-gray-200 bg-white p-12 text-center shadow-sm dark:border-gray-800 dark:bg-gray-900">
              <p className="text-sm text-gray-500 dark:text-gray-400">
                No proposal generated yet.
              </p>
            </div>
          )
        )}
      </main>
    </div>
  );
}

"use client";

import Link from "next/link";
import type { Project } from "@/lib/api";
import {
  Clock,
  CheckCircle2,
  AlertCircle,
  Loader2,
  FileAudio,
} from "lucide-react";

const STATUS_CONFIG: Record<
  string,
  { label: string; color: string; icon: React.ReactNode }
> = {
  uploaded: {
    label: "Uploaded",
    color: "bg-gray-100 text-gray-700 dark:bg-gray-800 dark:text-gray-300",
    icon: <Clock className="h-3.5 w-3.5" />,
  },
  transcribing: {
    label: "Transcribing",
    color: "bg-blue-100 text-blue-700 dark:bg-blue-900/40 dark:text-blue-400",
    icon: <Loader2 className="h-3.5 w-3.5 animate-spin" />,
  },
  transcribed: {
    label: "Transcribed",
    color: "bg-yellow-100 text-yellow-700 dark:bg-yellow-900/40 dark:text-yellow-400",
    icon: <Clock className="h-3.5 w-3.5" />,
  },
  generating_proposal: {
    label: "Generating",
    color: "bg-purple-100 text-purple-700 dark:bg-purple-900/40 dark:text-purple-400",
    icon: <Loader2 className="h-3.5 w-3.5 animate-spin" />,
  },
  proposal_ready: {
    label: "Ready",
    color: "bg-green-100 text-green-700 dark:bg-green-900/40 dark:text-green-400",
    icon: <CheckCircle2 className="h-3.5 w-3.5" />,
  },
  failed: {
    label: "Failed",
    color: "bg-red-100 text-red-700 dark:bg-red-900/40 dark:text-red-400",
    icon: <AlertCircle className="h-3.5 w-3.5" />,
  },
};

function formatSize(bytes: number) {
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(0)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(iso: string) {
  return new Date(iso).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

interface Props {
  projects: Project[];
}

export default function ProjectList({ projects }: Props) {
  if (projects.length === 0) {
    return (
      <div className="rounded-xl border border-gray-200 bg-white p-12 text-center dark:border-gray-800 dark:bg-gray-900">
        <FileAudio className="mx-auto mb-3 h-10 w-10 text-gray-300 dark:text-gray-600" />
        <p className="text-sm text-gray-500 dark:text-gray-400">
          No projects yet. Upload a meeting recording to get started.
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {projects.map((p) => {
        const cfg = STATUS_CONFIG[p.status] || STATUS_CONFIG.uploaded;
        return (
          <Link
            key={p.id}
            href={`/projects/${p.id}`}
            className="flex items-center justify-between rounded-xl border border-gray-200 bg-white px-5 py-4 shadow-sm transition hover:shadow-md dark:border-gray-800 dark:bg-gray-900 dark:shadow-none dark:hover:border-gray-700"
          >
            <div className="min-w-0 flex-1">
              <h3 className="truncate font-medium text-gray-900 dark:text-white">{p.title}</h3>
              <p className="mt-0.5 text-xs text-gray-500 dark:text-gray-400">
                {p.original_filename} · {formatSize(p.file_size)} ·{" "}
                {formatDate(p.created_at)}
              </p>
            </div>

            <span
              className={`ml-4 flex items-center gap-1.5 whitespace-nowrap rounded-full px-2.5 py-1 text-xs font-medium ${cfg.color}`}
            >
              {cfg.icon}
              {cfg.label}
            </span>
          </Link>
        );
      })}
    </div>
  );
}

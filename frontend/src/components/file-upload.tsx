"use client";

import { useCallback, useState } from "react";
import { Upload, X, CheckCircle2 } from "lucide-react";
import { uploadsApi, type Project } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import toast from "react-hot-toast";

const ALLOWED = [
  "audio/mpeg",
  "audio/wav",
  "audio/x-wav",
  "audio/mp3",
  "video/mp4",
  "audio/mp4",
  "audio/x-m4a",
];

interface Props {
  onUploaded: (project: Project) => void;
}

export default function FileUpload({ onUploaded }: Props) {
  const { token } = useAuth();
  const [dragActive, setDragActive] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [file, setFile] = useState<File | null>(null);
  const [title, setTitle] = useState("");

  const handleFile = (f: File) => {
    if (!ALLOWED.includes(f.type)) {
      toast.error("Unsupported file type. Please upload MP3, WAV, or MP4.");
      return;
    }
    setFile(f);
    if (!title) setTitle(f.name.replace(/\.[^.]+$/, ""));
  };

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragActive(false);
      if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]);
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [title]
  );

  const submit = async () => {
    if (!file || !token) return;
    setUploading(true);
    setProgress(0);
    try {
      const project = await uploadsApi.upload(token, file, title || undefined, (pct) => {
        setProgress(pct);
      });
      toast.success("Upload complete — processing started!");
      onUploaded(project);
      setFile(null);
      setTitle("");
      setProgress(0);
    } catch (err: unknown) {
      toast.error(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="rounded-xl border border-gray-200 bg-white p-6 shadow-sm dark:border-gray-800 dark:bg-gray-900">
      <h2 className="mb-4 text-lg font-semibold text-gray-900 dark:text-white">
        Upload Meeting Recording
      </h2>

      {/* Drop zone */}
      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragActive(true);
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={handleDrop}
        className={`relative flex flex-col items-center justify-center rounded-lg border-2 border-dashed p-8 transition ${
          dragActive
            ? "border-indigo-500 bg-indigo-50 dark:bg-indigo-500/10"
            : "border-gray-300 bg-gray-50 dark:border-gray-700 dark:bg-gray-800/50"
        }`}
      >
        <Upload className="mb-2 h-8 w-8 text-gray-400 dark:text-gray-500" />
        <p className="text-sm text-gray-600 dark:text-gray-400">
          Drag &amp; drop your meeting file here, or{" "}
          <label className="cursor-pointer font-medium text-indigo-600 hover:text-indigo-500 dark:text-indigo-400">
            browse
            <input
              type="file"
              accept=".mp3,.wav,.mp4,.m4a"
              className="hidden"
              onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
            />
          </label>
        </p>
        <p className="mt-1 text-xs text-gray-400 dark:text-gray-500">MP3, WAV, MP4 — up to 500 MB</p>
      </div>

      {/* Selected file info */}
      {file && (
        <div className="mt-4 space-y-3">
          <div className="flex items-center justify-between rounded-md bg-gray-50 px-3 py-2 text-sm dark:bg-gray-800">
            <span className="truncate text-gray-700 dark:text-gray-300">{file.name}</span>
            <button onClick={() => setFile(null)}>
              <X className="h-4 w-4 text-gray-400 hover:text-gray-600 dark:hover:text-gray-300" />
            </button>
          </div>

          <input
            type="text"
            placeholder="Project title (optional)"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            className="w-full rounded-md border border-gray-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500 dark:border-gray-700 dark:bg-gray-800 dark:text-white dark:placeholder:text-gray-500"
          />

          <button
            onClick={submit}
            disabled={uploading}
            className="w-full rounded-md bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {uploading ? "Uploading…" : "Upload & Process"}
          </button>

          {/* Upload progress */}
          {uploading && (
            <div className="space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="text-gray-600 dark:text-gray-400">
                  {progress < 100 ? "Uploading file…" : "Processing…"}
                </span>
                <span className="font-medium text-indigo-600 dark:text-indigo-400">
                  {progress}%
                </span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-gray-200 dark:bg-gray-700">
                <div
                  className="h-full rounded-full bg-indigo-600 transition-all duration-300 ease-out"
                  style={{ width: `${progress}%` }}
                />
              </div>
              {progress === 100 && (
                <div className="flex items-center gap-1.5 text-xs text-green-600 dark:text-green-400">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Upload complete — server is processing your file
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth-context";
import { projectsApi, type Project } from "@/lib/api";
import Navbar from "@/components/navbar";
import FileUpload from "@/components/file-upload";
import ProjectList from "@/components/project-list";

export default function DashboardPage() {
  const { token, loading: authLoading } = useAuth();
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  const fetchProjects = useCallback(async () => {
    if (!token) return;
    try {
      const data = await projectsApi.list(token);
      setProjects(data.projects);
      setTotal(data.total);
    } finally {
      setLoading(false);
    }
  }, [token]);

  useEffect(() => {
    if (authLoading) return;
    if (!token) {
      router.replace("/login");
      return;
    }
    fetchProjects();
  }, [token, authLoading, router, fetchProjects]);

  const handleUploaded = (p: Project) => {
    setProjects((prev) => [p, ...prev]);
    setTotal((prev) => prev + 1);
  };

  if (authLoading || (!token && loading)) {
    return (
      <div className="flex min-h-screen items-center justify-center dark:bg-gray-950">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="min-h-screen dark:bg-gray-950">
      <Navbar />
      <main className="mx-auto max-w-4xl px-4 py-8 sm:px-6">
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Dashboard</h1>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            Upload meetings, generate proposals — {total} project
            {total !== 1 && "s"}
          </p>
        </div>

        <div className="grid gap-8 lg:grid-cols-[1fr_1.5fr]">
          <FileUpload onUploaded={handleUploaded} />
          <div>
            <h2 className="mb-4 text-lg font-semibold text-gray-900 dark:text-white">
              Your Projects
            </h2>
            {loading ? (
              <div className="flex justify-center py-12">
                <div className="h-6 w-6 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent" />
              </div>
            ) : (
              <ProjectList projects={projects} />
            )}
          </div>
        </div>
      </main>
    </div>
  );
}

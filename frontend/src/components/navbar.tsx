"use client";

import Link from "next/link";
import { useAuth } from "@/lib/auth-context";
import { LogOut, FileText, User } from "lucide-react";
import ThemeToggle from "@/components/theme-toggle";

export default function Navbar() {
  const { user, logout } = useAuth();

  return (
    <nav className="border-b border-gray-200 bg-white dark:border-gray-800 dark:bg-gray-900">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <Link href="/dashboard" className="flex items-center gap-2">
          <FileText className="h-6 w-6 text-indigo-600 dark:text-indigo-400" />
          <span className="text-lg font-bold text-gray-900 dark:text-white">
            AI Proposal Generator
          </span>
        </Link>

        <div className="flex items-center gap-3">
          <ThemeToggle />
          {user && (
            <>
              <div className="hidden items-center gap-2 text-sm text-gray-600 dark:text-gray-400 sm:flex">
                <User className="h-4 w-4" />
                {user.full_name}
              </div>
              <button
                onClick={logout}
                className="flex items-center gap-1 rounded-md px-3 py-1.5 text-sm text-gray-500 hover:bg-gray-100 hover:text-gray-700 dark:text-gray-400 dark:hover:bg-gray-800 dark:hover:text-gray-200"
              >
                <LogOut className="h-4 w-4" />
                Logout
              </button>
            </>
          )}
        </div>
      </div>
    </nav>
  );
}

import { create } from "zustand";
import { api, Job, JobStatus } from "@/api/client";

interface JobsState {
  jobs: Job[];
  total: number;
  page: number;
  loading: boolean;
  error: string | null;
  fetchJobs: (page?: number) => Promise<void>;
  removeJob: (id: string) => Promise<void>;
  updateJobLocal: (id: string, patch: Partial<Job>) => void;
}

export const useJobsStore = create<JobsState>((set, get) => ({
  jobs: [],
  total: 0,
  page: 1,
  loading: false,
  error: null,

  fetchJobs: async (page = 1) => {
    set({ loading: true, error: null });
    try {
      const data = await api.listJobs(page);
      set({ jobs: data.items, total: data.total, page: data.page, loading: false });
    } catch (e) {
      set({ error: e instanceof Error ? e.message : "Failed to load jobs", loading: false });
    }
  },

  removeJob: async (id: string) => {
    await api.deleteJob(id);
    set({ jobs: get().jobs.filter((j) => j.id !== id), total: Math.max(0, get().total - 1) });
  },

  updateJobLocal: (id, patch) => {
    set({
      jobs: get().jobs.map((j) => (j.id === id ? { ...j, ...patch } : j)),
    });
  },
}));

export function statusColor(status: JobStatus): string {
  switch (status) {
    case "completed":
      return "text-emerald-400";
    case "failed":
      return "text-red-400";
    case "processing":
    case "queued":
      return "text-amber-400";
    case "uploading":
      return "text-sky-400";
    default:
      return "text-slate-400";
  }
}

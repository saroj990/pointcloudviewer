import { create } from "zustand";

interface UploadState {
  file: File | null;
  jobId: string | null;
  progress: number;
  status: string;
  message: string;
  uploading: boolean;
  error: string | null;
  abortController: AbortController | null;
  setFile: (file: File | null) => void;
  setProgress: (progress: number, status?: string, message?: string) => void;
  setUploading: (uploading: boolean) => void;
  setJobId: (jobId: string | null) => void;
  setError: (error: string | null) => void;
  setAbortController: (controller: AbortController | null) => void;
  reset: () => void;
}

export const useUploadStore = create<UploadState>((set) => ({
  file: null,
  jobId: null,
  progress: 0,
  status: "idle",
  message: "",
  uploading: false,
  error: null,
  abortController: null,

  setFile: (file) => set({ file }),
  setProgress: (progress, status, message) =>
    set((s) => ({
      progress,
      status: status ?? s.status,
      message: message ?? s.message,
    })),
  setUploading: (uploading) => set({ uploading }),
  setJobId: (jobId) => set({ jobId }),
  setError: (error) => set({ error }),
  setAbortController: (abortController) => set({ abortController }),
  reset: () =>
    set({
      file: null,
      jobId: null,
      progress: 0,
      status: "idle",
      message: "",
      uploading: false,
      error: null,
      abortController: null,
    }),
}));

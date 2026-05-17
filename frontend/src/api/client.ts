const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

export type JobStatus =
  | "uploading"
  | "queued"
  | "processing"
  | "completed"
  | "failed"
  | "cancelled";

export interface Job {
  id: string;
  filename: string;
  original_name: string;
  upload_size: number;
  status: JobStatus;
  progress: number;
  created_at: string;
  updated_at: string;
  error_message?: string | null;
  processed_path?: string | null;
}

export interface JobList {
  items: Job[];
  total: number;
  page: number;
  page_size: number;
}

export interface Metadata {
  upload_id: string;
  bounds?: { min: number[]; max: number[] };
  epsg?: number | null;
  crs_wkt?: string | null;
  point_count?: number | null;
  min_elevation?: number | null;
  max_elevation?: number | null;
  rgb_available: boolean;
  has_intensity: boolean;
  density_estimate?: number | null;
  classifications?: Record<string, number> | null;
  file_size_bytes?: number | null;
  potree_url?: string | null;
}

export interface PointCloudManifest {
  job_id: string;
  metadata_url: string;
  octree_url: string;
  hierarchy_url: string;
  bounds?: { min: number[]; max: number[] };
  point_count?: number | null;
  status: string;
}

export interface UploadInitResponse {
  job_id: string;
  chunk_size: number;
  total_chunks: number;
  upload_url: string;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? body.message ?? res.statusText);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string }>("/health"),

  initUpload: (filename: string, fileSize: number, mimeType?: string) =>
    request<UploadInitResponse>("/api/upload/init", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        filename,
        file_size: fileSize,
        mime_type: mimeType,
      }),
    }),

  uploadChunk: async (jobId: string, index: number, chunk: Blob, signal?: AbortSignal) => {
    const res = await fetch(`${API_BASE}/api/upload/${jobId}/chunk/${index}`, {
      method: "PUT",
      body: chunk,
      signal,
    });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail ?? res.statusText);
    }
    return res.json();
  },

  completeUpload: (jobId: string) =>
    request(`/api/upload/${jobId}/complete`, { method: "POST" }),

  cancelUpload: (jobId: string) =>
    request(`/api/upload/${jobId}`, { method: "DELETE" }),

  getUploadStatus: (jobId: string) => request(`/api/upload/${jobId}/status`),

  listJobs: (page = 1, pageSize = 20) =>
    request<JobList>(`/api/jobs?page=${page}&page_size=${pageSize}`),

  getJob: (jobId: string) => request<Job>(`/api/job/${jobId}`),

  getMetadata: (jobId: string) => request<Metadata>(`/api/metadata/${jobId}`),

  getPointCloud: (jobId: string) => request<PointCloudManifest>(`/api/pointcloud/${jobId}`),

  deleteJob: (jobId: string) => request(`/api/job/${jobId}`, { method: "DELETE" }),

  wsUrl: (jobId: string) => {
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const host = API_BASE ? new URL(API_BASE).host : window.location.host;
    return `${proto}//${host}/ws/jobs/${jobId}`;
  },
};

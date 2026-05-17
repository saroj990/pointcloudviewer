import { useEffect } from "react";
import { Link } from "react-router-dom";
import { useJobsStore, statusColor } from "@/store/jobsStore";

function formatBytes(n: number) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 ** 2) return `${(n / 1024).toFixed(1)} KB`;
  if (n < 1024 ** 3) return `${(n / 1024 ** 2).toFixed(1)} MB`;
  return `${(n / 1024 ** 3).toFixed(2)} GB`;
}

export default function JobsDashboard() {
  const { jobs, total, loading, error, fetchJobs, removeJob } = useJobsStore();

  useEffect(() => {
    fetchJobs();
    const interval = setInterval(() => fetchJobs(), 5000);
    return () => clearInterval(interval);
  }, [fetchJobs]);

  return (
    <div className="max-w-6xl mx-auto px-6 py-12">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h2 className="text-2xl font-semibold">Jobs Dashboard</h2>
          <p className="text-slate-400 text-sm mt-1">{total} total jobs</p>
        </div>
        <button
          onClick={() => fetchJobs()}
          className="px-4 py-2 text-sm rounded-lg border border-surface-border hover:bg-surface-elevated"
        >
          Refresh
        </button>
      </div>

      {loading && jobs.length === 0 && (
        <p className="text-slate-400 text-center py-12">Loading jobs...</p>
      )}
      {error && (
        <p className="text-red-400 text-center py-4">{error}</p>
      )}

      <div className="overflow-hidden rounded-xl border border-surface-border">
        <table className="w-full text-sm">
          <thead className="bg-surface-elevated text-slate-400 text-left">
            <tr>
              <th className="px-4 py-3 font-medium">File</th>
              <th className="px-4 py-3 font-medium">Size</th>
              <th className="px-4 py-3 font-medium">Status</th>
              <th className="px-4 py-3 font-medium">Progress</th>
              <th className="px-4 py-3 font-medium">Created</th>
              <th className="px-4 py-3 font-medium">Actions</th>
            </tr>
          </thead>
          <tbody>
            {jobs.map((job) => (
              <tr key={job.id} className="border-t border-surface-border hover:bg-surface-elevated/50">
                <td className="px-4 py-3 font-medium truncate max-w-[200px]">{job.original_name}</td>
                <td className="px-4 py-3 text-slate-400">{formatBytes(job.upload_size)}</td>
                <td className={`px-4 py-3 capitalize ${statusColor(job.status)}`}>{job.status}</td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-2">
                    <div className="flex-1 h-1.5 bg-surface rounded-full max-w-[80px]">
                      <div
                        className="h-full bg-accent rounded-full"
                        style={{ width: `${job.progress}%` }}
                      />
                    </div>
                    <span className="font-mono text-xs">{job.progress.toFixed(0)}%</span>
                  </div>
                </td>
                <td className="px-4 py-3 text-slate-400">
                  {new Date(job.created_at).toLocaleString()}
                </td>
                <td className="px-4 py-3">
                  <div className="flex gap-2">
                    {job.status === "completed" && (
                      <Link
                        to={`/viewer/${job.id}`}
                        className="text-accent hover:underline text-xs"
                      >
                        View
                      </Link>
                    )}
                    <button
                      onClick={() => removeJob(job.id)}
                      className="text-red-400 hover:underline text-xs"
                    >
                      Delete
                    </button>
                  </div>
                </td>
              </tr>
            ))}
            {!loading && jobs.length === 0 && (
              <tr>
                <td colSpan={6} className="px-4 py-12 text-center text-slate-500">
                  No jobs yet. Upload a LAZ file to get started.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

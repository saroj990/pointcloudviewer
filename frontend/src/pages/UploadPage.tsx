import { useCallback, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "@/api/client";
import { useUploadStore } from "@/store/uploadStore";

const CHUNK_FALLBACK = 16 * 1024 * 1024;

export default function UploadPage() {
  const navigate = useNavigate();
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragOver, setDragOver] = useState(false);
  const {
    file,
    jobId,
    progress,
    status,
    message,
    uploading,
    error,
    setFile,
    setProgress,
    setUploading,
    setJobId,
    setError,
    setAbortController,
    reset,
  } = useUploadStore();

  const validateFile = (f: File) => {
    const ext = f.name.toLowerCase();
    if (!ext.endsWith(".laz") && !ext.endsWith(".las")) {
      throw new Error("Only .laz and .las files are supported.");
    }
  };

  const uploadResumable = useCallback(
    async (selected: File) => {
      validateFile(selected);
      reset();
      setFile(selected);
      setUploading(true);
      setError(null);

      const controller = new AbortController();
      setAbortController(controller);

      try {
        const init = await api.initUpload(selected.name, selected.size, selected.type);
        setJobId(init.job_id);

        const chunkSize = init.chunk_size || CHUNK_FALLBACK;
        const totalChunks = init.total_chunks;
        let uploaded = 0;

        for (let i = 0; i < totalChunks; i++) {
          if (controller.signal.aborted) {
            await api.cancelUpload(init.job_id).catch(() => undefined);
            throw new Error("Upload cancelled");
          }
          const start = i * chunkSize;
          const end = Math.min(start + chunkSize, selected.size);
          const chunk = selected.slice(start, end);
          await api.uploadChunk(init.job_id, i, chunk, controller.signal);
          uploaded++;
          const pct = Math.round((uploaded / totalChunks) * 95);
          setProgress(pct, "uploading", `Chunk ${uploaded}/${totalChunks}`);
        }

        setProgress(98, "uploading", "Finalizing...");
        await api.completeUpload(init.job_id);
        setProgress(100, "queued", "Queued for processing");
        connectWs(init.job_id);
      } catch (e) {
        setError(e instanceof Error ? e.message : "Upload failed");
        setUploading(false);
      }
    },
    [reset, setFile, setUploading, setError, setAbortController, setJobId, setProgress],
  );

  const connectWs = (id: string) => {
    const ws = new WebSocket(api.wsUrl(id));
    ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data);
        setProgress(data.progress ?? 0, data.status, data.message);
        if (data.status === "completed") {
          setUploading(false);
          ws.close();
        }
        if (data.status === "failed") {
          setError(data.message || "Processing failed");
          setUploading(false);
          ws.close();
        }
      } catch {
        /* ignore */
      }
    };
  };

  const onDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const f = e.dataTransfer.files[0];
      if (f) uploadResumable(f);
    },
    [uploadResumable],
  );

  const cancel = async () => {
    useUploadStore.getState().abortController?.abort();
    if (jobId) await api.cancelUpload(jobId).catch(() => undefined);
    reset();
  };

  return (
    <div className="max-w-3xl mx-auto px-6 py-12">
      <h2 className="text-2xl font-semibold mb-2">Upload LiDAR</h2>
      <p className="text-slate-400 mb-8">
        Drag and drop a <code className="text-sky-300">.laz</code> file. Large files use resumable
        chunked uploads.
      </p>

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={onDrop}
        onClick={() => inputRef.current?.click()}
        className={`border-2 border-dashed rounded-2xl p-16 text-center cursor-pointer transition-all ${
          dragOver
            ? "border-accent bg-accent/10"
            : "border-surface-border hover:border-slate-500 bg-surface-elevated/50"
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".laz,.las"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) uploadResumable(f);
          }}
        />
        <p className="text-lg font-medium mb-2">Drop your LAZ file here</p>
        <p className="text-sm text-slate-400">or click to browse</p>
        {file && <p className="mt-4 text-sm text-slate-300">{file.name}</p>}
      </div>

      {(uploading || progress > 0) && (
        <div className="mt-8 p-6 rounded-xl bg-surface-elevated border border-surface-border">
          <div className="flex justify-between text-sm mb-2">
            <span className="capitalize text-slate-300">{status}</span>
            <span className="font-mono">{progress.toFixed(0)}%</span>
          </div>
          <div className="h-2 bg-surface rounded-full overflow-hidden">
            <div
              className="h-full bg-accent transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
          {message && <p className="mt-2 text-xs text-slate-400">{message}</p>}
          <div className="mt-4 flex gap-3">
            {uploading && (
              <button
                onClick={cancel}
                className="px-4 py-2 text-sm rounded-lg border border-surface-border hover:bg-surface"
              >
                Cancel
              </button>
            )}
            {status === "completed" && jobId && (
              <button
                onClick={() => navigate(`/viewer/${jobId}`)}
                className="px-4 py-2 text-sm rounded-lg bg-accent hover:bg-accent-hover"
              >
                Open Viewer
              </button>
            )}
          </div>
        </div>
      )}

      {error && (
        <div className="mt-4 p-4 rounded-lg bg-red-500/10 border border-red-500/30 text-red-300 text-sm">
          {error}
        </div>
      )}
    </div>
  );
}

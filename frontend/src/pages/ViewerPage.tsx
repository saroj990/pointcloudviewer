import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api, Metadata, PointCloudManifest } from "@/api/client";
import PointCloudScene, { ViewerSettings } from "@/components/viewer/PointCloudScene";
import ViewerControls from "@/components/viewer/ViewerControls";
import StatsOverlay from "@/components/viewer/StatsOverlay";
import * as THREE from "three";

const defaultSettings: ViewerSettings = {
  pointBudget: 750_000,
  pointSize: 1.2,
  colorMode: "elevation",
  showBoundingBox: false,
  clipEnabled: false,
  clipHeight: 0,
  hiddenClassifications: new Set(),
};

export default function ViewerPage() {
  const { jobId } = useParams<{ jobId: string }>();
  const [manifest, setManifest] = useState<PointCloudManifest | null>(null);
  const [metadata, setMetadata] = useState<Metadata | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [settings, setSettings] = useState<ViewerSettings>(defaultSettings);
  const [fps, setFps] = useState(0);
  const [loadProgress, setLoadProgress] = useState(0);
  const [loading, setLoading] = useState(true);
  const [measureMode, setMeasureMode] = useState(false);
  const [measurePoints, setMeasurePoints] = useState<{ x: number; y: number; z: number }[]>([]);
  const [sceneKey, setSceneKey] = useState(0);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    if (!jobId) return;
    setLoading(true);
    Promise.all([api.getPointCloud(jobId), api.getMetadata(jobId).catch(() => null)])
      .then(([m, meta]) => {
        if (m.status !== "completed") {
          setError(`Job is not ready (status: ${m.status})`);
          return;
        }
        setManifest(m);
        setMetadata(meta);
        if (meta?.min_elevation != null) {
          setSettings((s) => ({ ...s, clipHeight: meta.min_elevation ?? 0 }));
        }
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load"))
      .finally(() => setLoading(false));
  }, [jobId]);

  const onSettingsChange = useCallback((patch: Partial<ViewerSettings>) => {
    setSettings((s) => ({ ...s, ...patch }));
  }, []);

  const onMeasurePoint = useCallback((point: THREE.Vector3) => {
    setMeasurePoints((prev) => {
      const next = [...prev, { x: point.x, y: point.y, z: point.z }];
      return next.slice(-2);
    });
  }, []);

  const resetCamera = () => setSceneKey((k) => k + 1);

  const handleLoadProgress = useCallback((p: number) => {
    setLoadProgress(p);
    setLoading(p < 100 && p >= 0);
  }, []);

  const handleLoadError = useCallback((msg: string | null) => {
    setLoadError(msg);
  }, []);

  const handleFps = useCallback((value: number) => {
    setFps(value);
  }, []);

  if (!jobId) return <p className="p-8">Missing job ID</p>;

  return (
    <div className="h-[calc(100vh-73px)] flex flex-col">
      <div className="px-6 py-3 border-b border-surface-border flex items-center gap-4 bg-surface-elevated/50">
        <Link to="/jobs" className="text-sm text-accent hover:underline">
          ← Jobs
        </Link>
        <span className="text-sm text-slate-400 font-mono">{jobId}</span>
      </div>

      {error && (
        <p className="p-8 text-red-400">{error}</p>
      )}

      {!error && manifest && (
        <div className="flex flex-1 min-h-0">
          <div className="flex-1 relative">
            <StatsOverlay
              fps={fps}
              loadProgress={loadProgress}
              loading={loading}
              measurePoints={measurePoints}
            />
            <PointCloudScene
              key={sceneKey}
              manifest={manifest}
              metadata={metadata}
              settings={settings}
              onLoadProgress={handleLoadProgress}
              onLoadError={handleLoadError}
              onFps={handleFps}
              measureMode={measureMode}
              onMeasurePoint={onMeasurePoint}
            />
            {loadError && (
              <div className="absolute bottom-4 left-4 right-4 z-20 p-4 rounded-lg bg-red-500/15 border border-red-500/40 text-red-300 text-sm">
                Viewer error: {loadError}
              </div>
            )}
          </div>
          <ViewerControls
            settings={settings}
            onChange={onSettingsChange}
            metadata={metadata}
            measureMode={measureMode}
            onMeasureModeChange={(v) => {
              setMeasureMode(v);
              if (!v) setMeasurePoints([]);
            }}
            onResetCamera={resetCamera}
          />
        </div>
      )}

      {loading && !manifest && !error && (
        <p className="p-8 text-slate-400 text-center">Loading point cloud...</p>
      )}
    </div>
  );
}

interface Props {
  fps: number;
  loadProgress: number;
  loading: boolean;
  measurePoints: { x: number; y: number; z: number }[];
}

export default function StatsOverlay({ fps, loadProgress, loading, measurePoints }: Props) {
  let distance: number | null = null;
  if (measurePoints.length >= 2) {
    const a = measurePoints[0];
    const b = measurePoints[1];
    distance = Math.sqrt((b.x - a.x) ** 2 + (b.y - a.y) ** 2 + (b.z - a.z) ** 2);
  }

  return (
    <div className="absolute top-4 left-4 z-10 font-mono text-xs space-y-1 pointer-events-none">
      <div className="px-3 py-2 rounded-lg bg-black/60 backdrop-blur border border-surface-border">
        <p className="text-emerald-400">FPS: {fps}</p>
        {loading && (
          <p className="text-sky-300">Loading: {loadProgress < 0 ? "error" : `${loadProgress}%`}</p>
        )}
        {distance !== null && <p className="text-amber-300">Distance: {distance.toFixed(3)} m</p>}
        {measurePoints.length > 0 && (
          <p className="text-slate-400">Points: {measurePoints.length}/2</p>
        )}
      </div>
    </div>
  );
}

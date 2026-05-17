import type { ViewerSettings } from "./PointCloudScene";
import type { Metadata } from "@/api/client";

interface Props {
  settings: ViewerSettings;
  onChange: (patch: Partial<ViewerSettings>) => void;
  metadata: Metadata | null;
  measureMode: boolean;
  onMeasureModeChange: (v: boolean) => void;
  onResetCamera: () => void;
}

export default function ViewerControls({
  settings,
  onChange,
  metadata,
  measureMode,
  onMeasureModeChange,
  onResetCamera,
}: Props) {
  const classifications = metadata?.classifications ?? {};

  return (
    <aside className="w-80 shrink-0 border-l border-surface-border bg-surface-elevated/95 p-5 overflow-y-auto">
      <h3 className="font-semibold mb-4">Viewer Controls</h3>

      <label className="block text-xs text-slate-400 mb-1">Point budget</label>
      <input
        type="range"
        min={500_000}
        max={5_000_000}
        step={100_000}
        value={settings.pointBudget}
        onChange={(e) => onChange({ pointBudget: Number(e.target.value) })}
        className="w-full mb-4"
      />
      <p className="text-xs font-mono text-slate-500 mb-4">
        {(settings.pointBudget / 1_000_000).toFixed(1)}M points
      </p>

      <label className="block text-xs text-slate-400 mb-1">Point size</label>
      <input
        type="range"
        min={0.5}
        max={4}
        step={0.1}
        value={settings.pointSize}
        onChange={(e) => onChange({ pointSize: Number(e.target.value) })}
        className="w-full mb-4"
      />

      <label className="block text-xs text-slate-400 mb-1">Color mode</label>
      <select
        value={settings.colorMode}
        onChange={(e) =>
          onChange({ colorMode: e.target.value as ViewerSettings["colorMode"] })
        }
        className="w-full mb-4 bg-surface border border-surface-border rounded-lg px-3 py-2 text-sm"
      >
        <option value="elevation">Elevation</option>
        <option value="rgb" disabled={!metadata?.rgb_available}>
          RGB
        </option>
        <option value="classification">Classification</option>
      </select>

      <label className="flex items-center gap-2 text-sm mb-3">
        <input
          type="checkbox"
          checked={settings.showBoundingBox}
          onChange={(e) => onChange({ showBoundingBox: e.target.checked })}
        />
        Show bounding box
      </label>

      <label className="flex items-center gap-2 text-sm mb-3">
        <input
          type="checkbox"
          checked={settings.clipEnabled}
          onChange={(e) => onChange({ clipEnabled: e.target.checked })}
        />
        Elevation clipping
      </label>
      {settings.clipEnabled && (
        <input
          type="range"
          min={0}
          max={metadata?.max_elevation ?? 1000}
          value={settings.clipHeight}
          onChange={(e) => onChange({ clipHeight: Number(e.target.value) })}
          className="w-full mb-4"
        />
      )}

      <label className="flex items-center gap-2 text-sm mb-4">
        <input
          type="checkbox"
          checked={measureMode}
          onChange={(e) => onMeasureModeChange(e.target.checked)}
        />
        Measurement tool
      </label>

      <button
        onClick={onResetCamera}
        className="w-full py-2 text-sm rounded-lg border border-surface-border hover:bg-surface mb-6"
      >
        Reset camera
      </button>

      {Object.keys(classifications).length > 0 && (
        <>
          <h4 className="text-xs font-semibold text-slate-400 uppercase mb-2">Classifications</h4>
          <div className="space-y-1 max-h-40 overflow-y-auto">
            {Object.entries(classifications).map(([cls, count]) => (
              <label key={cls} className="flex items-center gap-2 text-xs">
                <input
                  type="checkbox"
                  checked={!settings.hiddenClassifications.has(Number(cls))}
                  onChange={() => {
                    const next = new Set(settings.hiddenClassifications);
                    const n = Number(cls);
                    if (next.has(n)) next.delete(n);
                    else next.add(n);
                    onChange({ hiddenClassifications: next });
                  }}
                />
                Class {cls} ({count.toLocaleString()})
              </label>
            ))}
          </div>
        </>
      )}

      {metadata && (
        <div className="mt-6 pt-4 border-t border-surface-border text-xs text-slate-400 space-y-1">
          <p>Points: {metadata.point_count?.toLocaleString() ?? "—"}</p>
          <p>EPSG: {metadata.epsg ?? "unknown"}</p>
          <p>
            Elevation: {metadata.min_elevation?.toFixed(2)} – {metadata.max_elevation?.toFixed(2)} m
          </p>
        </div>
      )}
    </aside>
  );
}

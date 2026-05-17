import { useEffect, useRef } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import {
  ClipMode,
  PointCloudOctree,
  PointColorType,
  PointSizeType,
  Potree,
} from "@pnext/three-loader";
import type { Metadata, PointCloudManifest } from "@/api/client";

export interface ViewerSettings {
  pointBudget: number;
  pointSize: number;
  colorMode: "elevation" | "rgb" | "classification";
  showBoundingBox: boolean;
  clipEnabled: boolean;
  clipHeight: number;
  hiddenClassifications: Set<number>;
}

interface SceneProps {
  manifest: PointCloudManifest;
  metadata: Metadata | null;
  settings: ViewerSettings;
  onLoadProgress: (pct: number) => void;
  onLoadError: (message: string | null) => void;
  onFps: (fps: number) => void;
  measureMode: boolean;
  onMeasurePoint: (point: THREE.Vector3) => void;
}

function resolvePotreeUrl(relative: string, metadataUrl: string): string {
  if (relative.startsWith("http://") || relative.startsWith("https://")) {
    return relative;
  }
  if (relative.startsWith("/")) {
    return relative;
  }
  const base = metadataUrl.replace(/metadata\.json$/i, "");
  return `${base}${relative}`;
}

function framePointCloud(
  pco: PointCloudOctree,
  camera: THREE.Camera,
  controls: OrbitControlsImpl | null,
) {
  pco.moveToOrigin();
  pco.updateMatrixWorld(true);

  const box = pco.getBoundingBoxWorld();
  const center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3()).length();
  const distance = Math.max(size * 1.5, 10);

  camera.position.set(center.x + distance, center.y + distance, center.z + distance);
  if (camera instanceof THREE.PerspectiveCamera) {
    camera.lookAt(center);
    camera.near = Math.max(distance / 1000, 0.01);
    camera.far = Math.max(distance * 20, 1000);
    camera.updateProjectionMatrix();
  }

  if (controls) {
    controls.target.copy(center);
    controls.minDistance = size * 0.01;
    controls.maxDistance = size * 20;
    controls.update();
  }
}

function PointCloudLoader({
  manifest,
  metadata,
  settings,
  onLoadProgress,
  onLoadError,
  onFps,
  measureMode,
  onMeasurePoint,
}: SceneProps) {
  const { camera, gl, scene } = useThree();
  const controls = useThree((state) => state.controls) as OrbitControlsImpl | null;

  const potreeRef = useRef<Potree | null>(null);
  const cloudRef = useRef<PointCloudOctree | null>(null);
  const frameCount = useRef(0);
  const lastTime = useRef(performance.now());
  const raycaster = useRef(new THREE.Raycaster());

  const settingsRef = useRef(settings);
  const metadataRef = useRef(metadata);
  const onLoadProgressRef = useRef(onLoadProgress);
  const onLoadErrorRef = useRef(onLoadError);
  const onFpsRef = useRef(onFps);
  const onMeasurePointRef = useRef(onMeasurePoint);

  settingsRef.current = settings;
  metadataRef.current = metadata;
  onLoadProgressRef.current = onLoadProgress;
  onLoadErrorRef.current = onLoadError;
  onFpsRef.current = onFps;
  onMeasurePointRef.current = onMeasurePoint;

  useEffect(() => {
    Potree.maxLoaderWorkers = 2;

    const potree = new Potree("v2");
    potreeRef.current = potree;
    potree.pointBudget = settingsRef.current.pointBudget;

    const metadataUrl = manifest.metadata_url;
    const getUrl = (relative: string) => resolvePotreeUrl(relative, metadataUrl);

    let cancelled = false;
    onLoadProgressRef.current(5);
    onLoadErrorRef.current(null);

    potree
      .loadPointCloud(metadataUrl, getUrl, undefined, false, 500_000)
      .then((pco) => {
        if (cancelled) {
          pco.dispose();
          return;
        }
        scene.add(pco);
        cloudRef.current = pco;

        const meta = metadataRef.current;
        const mat = pco.material;
        mat.size = settingsRef.current.pointSize;
        mat.pointSizeType = PointSizeType.ADAPTIVE;
        mat.pointColorType = meta?.rgb_available
          ? PointColorType.RGB
          : PointColorType.ELEVATION;

        framePointCloud(pco, camera, controls);
        onLoadProgressRef.current(100);
      })
      .catch((err: unknown) => {
        console.error("Failed to load point cloud", err);
        onLoadErrorRef.current(
          err instanceof Error ? err.message : "Failed to load point cloud",
        );
        onLoadProgressRef.current(-1);
      });

    return () => {
      cancelled = true;
      if (cloudRef.current) {
        scene.remove(cloudRef.current);
        cloudRef.current.dispose();
        cloudRef.current = null;
      }
      potreeRef.current = null;
    };
    // Load once per manifest URL only — unstable deps caused reload loops and GPU OOM (Chrome Aw Snap).
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [manifest.metadata_url]);

  useEffect(() => {
    const pco = cloudRef.current;
    if (!pco) return;
    const mat = pco.material;
    const meta = metadataRef.current;
    mat.size = settings.pointSize;
    pco.showBoundingBox = settings.showBoundingBox;

    switch (settings.colorMode) {
      case "elevation":
        mat.pointColorType = PointColorType.ELEVATION;
        break;
      case "classification":
        mat.pointColorType = PointColorType.CLASSIFICATION;
        break;
      default:
        mat.pointColorType = meta?.rgb_available ? PointColorType.RGB : PointColorType.ELEVATION;
    }

    if (settings.clipEnabled && meta?.bounds) {
      const z = meta.bounds.min[2] + settings.clipHeight;
      const box = new THREE.Box3(
        new THREE.Vector3(-1e7, -1e7, -1e7),
        new THREE.Vector3(1e7, 1e7, z),
      );
      const matrix = new THREE.Matrix4();
      mat.clipMode = ClipMode.CLIP_OUTSIDE;
      mat.setClipBoxes([
        {
          box,
          matrix,
          inverse: matrix.clone().invert(),
          position: new THREE.Vector3(),
        },
      ]);
    } else {
      mat.clipMode = ClipMode.DISABLED;
      mat.setClipBoxes([]);
    }
  }, [settings, metadata]);

  useEffect(() => {
    if (potreeRef.current) {
      potreeRef.current.pointBudget = settings.pointBudget;
    }
  }, [settings.pointBudget]);

  useFrame(() => {
    const potree = potreeRef.current;
    const pco = cloudRef.current;
    if (!potree || !pco) return;

    potree.updatePointClouds([pco], camera, gl);

    frameCount.current++;
    const now = performance.now();
    if (now - lastTime.current >= 1000) {
      onFpsRef.current(frameCount.current);
      frameCount.current = 0;
      lastTime.current = now;
    }
  });

  useEffect(() => {
    if (!measureMode) return;
    const onClick = (e: MouseEvent) => {
      const pco = cloudRef.current;
      if (!pco) return;
      const rect = gl.domElement.getBoundingClientRect();
      const mouse = new THREE.Vector2(
        ((e.clientX - rect.left) / rect.width) * 2 - 1,
        -((e.clientY - rect.top) / rect.height) * 2 + 1,
      );
      raycaster.current.setFromCamera(mouse, camera);
      const pick = Potree.pick([pco], gl, camera, raycaster.current.ray, {});
      if (pick?.position) {
        onMeasurePointRef.current(pick.position.clone());
      }
    };
    gl.domElement.addEventListener("click", onClick);
    return () => gl.domElement.removeEventListener("click", onClick);
  }, [measureMode, camera, gl]);

  return null;
}

export default function PointCloudScene(props: SceneProps) {
  return (
    <Canvas
      camera={{ fov: 60, near: 0.1, far: 100_000, position: [0, 0, 100] }}
      dpr={[1, 1.5]}
      gl={{
        antialias: false,
        alpha: false,
        powerPreference: "high-performance",
        stencil: false,
      }}
      onCreated={({ scene, gl }) => {
        scene.background = new THREE.Color(0x0f1419);
        gl.setPixelRatio(Math.min(window.devicePixelRatio, 1.5));
      }}
    >
      <ambientLight intensity={0.6} />
      <directionalLight position={[100, 200, 100]} intensity={0.8} />
      <OrbitControls makeDefault enableDamping dampingFactor={0.1} />
      <PointCloudLoader {...props} />
    </Canvas>
  );
}

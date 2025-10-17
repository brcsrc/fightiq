"use client";
import { useMemo, useState } from "react";
import {
  GoogleMap,
  Polyline,
  MarkerF,
  InfoWindowF,
  useJsApiLoader,
} from "@react-google-maps/api";

type LatLng = google.maps.LatLngLiteral;

type HRZones = {
  /** bpm cut points: Z1 < z2 <= Z2 < z3 <= Z3 < z4 <= Z4 < z5 <= Z5 */
  z2: number;
  z3: number;
  z4: number;
  z5: number;
};

type Props = {
  /** Encoded fallback polyline (used if no latlng stream) */
  polyline?: string | null;
  /** Optional precise stream points */
  latlng?: Array<[number, number]>;
  /** HR stream aligned to latlng/time if present */
  heartrate?: number[];
  /** Seconds since start (for tooltip + optional segment merging) */
  time?: number[];
  /** Exact athlete zone cut points; if provided, colors match Time-in-Zone palette */
  hrZones?: HRZones;
  /** Ignore color changes shorter than this many seconds (optional) */
  minSegmentSec?: number;
  /** Smooth HR with moving average window size (points) (optional) */
  smoothWindow?: number;
  height?: number;
};

export default function RouteMap({
  polyline,
  latlng,
  heartrate,
  time,
  hrZones,
  minSegmentSec = 0,
  smoothWindow = 0,
  height = 320,
}: Props) {
  const { isLoaded } = useJsApiLoader({
    id: "fightiq-map",
    googleMapsApiKey: process.env.NEXT_PUBLIC_GOOGLE_MAPS_API_KEY || "",
    libraries: ["geometry"],
  });

  // --- Base path: prefer stream lat/lng, else decode polyline ---
  const basePath: LatLng[] = useMemo(() => {
    if (!isLoaded) return [];

    if (latlng?.length) return latlng.map(([lat, lng]) => ({ lat, lng }));

    if (polyline && polyline.length > 0) {
      const decoded =
        (window.google.maps.geometry.encoding.decodePath(polyline) as
          | google.maps.LatLng[]
          | google.maps.MVCArray<google.maps.LatLng>);
      const list: google.maps.LatLng[] = Array.isArray(decoded)
        ? decoded
        : decoded.getArray();
      return list.map((p) => ({ lat: p.lat(), lng: p.lng() }));
    }
    return [];
  }, [isLoaded, latlng, polyline]);

  const bounds = useMemo(() => {
    if (!isLoaded || basePath.length === 0) return null;
    const b = new window.google.maps.LatLngBounds();
    basePath.forEach((p) => b.extend(p));
    return b;
  }, [isLoaded, basePath]);

  // --- Helpers: smoothing + zone/color mapping ---
  const smooth = (arr: number[], k: number) => {
    if (!k || k <= 1) return arr;
    const half = Math.floor(k / 2);
    const out = new Array(arr.length).fill(0);
    for (let i = 0; i < arr.length; i++) {
      let s = 0,
        n = 0;
      for (let j = i - half; j <= i + half; j++) {
        if (j >= 0 && j < arr.length && Number.isFinite(arr[j])) {
          s += arr[j];
          n++;
        }
      }
      out[i] = n ? s / n : arr[i];
    }
    return out;
  };

  const ZCOLORS = {
    Z1: "#0ea5e9", // sky-500
    Z2: "#10b981", // emerald-500
    Z3: "#f59e0b", // yellow-500
    Z4: "#fb923c", // orange-400
    Z5: "#ef4444", // red-500
  } as const;

  const colorForHR = (v: number, cuts?: HRZones) => {
    if (!Number.isFinite(v)) return ZCOLORS.Z1;
    if (cuts) {
      if (v < cuts.z2) return ZCOLORS.Z1;
      if (v < cuts.z3) return ZCOLORS.Z2;
      if (v < cuts.z4) return ZCOLORS.Z3;
      if (v < cuts.z5) return ZCOLORS.Z4;
      return ZCOLORS.Z5;
    }
    // Percentile fallback (no zones provided)
    return ZCOLORS.Z1; // placeholder; replaced below where we have percentiles
  };

  // --- Build colored segments ---
  const segments = useMemo(() => {
    if (basePath.length < 2 || !heartrate || heartrate.length < 2) {
      return [{ color: "#38bdf8", path: basePath }]; // sky-400 fallback
    }

    const n = Math.min(basePath.length, heartrate.length, time?.length ?? Infinity);
    const path = basePath.slice(0, n);
    let hr = heartrate.slice(0, n).map((v) => (Number.isFinite(v) ? (v as number) : 0));
    if (smoothWindow > 1) hr = smooth(hr, smoothWindow);

    // If no hrZones provided, compute percentile thresholds for relative coloring
    let thresholds: HRZones | undefined = hrZones;
    if (!thresholds) {
      const sorted = [...hr].sort((a, b) => a - b);
      const pick = (p: number) => sorted[Math.floor(p * (sorted.length - 1))] ?? 0;
      thresholds = {
        z2: pick(0.20),
        z3: pick(0.40),
        z4: pick(0.60),
        z5: pick(0.80),
      };
    }

    const colors = hr.map((v) => colorForHR(v, thresholds));

    // Group consecutive points by color; optionally merge very short segments
    const out: { color: string; path: LatLng[]; startIdx: number; endIdx: number }[] = [];
    let curColor = colors[0];
    let curPath: LatLng[] = [path[0]];
    let curStart = 0;

    for (let i = 1; i < path.length; i++) {
      const c = colors[i];
      curPath.push(path[i]);
      if (c !== curColor) {
        out.push({ color: curColor, path: curPath, startIdx: curStart, endIdx: i - 1 });
        curColor = c;
        curPath = [path[i]];
        curStart = i;
      }
    }
    if (curPath.length) out.push({ color: curColor, path: curPath, startIdx: curStart, endIdx: path.length - 1 });

    if (minSegmentSec > 0 && time && time.length >= n) {
      // Merge segments with duration below threshold into neighbors
      const merged: typeof out = [];
      for (let i = 0; i < out.length; i++) {
        const seg = out[i];
        const dur = time[seg.endIdx] - time[seg.startIdx];
        if (dur < minSegmentSec && merged.length > 0 && i < out.length - 1) {
          // merge into the closer neighbor by color match, else append to prev
          const prev = merged[merged.length - 1];
          const next = out[i + 1];
          if (prev.color === next.color) {
            // stitch prev + seg + next
            prev.path = prev.path.concat(seg.path, next.path);
            prev.endIdx = next.endIdx;
            i++; // skip next (already merged)
          } else {
            // prefer merge into whichever matches color; else previous
            if (prev.color === seg.color) {
              prev.path = prev.path.concat(seg.path);
              prev.endIdx = seg.endIdx;
            } else {
              // fold into prev by just extending with points
              prev.path = prev.path.concat(seg.path);
              prev.endIdx = seg.endIdx;
            }
          }
        } else {
          merged.push(seg);
        }
      }
      return merged.map(({ color, path }) => ({ color, path }));
    }

    return out.map(({ color, path }) => ({ color, path }));
  }, [basePath, heartrate, time, hrZones, minSegmentSec, smoothWindow]);

  // --- Marker popups + duration ---
  const [info, setInfo] = useState<"start" | "finish" | null>(null);
  const durationMin = time?.length ? Math.round(time[time.length - 1] / 60) : undefined;

  // --- Custom Start/Finish icons ---
  const START_ICON = useMemo<google.maps.Icon | undefined>(() => {
    if (!isLoaded) return undefined;
    const svg = encodeURIComponent(
      `<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 32'>
         <path d='M12 0c-5.5 0-10 4.5-10 10 0 6.7 10 22 10 22s10-15.3 10-22C22 4.5 17.5 0 12 0z' fill='#10b981' stroke='white' stroke-width='2'/>
         <circle cx='12' cy='10' r='3' fill='white'/>
       </svg>`
    );
    return {
      url: `data:image/svg+xml;utf8,${svg}`,
      scaledSize: new window.google.maps.Size(26, 34),
      anchor: new window.google.maps.Point(13, 34),
    };
  }, [isLoaded]);

  const FINISH_ICON = useMemo<google.maps.Icon | undefined>(() => {
    if (!isLoaded) return undefined;
    const svg = encodeURIComponent(
      `<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 32'>
         <path d='M12 0c-5.5 0-10 4.5-10 10 0 6.7 10 22 10 22s10-15.3 10-22C22 4.5 17.5 0 12 0z' fill='#ef4444' stroke='white' stroke-width='2'/>
         <circle cx='12' cy='10' r='3' fill='white'/>
       </svg>`
    );
    return {
      url: `data:image/svg+xml;utf8,${svg}`,
      scaledSize: new window.google.maps.Size(26, 34),
      anchor: new window.google.maps.Point(13, 34),
    };
  }, [isLoaded]);

  // --- Loading / empty states ---
  if (!isLoaded) {
    return <div className="h-80 animate-pulse rounded-xl bg-muted/30" style={{ height }} />;
  }
  if (basePath.length === 0) {
    return <div className="text-sm text-muted-foreground">No route</div>;
  }

  const center = bounds ? bounds.getCenter() : { lat: basePath[0].lat, lng: basePath[0].lng };
  const start = basePath[0];
  const finish = basePath[basePath.length - 1];

  return (
    <div className="w-full rounded-xl overflow-hidden" style={{ height }}>
      <GoogleMap
        mapContainerStyle={{ width: "100%", height: "100%" }}
        center={center as google.maps.LatLngLiteral}
        zoom={12}
        options={{
          mapTypeControl: false,
          fullscreenControl: false,
          streetViewControl: false,
          clickableIcons: false,
          gestureHandling: "greedy",
          styles: [
            { elementType: "geometry", stylers: [{ color: "#1f2937" }] },
            { elementType: "labels.text.fill", stylers: [{ color: "#9ca3af" }] },
            { elementType: "labels.text.stroke", stylers: [{ color: "#111827" }] },
          ],
        }}
        onLoad={(m) => {
          if (bounds) m.fitBounds(bounds, 24);
        }}
      >
        {segments.map((s, i) => (
          <Polyline
            key={i}
            path={s.path}
            options={{ strokeColor: s.color, strokeOpacity: 0.95, strokeWeight: 5 }}
          />
        ))}

        <MarkerF position={start} icon={START_ICON} title="Start" onClick={() => setInfo("start")} />
        <MarkerF position={finish} icon={FINISH_ICON} title="Finish" onClick={() => setInfo("finish")} />

        {info === "start" && (
          <InfoWindowF position={start} onCloseClick={() => setInfo(null)}>
            <div className="text-xs">Start</div>
          </InfoWindowF>
        )}
        {info === "finish" && (
          <InfoWindowF position={finish} onCloseClick={() => setInfo(null)}>
            <div className="text-xs">Finish{durationMin ? ` • ${durationMin} min` : ""}</div>
          </InfoWindowF>
        )}
      </GoogleMap>
    </div>
  );
}

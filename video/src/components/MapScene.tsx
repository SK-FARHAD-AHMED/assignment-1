import React, { useMemo } from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { geoConicConformal, geoGraticule10, geoMercator, geoPath, GeoProjection } from "d3-geo";
import { feature } from "topojson-client";
import type { Feature, FeatureCollection, Geometry, Polygon } from "geojson";
import world from "world-atlas/countries-50m.json";
import { C, F } from "../theme";
import { Caption, fadeIn, Stamp } from "./Frame";

const W = 1920;
const H = 1080;

type Countries = FeatureCollection<Geometry, { name: string }>;
// eslint-disable-next-line @typescript-eslint/no-explicit-any
const COUNTRIES = feature(world as any, (world as any).objects.countries) as unknown as Countries;

export type LonLat = [number, number];
export type Arrow = { from: LonLat; to: LonLat; color?: "red" | "blue"; bend?: number; delay?: number };
export type Label = { text: string; at: LonLat; size?: number; color?: string };

export type MapProps = {
  view: "europe" | "east" | "poland" | "adriatic" | "belarus" | "uk" | "pacific" | "wide";
  red?: string[];
  redSoft?: string[];
  blue?: string[];
  pulse?: string[];
  sovietZone?: boolean;
  polandSplit?: boolean;
  arrows?: Arrow[];
  labels?: Label[];
  lines?: { points: LonLat[]; color?: string; delay?: number }[];
  caption?: string;
  stamp?: string;
  note?: string;
  redFadeIn?: number;
};

const VIEWS: Record<MapProps["view"], { box: [number, number, number, number]; merc?: boolean }> = {
  europe: { box: [-10, 36, 40, 63] },
  east: { box: [2, 42, 40, 60] },
  poland: { box: [9, 47, 30, 56.5] },
  adriatic: { box: [9.5, 42.5, 20.5, 48] },
  belarus: { box: [17, 50, 34, 57.5] },
  uk: { box: [-11, 47, 14, 60] },
  pacific: { box: [100, 15, 150, 52], merc: true },
  wide: { box: [-25, 35, 60, 71] },
};

const SOVIET_ZONE: Polygon = {
  type: "Polygon",
  coordinates: [
    [
      [10.9, 54.6], [11.0, 53.9], [10.8, 53.4], [11.3, 53.1], [10.6, 52.8], [10.9, 52.2], [10.6, 51.9],
      [10.2, 51.6], [10.0, 51.1], [10.0, 50.6], [10.6, 50.4], [11.9, 50.3], [15.5, 50.2], [15.5, 54.9], [10.9, 54.6],
    ].reverse() as LonLat[],
  ],
};

const EAST_OF_BUG: Polygon = {
  type: "Polygon",
  coordinates: [[[22.6, 55], [22.6, 49], [25, 49], [25, 55], [22.6, 55]].reverse() as LonLat[]],
};

function makeProjection(view: MapProps["view"]): GeoProjection {
  const v = VIEWS[view];
  const [x0, y0, x1, y1] = v.box;
  const box: Feature<Polygon> = {
    type: "Feature",
    properties: {},
    geometry: { type: "Polygon", coordinates: [[[x0, y0], [x0, y1], [x1, y1], [x1, y0], [x0, y0]]] },
  };
  const base = v.merc ? geoMercator() : geoConicConformal().rotate([-(x0 + x1) / 2, 0]).parallels([40, 60]);
  return base.fitExtent([[60, 60], [W - 60, H - 60]], box);
}

export const MapScene: React.FC<MapProps> = (p) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const proj = useMemo(() => makeProjection(p.view), [p.view]);
  const path = useMemo(() => geoPath(proj), [proj]);
  const red = new Set(p.red ?? []);
  const redSoft = new Set(p.redSoft ?? []);
  const blue = new Set(p.blue ?? []);
  const pulse = new Set(p.pulse ?? []);
  const pulseAmt = 0.5 + 0.5 * Math.sin((frame / 24) * Math.PI);
  const redIn = p.redFadeIn === undefined ? 1 : fadeIn(frame, p.redFadeIn, 30);
  const germany = COUNTRIES.features.find((f) => f.properties.name === "Germany");
  const poland = COUNTRIES.features.find((f) => f.properties.name === "Poland");

  const fill = (name: string) => {
    if (red.has(name)) return C.red;
    if (blue.has(name)) return C.blue;
    if (redSoft.has(name)) return "#5a2020";
    return C.land;
  };
  const opacity = (name: string) => {
    let o = red.has(name) || redSoft.has(name) ? 0.35 + 0.65 * redIn : 1;
    if (pulse.has(name)) o *= 0.65 + 0.35 * pulseAmt;
    return o;
  };

  return (
    <AbsoluteFill style={{ backgroundColor: "#090c10" }}>
      <svg width={W} height={H} viewBox={`0 0 ${W} ${H}`}>
        <defs>
          {germany && (
            <clipPath id="de">
              <path d={path(germany) ?? ""} />
            </clipPath>
          )}
          {poland && (
            <clipPath id="pl">
              <path d={path(poland) ?? ""} />
            </clipPath>
          )}
          <marker id="ah-red" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
            <path d="M 0 0 L 10 5 L 0 10 z" fill={C.redBright} />
          </marker>
          <marker id="ah-blue" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
            <path d="M 0 0 L 10 5 L 0 10 z" fill={C.blueBright} />
          </marker>
        </defs>
        <path d={path(geoGraticule10()) ?? ""} fill="none" stroke="#1a2028" strokeWidth={1} />
        {COUNTRIES.features.map((f, i) => (
          <path
            key={i}
            d={path(f) ?? ""}
            fill={fill(f.properties.name)}
            fillOpacity={opacity(f.properties.name)}
            stroke={C.border}
            strokeWidth={0.8}
          />
        ))}
        {p.sovietZone && germany && (
          <path d={path(SOVIET_ZONE) ?? ""} fill={C.red} fillOpacity={0.35 + 0.65 * redIn} clipPath="url(#de)" />
        )}
        {p.polandSplit && poland && (
          <>
            <path d={path(poland) ?? ""} fill="#3a3f46" />
            <path d={path(EAST_OF_BUG) ?? ""} fill={C.red} clipPath="url(#pl)" fillOpacity={redIn} />
          </>
        )}
        {(p.lines ?? []).map((l, i) => {
          const d = "M" + l.points.map((pt) => proj(pt)!.join(",")).join("L");
          const len = 4000;
          return (
            <path
              key={i}
              d={d}
              fill="none"
              stroke={l.color ?? C.gold}
              strokeWidth={5}
              strokeDasharray={len}
              strokeDashoffset={interpolate(frame, [(l.delay ?? 10), (l.delay ?? 10) + 60], [len, 0], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              })}
            />
          );
        })}
        {(p.arrows ?? []).map((a, i) => {
          const [x0, y0] = proj(a.from)!;
          const [x1, y1] = proj(a.to)!;
          const mx = (x0 + x1) / 2 - (y1 - y0) * (a.bend ?? 0.15);
          const my = (y0 + y1) / 2 + (x1 - x0) * (a.bend ?? 0.15);
          const len = Math.hypot(x1 - x0, y1 - y0) * 1.3;
          const start = a.delay ?? 12 + i * 8;
          const color = a.color === "blue" ? C.blueBright : C.redBright;
          return (
            <path
              key={`a${i}`}
              d={`M${x0},${y0} Q${mx},${my} ${x1},${y1}`}
              fill="none"
              stroke={color}
              strokeWidth={9}
              strokeLinecap="round"
              markerEnd={`url(#ah-${a.color === "blue" ? "blue" : "red"})`}
              strokeDasharray={len}
              strokeDashoffset={interpolate(frame, [start, start + 40], [len, 0], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              })}
              opacity={frame < start ? 0 : 1}
            />
          );
        })}
        {(p.labels ?? []).map((l, i) => {
          const [x, y] = proj(l.at)!;
          return (
            <text
              key={`l${i}`}
              x={x}
              y={y}
              textAnchor="middle"
              fontFamily={F.type}
              fontSize={l.size ?? 30}
              fill={l.color ?? C.text}
              opacity={fadeIn(frame, 10 + i * 4)}
              style={{ paintOrder: "stroke", stroke: "#090c10", strokeWidth: 6 }}
            >
              {l.text}
            </text>
          );
        })}
      </svg>
      {p.stamp && (
        <AbsoluteFill style={{ justifyContent: "center", alignItems: "center" }}>
          <Stamp text={p.stamp} size={130} delay={Math.min(30, durationInFrames / 3)} />
        </AbsoluteFill>
      )}
      {p.caption && <Caption text={p.caption} />}
      {p.note && (
        <div style={{ position: "absolute", right: 60, bottom: 40, fontFamily: F.body, fontSize: 22, color: C.muted, fontStyle: "italic" }}>
          {p.note}
        </div>
      )}
    </AbsoluteFill>
  );
};

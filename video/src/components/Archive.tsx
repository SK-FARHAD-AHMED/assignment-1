import React from "react";
import { AbsoluteFill, Img, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Video } from "@remotion/media";
import archive from "../archive.json";
import { C, F } from "../theme";

type Asset = { file: string; kind: "photo" | "video"; seconds?: number; credit: string };
const ASSETS = archive as Record<string, Asset>;

export type ArchiveSpec = {
  key: string;
  caption: string;
  // Fraction of the beat the archive media fills before the beat's own graphic takes over (1 = whole beat).
  until?: number;
  // Video only: where in the clip to start, in seconds.
  start?: number;
  // Photo only: Ken Burns direction.
  pan?: "in" | "out" | "left" | "right";
};

export const hasArchive = (key: string) => key in ASSETS;

const grade: React.CSSProperties = { filter: "grayscale(1) contrast(1.12) brightness(0.92) sepia(0.18)" };

const Credit: React.FC<{ caption: string; credit: string }> = ({ caption, credit }) => {
  const frame = useCurrentFrame();
  const o = interpolate(frame, [10, 22], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return (
    <div style={{ position: "absolute", left: 90, bottom: 80, opacity: o, maxWidth: 1300 }}>
      <div style={{ fontFamily: F.type, fontSize: 30, color: C.text, letterSpacing: 2, textTransform: "uppercase", borderLeft: `4px solid ${C.redBright}`, paddingLeft: 20, textShadow: "0 2px 8px #000" }}>
        {caption}
      </div>
      <div style={{ fontFamily: F.body, fontStyle: "italic", fontSize: 22, color: C.muted, paddingLeft: 24, marginTop: 6, textShadow: "0 2px 6px #000" }}>{credit}</div>
    </div>
  );
};

const Photo: React.FC<{ asset: Asset; pan: ArchiveSpec["pan"] }> = ({ asset, pan = "in" }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const t = interpolate(frame, [0, durationInFrames], [0, 1], { extrapolateRight: "clamp" });
  const scale = pan === "out" ? 1.14 - 0.1 * t : 1.04 + 0.1 * t;
  const x = pan === "left" ? 40 - 80 * t : pan === "right" ? -40 + 80 * t : 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#000", overflow: "hidden" }}>
      {/* blurred fill so portrait or odd-shaped photos still cover the frame */}
      <Img src={staticFile(asset.file)} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "cover", filter: "grayscale(1) blur(30px) brightness(0.35)", scale: "1.2" }} />
      <Img src={staticFile(asset.file)} style={{ position: "absolute", width: "100%", height: "100%", objectFit: "contain", scale: String(scale), translate: `${x}px 0px`, ...grade }} />
    </AbsoluteFill>
  );
};

const Clip: React.FC<{ asset: Asset; start: number }> = ({ asset, start }) => {
  const { fps, durationInFrames } = useVideoConfig();
  const available = Math.max(1, (asset.seconds ?? 10) - start);
  // Slow the clip down rather than freeze it when the beat is longer than the footage.
  const rate = Math.max(0.5, Math.min(1, available / (durationInFrames / fps)));
  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      <Video src={staticFile(asset.file)} muted trimBefore={Math.round(start * fps)} playbackRate={rate} loop style={{ width: "100%", height: "100%", objectFit: "cover", ...grade }} />
    </AbsoluteFill>
  );
};

// Shows the archive asset for the first part of the beat, then the beat's own graphic.
export const WithArchive: React.FC<{ spec: ArchiveSpec; children?: React.ReactNode }> = ({ spec, children }) => {
  const { durationInFrames } = useVideoConfig();
  const asset = ASSETS[spec.key];
  if (!asset) return <>{children}</>;
  const until = spec.until ?? 1;
  const cut = Math.round(durationInFrames * until);
  return (
    <AbsoluteFill>
      {until < 1 && children && (
        <Sequence from={cut - 8} layout="absolute-fill" name="graphic">
          {children}
        </Sequence>
      )}
      <Sequence durationInFrames={cut} layout="absolute-fill" name={`archive ${spec.key}`}>
        <FadeOut>
          {asset.kind === "photo" ? <Photo asset={asset} pan={spec.pan} /> : <Clip asset={asset} start={spec.start ?? 0} />}
          <Credit caption={spec.caption} credit={asset.credit} />
        </FadeOut>
      </Sequence>
    </AbsoluteFill>
  );
};

const FadeOut: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const o = interpolate(frame, [durationInFrames - 8, durationInFrames], [1, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ opacity: o }}>{children}</AbsoluteFill>;
};

export const ArchiveCredits: React.FC = () => {
  const frame = useCurrentFrame();
  const lines = Array.from(new Set(Object.values(ASSETS).map((a) => a.credit))).filter(Boolean);
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", flexDirection: "column", gap: 18 }}>
      <div style={{ fontFamily: F.type, fontSize: 34, letterSpacing: 8, color: C.gold, marginBottom: 20 }}>ARCHIVE MATERIAL</div>
      {lines.map((l, i) => (
        <div key={l} style={{ fontFamily: F.body, fontSize: 36, color: C.text, opacity: interpolate(frame, [6 + i * 4, 18 + i * 4], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }) }}>
          {l}
        </div>
      ))}
      <div style={{ fontFamily: F.body, fontStyle: "italic", fontSize: 28, color: C.muted, marginTop: 24 }}>Public domain, via Wikimedia Commons</div>
    </AbsoluteFill>
  );
};

import React from "react";
import { AbsoluteFill, interpolate, random, useCurrentFrame, useVideoConfig } from "remotion";
import { C, F } from "../theme";

// Dark backdrop, slow push-in, vignette and film grain shared by every beat.
export const Frame: React.FC<{ children: React.ReactNode; push?: number }> = ({ children, push = 0.05 }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const seed = Math.floor(frame / 2);
  return (
    <AbsoluteFill style={{ backgroundColor: C.bg }}>
      <AbsoluteFill
        style={{
          scale: interpolate(frame, [0, durationInFrames], [1, 1 + push], { extrapolateRight: "clamp" }),
        }}
      >
        {children}
      </AbsoluteFill>
      <AbsoluteFill
        style={{ background: "radial-gradient(ellipse at center, rgba(0,0,0,0) 55%, rgba(0,0,0,0.75) 100%)" }}
      />
      <AbsoluteFill style={{ opacity: 0.07, mixBlendMode: "overlay" }}>
        <svg width="100%" height="100%">
          <filter id={`grain-${seed}`}>
            <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed={Math.floor(random(seed) * 1000)} />
          </filter>
          <rect width="100%" height="100%" filter={`url(#grain-${seed})`} />
        </svg>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const fadeIn = (frame: number, start: number, len = 12) =>
  interpolate(frame, [start, start + len], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });

export const Caption: React.FC<{ text: string; delay?: number }> = ({ text, delay = 6 }) => {
  const frame = useCurrentFrame();
  return (
    <div
      style={{
        position: "absolute",
        left: 120,
        bottom: 110,
        fontFamily: F.type,
        fontSize: 34,
        color: C.text,
        letterSpacing: 2,
        opacity: fadeIn(frame, delay),
        borderLeft: `4px solid ${C.redBright}`,
        paddingLeft: 22,
        textTransform: "uppercase",
      }}
    >
      {text}
    </div>
  );
};

export const Stamp: React.FC<{ text: string; color?: string; size?: number; rotate?: number; delay?: number; style?: React.CSSProperties }> = ({
  text,
  color = C.redBright,
  size = 64,
  rotate = -8,
  delay = 8,
  style,
}) => {
  const frame = useCurrentFrame();
  return (
    <div
      style={{
        fontFamily: F.type,
        fontSize: size,
        color,
        border: `${Math.max(4, size / 12)}px solid ${color}`,
        padding: `${size * 0.12}px ${size * 0.35}px`,
        letterSpacing: size * 0.06,
        rotate: `${rotate}deg`,
        opacity: fadeIn(frame, delay, 4) * 0.92,
        scale: interpolate(frame, [delay, delay + 5], [1.6, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }),
        whiteSpace: "nowrap",
        ...style,
      }}
    >
      {text}
    </div>
  );
};

import React from "react";
import { AbsoluteFill, interpolate, Sequence, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import { Audio } from "@remotion/media";
import beats from "./beats.json";
import { Frame } from "./components/Frame";
import { FPS } from "./theme";
import { ARCHIVE, VISUALS } from "./visuals";
import { ArchiveCredits, WithArchive } from "./components/Archive";

export type Beat = { id: number; section: string; note: string; text: string; audio: string | null; seconds: number };

const LEAD = 0.3; // seconds of picture before the line starts
const TAIL = 0.45; // seconds after the line ends

export const beatFrames = (b: Beat) => Math.ceil((b.seconds + (b.audio ? LEAD + TAIL : 0)) * FPS);
export const BEATS = beats as Beat[];
const BEAT_FRAMES = BEATS.reduce((s, b) => s + beatFrames(b), 0);
const CREDITS_FRAMES = 6 * FPS;
export const TOTAL_FRAMES = BEAT_FRAMES + CREDITS_FRAMES;

const Fade: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const opacity = interpolate(frame, [0, 8, durationInFrames - 8, durationInFrames], [0, 1, 1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return <AbsoluteFill style={{ opacity }}>{children}</AbsoluteFill>;
};

export const Documentary: React.FC = () => {
  let from = 0;
  return (
    <AbsoluteFill style={{ backgroundColor: "#000" }}>
      {BEATS.map((b) => {
        const len = beatFrames(b);
        const start = from;
        from += len;
        return (
          <Sequence key={b.id} from={start} durationInFrames={len} name={`${b.id} ${b.section}`}>
            <Fade>
              <Frame>{ARCHIVE[b.id] ? <WithArchive spec={ARCHIVE[b.id]}>{VISUALS[b.id]}</WithArchive> : VISUALS[b.id] ?? null}</Frame>
            </Fade>
            {b.audio && (
              <Sequence from={Math.round(LEAD * FPS)} layout="none">
                <Audio src={staticFile(b.audio)} />
              </Sequence>
            )}
          </Sequence>
        );
      })}
      <Sequence from={BEAT_FRAMES} durationInFrames={CREDITS_FRAMES} name="Archive credits">
        <Fade>
          <Frame push={0.02}>
            <ArchiveCredits />
          </Frame>
        </Fade>
      </Sequence>
    </AbsoluteFill>
  );
};

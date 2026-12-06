import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { C, F } from "../theme";
import { Caption, fadeIn, Stamp } from "./Frame";

const center: React.CSSProperties = { justifyContent: "center", alignItems: "center" };

export const TitleCard: React.FC<{ kicker?: string; title: string; subtitle?: string }> = ({ kicker, title, subtitle }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ ...center, flexDirection: "column", gap: 28 }}>
      {kicker && (
        <div style={{ fontFamily: F.type, fontSize: 30, letterSpacing: 10, color: C.gold, opacity: fadeIn(frame, 4) }}>{kicker}</div>
      )}
      <div
        style={{
          fontFamily: F.title,
          fontWeight: 700,
          fontSize: 150,
          color: C.text,
          letterSpacing: 4,
          textAlign: "center",
          lineHeight: 1.05,
          maxWidth: 1600,
          opacity: fadeIn(frame, 10, 20),
          translate: `0px ${interpolate(frame, [10, 40], [20, 0], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })}px`,
        }}
      >
        {title}
      </div>
      {subtitle && (
        <div style={{ fontFamily: F.body, fontStyle: "italic", fontSize: 48, color: C.muted, opacity: fadeIn(frame, 30, 20) }}>{subtitle}</div>
      )}
    </AbsoluteFill>
  );
};

// Buff file folder with typed label and an optional stamp.
export const Dossier: React.FC<{ title?: string; sub?: string; stamp?: string; stamp2?: string; highlight?: string; second?: boolean; caption?: string }> = ({
  title = "OPERATION UNTHINKABLE",
  sub = "Report by the Joint Planning Staff",
  stamp = "TOP SECRET",
  stamp2,
  highlight,
  second,
  caption,
}) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ ...center, background: "radial-gradient(ellipse at 50% 40%, #2a2620 0%, #0b0d10 70%)" }}>
      {second && (
        <div style={{ position: "absolute", width: 980, height: 640, background: C.paperDark, rotate: "-4deg", translate: "-60px 30px", boxShadow: "0 30px 80px rgba(0,0,0,0.7)" }} />
      )}
      <div
        style={{
          position: "relative",
          width: 1000,
          height: 660,
          background: `linear-gradient(160deg, ${C.paper} 0%, ${C.paperDark} 100%)`,
          boxShadow: "0 40px 100px rgba(0,0,0,0.8)",
          rotate: "1.5deg",
          padding: 70,
          display: "flex",
          flexDirection: "column",
          gap: 26,
          opacity: fadeIn(frame, 0, 10),
          translate: `0px ${interpolate(frame, [0, 18], [60, 0], { extrapolateRight: "clamp" })}px`,
        }}
      >
        <div style={{ fontFamily: F.type, fontSize: 26, color: C.ink, letterSpacing: 4 }}>WAR CABINET · JOINT PLANNING STAFF</div>
        <div style={{ height: 3, background: C.ink, opacity: 0.6 }} />
        <div style={{ fontFamily: F.type, fontSize: 64, color: C.ink, letterSpacing: 3, marginTop: 40 }}>{title}</div>
        <div style={{ fontFamily: F.type, fontSize: 30, color: C.ink, opacity: 0.8 }}>{sub}</div>
        {highlight && (
          <div
            style={{
              alignSelf: "flex-start",
              fontFamily: F.type,
              fontSize: 40,
              color: C.ink,
              padding: "4px 14px",
              background: `rgba(201,165,74,${0.75 * fadeIn(frame, 20, 15)})`,
              marginTop: 20,
            }}
          >
            {highlight}
          </div>
        )}
        <div style={{ position: "absolute", right: 70, bottom: 70 }}>
          <Stamp text={stamp} size={70} delay={14} />
        </div>
        {stamp2 && (
          <div style={{ position: "absolute", left: 120, bottom: 220 }}>
            <Stamp text={stamp2} size={90} rotate={-14} delay={34} color="#7a1a14" />
          </div>
        )}
      </div>
      {caption && <Caption text={caption} />}
    </AbsoluteFill>
  );
};

// A typed document page whose text types itself out.
export const TypedPage: React.FC<{ heading: string; body: string; highlight?: string; caption?: string }> = ({ heading, body, highlight, caption }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const shown = Math.floor(interpolate(frame, [8, Math.min(durationInFrames * 0.6, 8 + body.length * 1.2)], [0, body.length], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
  const text = body.slice(0, shown);
  const hi = highlight ? text.indexOf(highlight) : -1;
  return (
    <AbsoluteFill style={{ ...center, background: "radial-gradient(ellipse at 50% 40%, #2a2620 0%, #0b0d10 70%)" }}>
      <div style={{ width: 1200, minHeight: 700, background: C.paper, padding: "70px 90px", boxShadow: "0 40px 100px rgba(0,0,0,0.8)", rotate: "-1deg", opacity: fadeIn(frame, 0, 10) }}>
        <div style={{ fontFamily: F.type, fontSize: 30, color: C.ink, letterSpacing: 3, marginBottom: 40 }}>{heading}</div>
        <div style={{ fontFamily: F.type, fontSize: 40, color: C.ink, lineHeight: 1.55, whiteSpace: "pre-wrap" }}>
          {hi >= 0 ? (
            <>
              {text.slice(0, hi)}
              <span style={{ background: "rgba(201,165,74,0.75)" }}>{text.slice(hi, hi + highlight!.length)}</span>
              {text.slice(hi + highlight!.length)}
            </>
          ) : (
            text
          )}
          <span style={{ opacity: frame % 16 < 8 ? 1 : 0 }}>▍</span>
        </div>
      </div>
      {caption && <Caption text={caption} />}
    </AbsoluteFill>
  );
};

export const QuoteCard: React.FC<{ quote: string; who: string; source?: string; hi?: string }> = ({ quote, who, source, hi }) => {
  const frame = useCurrentFrame();
  const i = hi ? quote.indexOf(hi) : -1;
  return (
    <AbsoluteFill style={{ ...center, flexDirection: "column", padding: 160 }}>
      <div style={{ fontFamily: F.title, fontSize: 200, color: C.gold, lineHeight: 0.6, opacity: fadeIn(frame, 0) }}>“</div>
      <div style={{ fontFamily: F.body, fontStyle: "italic", fontSize: 72, color: C.text, textAlign: "center", lineHeight: 1.3, opacity: fadeIn(frame, 6, 18) }}>
        {i >= 0 ? (
          <>
            {quote.slice(0, i)}
            <span style={{ color: C.redBright }}>{quote.slice(i, i + hi!.length)}</span>
            {quote.slice(i + hi!.length)}
          </>
        ) : (
          quote
        )}
      </div>
      <div style={{ marginTop: 50, fontFamily: F.type, fontSize: 32, color: C.muted, letterSpacing: 3, opacity: fadeIn(frame, 24) }}>
        — {who}
        {source ? `, ${source}` : ""}
      </div>
    </AbsoluteFill>
  );
};

export const DateCard: React.FC<{ date: string; caption?: string; sub?: string }> = ({ date, caption, sub }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ ...center, flexDirection: "column", gap: 30 }}>
      <div style={{ fontFamily: F.type, fontSize: 130, color: C.text, letterSpacing: 6, opacity: fadeIn(frame, 0, 8) }}>{date}</div>
      <div style={{ width: interpolate(frame, [8, 30], [0, 900], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }), height: 4, background: C.redBright }} />
      {sub && <div style={{ fontFamily: F.body, fontStyle: "italic", fontSize: 54, color: C.muted, opacity: fadeIn(frame, 18) }}>{sub}</div>}
      {caption && <Caption text={caption} />}
    </AbsoluteFill>
  );
};

export const NameCard: React.FC<{ name: string; role: string; year?: string }> = ({ name, role, year }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ ...center, flexDirection: "column", gap: 26 }}>
      <div style={{ width: 260, height: 260, borderRadius: "50%", border: `3px solid ${C.gold}`, display: "flex", justifyContent: "center", alignItems: "center", opacity: fadeIn(frame, 0) }}>
        <div style={{ fontFamily: F.title, fontSize: 110, color: C.gold }}>
          {name
            .split(" ")
            .filter((w) => /^[A-Z]/.test(w) && !["Field", "Marshal", "Sir", "President", "Prime", "Minister"].includes(w))
            .map((w) => w[0])
            .slice(-2)
            .join("")}
        </div>
      </div>
      <div style={{ fontFamily: F.title, fontWeight: 700, fontSize: 84, color: C.text, opacity: fadeIn(frame, 8) }}>{name}</div>
      <div style={{ fontFamily: F.type, fontSize: 34, color: C.muted, letterSpacing: 4, textTransform: "uppercase", opacity: fadeIn(frame, 16) }}>{role}</div>
      {year && <div style={{ fontFamily: F.body, fontStyle: "italic", fontSize: 40, color: C.muted, opacity: fadeIn(frame, 22) }}>{year}</div>}
    </AbsoluteFill>
  );
};

export const Headline: React.FC<{ paper: string; date: string; headline: string; sub?: string }> = ({ paper, date, headline, sub }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ ...center }}>
      <div style={{ width: 1300, background: "#e9e2cf", padding: "50px 70px", boxShadow: "0 40px 100px rgba(0,0,0,0.8)", rotate: "-2deg", opacity: fadeIn(frame, 0, 10), scale: interpolate(frame, [0, 14], [1.15, 1], { extrapolateRight: "clamp" }) }}>
        <div style={{ fontFamily: F.title, fontWeight: 700, fontSize: 64, color: "#151515", textAlign: "center", borderBottom: "4px double #151515", paddingBottom: 14 }}>{paper}</div>
        <div style={{ fontFamily: F.body, fontSize: 28, color: "#333", textAlign: "center", margin: "10px 0 30px" }}>{date}</div>
        <div style={{ fontFamily: F.title, fontWeight: 700, fontSize: 112, color: "#111", textAlign: "center", lineHeight: 1.05 }}>{headline}</div>
        {sub && <div style={{ fontFamily: F.body, fontSize: 40, color: "#333", textAlign: "center", marginTop: 24 }}>{sub}</div>}
      </div>
    </AbsoluteFill>
  );
};

// Text-only beat for moments the script imagines as footage.
export const Scene: React.FC<{ place?: string; date?: string; lines?: string[]; caption?: string }> = ({ place, date, lines = [], caption }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill style={{ ...center, flexDirection: "column", gap: 20, background: "radial-gradient(ellipse at 50% 45%, #1d2229 0%, #0b0d10 75%)" }}>
      {date && <div style={{ fontFamily: F.type, fontSize: 40, letterSpacing: 8, color: C.gold, opacity: fadeIn(frame, 0) }}>{date}</div>}
      {place && <div style={{ fontFamily: F.title, fontWeight: 700, fontSize: 120, color: C.text, opacity: fadeIn(frame, 6, 16), textAlign: "center" }}>{place}</div>}
      {lines.map((l, i) => (
        <div key={i} style={{ fontFamily: F.body, fontStyle: "italic", fontSize: 50, color: C.muted, opacity: fadeIn(frame, 18 + i * 10), textAlign: "center", maxWidth: 1500 }}>
          {l}
        </div>
      ))}
      {caption && <Caption text={caption} />}
    </AbsoluteFill>
  );
};

export const Compare: React.FC<{ left: string; right: string; leftShare: number }> = ({ left, right, leftShare }) => {
  const frame = useCurrentFrame();
  const grow = interpolate(frame, [10, 70], [0, 1], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
  const bar = (label: string, h: number, color: string) => (
    <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 24, width: 420 }}>
      <div style={{ height: 700, display: "flex", alignItems: "flex-end" }}>
        <div style={{ width: 260, height: 700 * h * grow, background: color }} />
      </div>
      <div style={{ fontFamily: F.type, fontSize: 34, color: C.text, textAlign: "center", letterSpacing: 2 }}>{label}</div>
    </div>
  );
  return (
    <AbsoluteFill style={{ ...center, flexDirection: "row", gap: 200 }}>
      {bar(left, leftShare, C.blue)}
      {bar(right, 1, C.red)}
      <div style={{ position: "absolute", bottom: 40, fontFamily: F.body, fontStyle: "italic", fontSize: 26, color: C.muted }}>Illustrative, not to scale</div>
    </AbsoluteFill>
  );
};

export const Percentages: React.FC = () => {
  const frame = useCurrentFrame();
  const rows: [string, string][] = [
    ["Romania", "Russia 90%"],
    ["Greece", "Great Britain 90%"],
    ["Yugoslavia", "50 – 50%"],
    ["Hungary", "50 – 50%"],
    ["Bulgaria", "Russia 75%"],
  ];
  return (
    <AbsoluteFill style={{ ...center, background: "radial-gradient(ellipse at 50% 40%, #2a2620 0%, #0b0d10 70%)" }}>
      <div style={{ width: 900, background: "#ece4cc", padding: "60px 80px", rotate: "-3deg", boxShadow: "0 40px 100px rgba(0,0,0,0.8)" }}>
        {rows.map(([c, p], i) => (
          <div key={c} style={{ display: "flex", justifyContent: "space-between", fontFamily: F.body, fontStyle: "italic", fontSize: 54, color: "#1d2a4a", opacity: fadeIn(frame, 8 + i * 14), padding: "8px 0" }}>
            <span>{c}</span>
            <span>{p}</span>
          </div>
        ))}
        <div style={{ marginTop: 20, fontFamily: F.title, fontSize: 120, color: "#1d4aa0", opacity: fadeIn(frame, 90), rotate: "-10deg", width: 120 }}>✓</div>
      </div>
      <div style={{ position: "absolute", bottom: 40, fontFamily: F.body, fontStyle: "italic", fontSize: 26, color: C.muted }}>Moscow, October 1944 · reconstruction</div>
    </AbsoluteFill>
  );
};

export const Flash: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const v = interpolate(frame, [0, 6, durationInFrames], [1, 0.9, 0.05], { extrapolateRight: "clamp" });
  return <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 60%, rgba(255,250,230,${v}) 0%, rgba(255,170,80,${v * 0.6}) 30%, rgba(11,13,16,1) 75%)` }} />;
};

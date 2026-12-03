// "When America Planned to Destroy China's Atomic Bomb" - one continuous desk world, camera glides between elements.
// All timing comes from timeline.json (built by 02-videos/us-china-bomb/build_timeline.py from the voice).
import React from "react";
import { AbsoluteFill, Audio, interpolate, staticFile } from "remotion";
import { T } from "../../styles/dossier/tokens";
import {
  Arrow, BurnFlash, BurstIcon, clamp, CountryFocus, FilmLayer, Gate, K, MapBase, MapData, mapXY, MapText, NATION, PenPath,
  PlaneIcon, pinAt, printBox, PulseMarker, Roll, RouteLine, ShipIcon, Stamp, StringLine, TypeLabel, useSec, WorldCam, WorldDesk, WPrint, wobblyEllipse,
} from "../../styles/dossier/kit";
import TLJ from "./timeline.json";
import MAPJ from "../../../public/us-china-bomb/map_asia.json";

type Ev = { kind: string; t: number; text: string; cps: number; dur: number; t2: number; from: number; to: number; stagger: number };
const TL = TLJ as unknown as { duration: number; cam: K[]; lay: any; sent: number[][]; ev: Record<string, Ev> };
const E = TL.ev; const LAY = TL.lay; const MAP = MAPJ as MapData; const MS = LAY.map;
const SH = MAP.shapes;
const monoW = (n: number, size: number) => n * 0.68 * size;
const px = (lon: number, lat: number) => mapXY(MAP, lon, lat); // plate px
const CHINA = `${SH["China"]} ${SH["Tibet"] ?? ""}`;
const DIR = "us-china-bomb/";
const tl = (k: string, size: number, style: React.CSSProperties, bar = true) => <TypeLabel text={E[k].text} t={E[k].t} cps={E[k].cps} size={size} bar={bar} style={style} />;
const RED_TAPE: React.CSSProperties = { background: T.color.red, color: "#f6eee0" };

// ---------------- date card (cold open) ----------------
const DateCard: React.FC = () => {
  const { s } = useSec(); const y = E.A_year; const yOp = interpolate(s, [y.t - 0.05, y.t + 0.12], [0, 1], clamp);
  const rule = interpolate(s, [y.t, y.t + 0.45], [0, 1], clamp); const dot = interpolate(s, [y.t2, y.t2 + 0.12], [0, 1], clamp);
  return <>
    <TypeLabel text={E.A_day.text} t={E.A_day.t} cps={E.A_day.cps} size={34} bar={false} style={{ color: T.color.title, left: 960 - monoW(E.A_day.text.length, 34) / 2, top: 385 }} />
    <div style={{ position: "absolute", left: 0, width: 1920, top: 440, textAlign: "center", fontFamily: T.font.serif, fontWeight: 700, fontSize: 190, color: T.color.title, opacity: yOp, textShadow: "0 6px 30px rgba(0,0,0,0.6)" }}>
      <Roll from={y.from} to={y.to} t={y.t} t2={y.t2} /><span style={{ color: T.color.red, opacity: dot }}>.</span>
    </div>
    <div style={{ position: "absolute", top: 690, left: 960 - 270 - 260 * rule, width: 260 * rule, height: 2, background: "rgba(239,230,210,0.55)" }} />
    <div style={{ position: "absolute", top: 690, left: 960 + 270, width: 260 * rule, height: 2, background: "rgba(239,230,210,0.55)" }} />
  </>;
};

// ---------------- map sheet ----------------
const Mushroom: React.FC<{ x: number; y: number; t: number }> = ({ x, y, t }) => {
  const { s } = useSec(); const g = interpolate(s, [t, t + 1.6], [0, 1], { ...clamp, easing: (u) => 1 - (1 - u) ** 3 });
  if (g <= 0) return null; const rise = 260 * g, cap = 60 + 90 * g;
  return <g transform={`translate(${x},${y})`} opacity={interpolate(s, [t, t + 0.2], [0, 1], clamp)}>
    <ellipse cx={0} cy={6} rx={40 + 120 * g} ry={14 + 26 * g} fill="rgba(70,58,46,0.55)" />
    <path d={`M${-14 - 10 * g},0 Q${-10},${-rise * 0.5} ${-18},${-rise} L18,${-rise} Q10,${-rise * 0.5} ${14 + 10 * g},0 Z`} fill="#5b4a36" stroke="#2a2118" strokeWidth={4} />
    <ellipse cx={0} cy={-rise} rx={cap * 1.25} ry={cap * 0.62} fill="#d9a55a" stroke="#2a2118" strokeWidth={5} />
    <ellipse cx={-cap * 0.3} cy={-rise - cap * 0.18} rx={cap * 0.55} ry={cap * 0.3} fill="#f0c97e" />
    <ellipse cx={0} cy={-rise + cap * 0.45} rx={cap * 0.9} ry={cap * 0.22} fill={T.color.red} opacity={0.85} stroke="#2a2118" strokeWidth={3} />
  </g>;
};
const City: React.FC<{ p: [number, number]; name: string; dx?: number; dy?: number }> = ({ p, name, dx = 0, dy = -22 }) => <g>
  <circle cx={p[0]} cy={p[1]} r={9} fill={T.color.ink} /><MapText x={p[0] + dx} y={p[1] + dy} text={name} size={30} spacing={0.05} /></g>;

const MapSheet: React.FC = () => {
  const { s } = useSec();
  const LOP = px(89.8, 40.8), LAN = px(103.8, 36.06), BEI = px(116.4, 39.9), MOS = px(37.6, 55.75), TAI = px(121.5, 25.0), FUJ = px(119.6, 26.3);
  const cold = s < E.CH1.t; const ch1a = s >= E.CH1.t && s < TL.sent[7][0];
  const mid: [number, number] = [(MOS[0] + BEI[0]) / 2, (MOS[1] + BEI[1]) / 2 - 330];
  const xc = [mid[0] + 5, mid[1] + 165];
  const svg = <>
    <MapText x={px(75, 59)[0]} y={px(75, 59)[1]} text="U . S . S . R ." size={58} spacing={0.6} />
    <MapText x={px(100, 31.5)[0]} y={px(100, 31.5)[1]} text="C H I N A" size={52} spacing={0.5} />
    <MapText x={px(78, 21)[0]} y={px(78, 21)[1]} text="INDIA" size={38} />
    <MapText x={px(141, 41)[0]} y={px(141, 41)[1]} text="JAPAN" size={34} />
    <MapText x={px(140, 17)[0]} y={px(140, 17)[1]} text="PACIFIC  OCEAN" size={36} spacing={0.4} />
    <MapText x={px(103, 46.5)[0]} y={px(103, 46.5)[1]} text="MONGOLIA" size={30} />
    <CountryFocus d={CHINA} t={E.B_china.t} rgb={NATION.aggressor} id="chn" />
    <CountryFocus d={SH["USSR"]} t={E.E_moscow.t} rgb={NATION.neutral} id="ussr" />
    {["Japan", "Korea, Republic of", "Taiwan", "Philippines", "Thailand"].map((n, i) => SH[n] ? <CountryFocus key={n} d={SH[n]} t={E.I_allies.t + i * E.I_allies.stagger} rgb={NATION.ally} id={`al${i}`} /> : null)}
    <CountryFocus d={SH["USSR"]} t={E.AB_ussr.t} rgb={NATION.aggressor} id="ussr2" />
    <City p={MOS} name="Moscow" dx={-10} /><City p={BEI} name="Peking" dx={30} /><City p={LAN} name="Lanzhou" dx={0} dy={46} /><City p={TAI} name="Taipei" dx={70} dy={10} />
    <circle cx={LOP[0]} cy={LOP[1]} r={9} fill={T.color.ink} />
    {cold ? <>
      <Mushroom x={LOP[0]} y={LOP[1]} t={E.A_flash.t} />
      <BurstIcon x={LOP[0]} y={LOP[1]} t={E.A_flash.t} size={240} />
      <PulseMarker x={LOP[0]} y={LOP[1]} t={E.A_flash.t + 0.3} r={14} />
      <PenPath d={wobblyEllipse(LOP[0], LOP[1] - 150, 230, 250, 3)} t={E.C_circle.t} dur={E.C_circle.dur} width={8} />
    </> : null}
    {ch1a ? <>
      <Arrow a={MOS} c={mid} b={BEI} t={E.E_arrow.t} dur={E.E_arrow.dur} width={14} />
      <PenPath d={`M${xc[0] - 70},${xc[1] - 70} L${xc[0] + 70},${xc[1] + 70} M${xc[0] + 70},${xc[1] - 70} L${xc[0] - 70},${xc[1] + 70}`} t={E.E_cross.t} dur={E.E_cross.dur} width={12} />
      <RouteLine d={`M${BEI[0]},${BEI[1]} Q${mid[0]},${mid[1] + 520} ${MOS[0]},${MOS[1]}`} t={E.F_route.t} dur={E.F_route.dur} width={8} />
    </> : null}
    <PlaneIcon a={TAI} b={LAN} t={E.J_plane.t} t2={E.J_lan.t + 0.3} size={110} />
    <PlaneIcon a={LAN} b={[LOP[0] - 60, LOP[1] - 30]} t={E.J_lan.t + 0.35} t2={E.J_lop.t + 0.9} size={110} />
    <PulseMarker x={LAN[0]} y={LAN[1]} t={E.J_lan.t} /><PulseMarker x={LOP[0]} y={LOP[1]} t={E.J_lop.t} />
    <PulseMarker x={TAI[0]} y={TAI[1]} t={E.P_taiwan.t} r={12} />
    <RouteLine d={`M${TAI[0]},${TAI[1]} Q${TAI[0] - 10},${FUJ[1] - 40} ${FUJ[0] - 20},${FUJ[1] - 30}`} t={E.P_boat.t} dur={1.4} width={7} />
    <ShipIcon x={TAI[0] + 60} y={TAI[1] - 40} t={E.P_boat.t} size={80} flip />
    <Arrow a={[MAP.w - 20, px(0, 31)[1]]} c={px(135, 22)} b={[LAN[0] + 120, LAN[1] + 40]} t={E.U_arrow.t} dur={E.U_arrow.dur} width={14} />
    <Arrow a={px(68, 53)} c={px(80, 50)} b={[LOP[0] - 30, LOP[1] - 30]} t={E.AB_arrow.t} dur={E.AB_arrow.dur} width={14} />
    <PulseMarker x={LOP[0]} y={LOP[1]} t={E.AB_arrow.t + E.AB_arrow.dur} r={14} />
  </>;
  return <MapBase map={MAP} x={MS.x} y={MS.y} s={MS.s} svg={svg}>
    {cold ? <>
      {tl("A_lop", 34, { left: LOP[0] + 90, top: LOP[1] + 20 })}
      {tl("B_596", 34, { left: LOP[0] + 90, top: LOP[1] + 80 })}
      <Stamp text="TARGET" t={E.C_target.t} x={LOP[0] - 20} y={LOP[1] + 220} size={70} rot={-8} />
    </> : null}
    {ch1a ? <>
      {tl("E_june", 40, { left: MOS[0] - 40, top: MOS[1] + 60 })}
      {tl("F_lab", 40, { left: mid[0] - monoW(E.F_lab.text.length, 40) / 2, top: mid[1] + 400 })}
    </> : null}
    {tl("J_lanL", 34, { left: LAN[0] + 50, top: LAN[1] + 70 })}
    {tl("J_lopL", 34, { left: LOP[0] - 160, top: LOP[1] + 60 })}
    {tl("U_lab", 38, { left: px(127, 15)[0], top: px(127, 15)[1], ...RED_TAPE })}
    {tl("AB_q", 40, { left: px(55, 47)[0], top: px(55, 47)[1], ...RED_TAPE })}
  </MapBase>;
};

// ---------------- paper items ----------------
const Paper: React.FC<{ k: string; src: string; t0: number; r: number; from?: [number, number, number]; children?: React.ReactNode }> = ({ k, src, t0, r, from = [0, -90, 8], children }) => {
  const L = LAY[k]; return <WPrint src={DIR + src} aspect={L.a} w={L.w} keys={[{ t: t0, x: L.x, y: L.y, s: 1, r }]} t0={t0} from={from}>{children}</WPrint>;
};
const Static: React.FC<{ t: number; text: string; size: number; style: React.CSSProperties }> = ({ t, text, size, style }) => {
  const { s } = useSec(); return s < t ? null : <div style={{ position: "absolute", fontFamily: T.font.mono, fontWeight: 700, fontSize: size, letterSpacing: "0.08em", color: T.color.inkSoft, whiteSpace: "pre", ...style }}>{text}</div>;
};
// person index card: name + role typed live
const PersonCard: React.FC<{ k: string; t0: number; r: number; no: string; name: string; role?: string; from?: [number, number, number]; children?: React.ReactNode }> = ({ k, t0, r, no, name, role, from, children }) => {
  const L = LAY[k]; const h = L.w / L.a; const b = L.w * T.shape.printBorder;
  return <Paper k={k} src="card.jpg" t0={t0} r={r} from={from}>
    <Static t={t0} text={`PERSONNEL FILE   NO. ${no}`} size={17} style={{ left: b + 30, top: b + h * 0.07 }} />
    {tl(name, 30, { left: b + 30, top: b + h * 0.3, color: T.color.ink }, false)}
    {role ? tl(role, 22, { left: b + 30, top: b + h * 0.53, color: T.color.inkSoft }, false) : null}
    {children}
  </Paper>;
};

const Card596: React.FC = () => {
  const L = LAY.g596; const b = L.w * T.shape.printBorder; const h = L.w / L.a; const d = E.G_dec;
  const ux = b + 40, uy = b + h * 0.78, uw = monoW(d.text.length, 30);
  return <Paper k="g596" src="doc.jpg" t0={E.G_card.t} r={-3} from={[-200, 60, -9]}>
    <Static t={E.G_card.t} text="PROJECT CODE NAME" size={20} style={{ left: b + 40, top: b + 34 }} />
    {tl("G_num", 190, { left: b + 40, top: b + 70, color: T.color.ink }, false)}
    {tl("G_dec", 30, { left: ux, top: uy - 40, color: T.color.ink }, false)}
    <svg width={L.w + 2 * b} height={h + 3 * b} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
      <PenPath d={`M${ux - 6},${uy + 6} Q${ux + uw / 2},${uy + 14} ${ux + uw + 10},${uy + 2}`} t={E.G_under.t} dur={E.G_under.dur} width={6} />
    </svg>
  </Paper>;
};

const KennedyCard: React.FC = () => {
  const { s } = useSec(); const dim = interpolate(s, [E.Q_dim.t, E.Q_dim.t + 0.8], [0, 0.38], clamp);
  return <PersonCard k="jfk" t0={E.H_card.t} r={2.5} no="61-01" name="H_name" role="H_role" from={[150, -60, 9]}>
    <div style={{ position: "absolute", inset: 0, background: `rgba(10,8,6,${dim})` }} />
    {tl("Q_nov", 26, { left: -24, top: -56, ...RED_TAPE })}
  </PersonCard>;
};

const JcsDoc: React.FC = () => {
  const L = LAY.jcs; const b = L.w * T.shape.printBorder; const h = L.w / L.a; const q = 22, lh = q * 1.15;
  const qx = b + 60, qy = b + h * 0.43; const u2 = [qx + monoW(10, q), qy + 1.65 * lh], u3 = [qx, qy + 2.65 * lh];
  return <Paper k="jcs" src="doc.jpg" t0={E.K_doc.t} r={-1.5} from={[0, 120, -6]}>
    {tl("K_head", 26, { left: b + 60, top: b + h * 0.07, color: T.color.ink }, false)}
    {tl("K_date", 22, { left: b + 60, top: b + h * 0.07 + 44 })}
    {tl("K_title", 28, { left: b + 60, top: b + h * 0.2, color: T.color.ink, lineHeight: 1.3 }, false)}
    {tl("L_quote", q, { left: qx, top: qy, color: T.color.inkSoft }, false)}
    <svg width={L.w + 2 * b} height={h + 3 * b} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
      <PenPath d={`M${u2[0]},${u2[1]} L${u2[0] + monoW(23, q)},${u2[1] + 3}`} t={E.L_under.t} dur={E.L_under.dur * 0.6} width={5} />
      <PenPath d={`M${u3[0]},${u3[1]} L${u3[0] + monoW(10, q)},${u3[1] + 2}`} t={E.L_under.t + E.L_under.dur * 0.6} dur={E.L_under.dur * 0.4} width={5} />
    </svg>
  </Paper>;
};

const Telegram: React.FC = () => {
  const L = LAY.tel; const b = L.w * T.shape.printBorder; const h = L.w / L.a;
  return <Paper k="tel" src="telegram.jpg" t0={E.N_tel.t} r={1.8} from={[0, 140, 7]}>
    {tl("N_head", 24, { left: b + 40, top: b + h * 0.04, color: T.color.ink }, false)}
    {tl("N_body", 26, { left: b + 40, top: b + h * 0.3, color: T.color.ink, lineHeight: 1.35 }, false)}
  </Paper>;
};

const PolicyDoc: React.FC = () => {
  const L = LAY.ppc; const b = L.w * T.shape.printBorder; const h = L.w / L.a;
  return <Paper k="ppc" src="doc.jpg" t0={E.S_doc.t} r={2} from={[220, -40, 8]}>
    <Static t={E.S_doc.t} text="DEPARTMENT OF STATE" size={20} style={{ left: b + 50, top: b + h * 0.05 }} />
    {tl("S_head", 24, { left: b + 50, top: b + h * 0.09, color: T.color.ink }, false)}
    {tl("S_title", 23, { left: b + 50, top: b + h * 0.24, color: T.color.ink, lineHeight: 1.35 }, false)}
  </Paper>;
};

const NumberCard: React.FC = () => {
  const { s } = useSec(); const L = LAY.num; const r = E.T_roll; if (s < r.t) return null;
  return <>
    <div style={{ position: "absolute", left: L.x - 400, width: 800, top: L.y - 150, textAlign: "center", fontFamily: T.font.serif, fontWeight: 700, fontSize: 200, color: T.color.title, textShadow: "0 6px 30px rgba(0,0,0,0.6)" }}>
      <span style={{ opacity: interpolate(s, [r.t2, r.t2 + 0.2], [0, 1], clamp) }}>4–</span><Roll from={r.from} to={r.to} t={r.t} t2={r.t2} />
    </div>
    {tl("T_lab", 30, { left: L.x - monoW(E.T_lab.text.length, 30) / 2 - 14, top: L.y + 110 })}
  </>;
};

const Memo: React.FC = () => {
  const L = LAY.memo; const b = L.w * T.shape.printBorder; const h = L.w / L.a; const q = 28;
  const yq = b + h * 0.36, y2 = b + h * 0.66;
  return <>
    {tl("V_date", 40, { left: L.x - L.w / 2 - 40, top: L.y - h / 2 - 150 })}
    <Paper k="memo" src="doc.jpg" t0={E.V_memo.t} r={-1} from={[-160, 120, -7]}>
      {tl("V_head", 30, { left: b + 70, top: b + h * 0.06, color: T.color.ink }, false)}
      <Static t={E.V_memo.t} text="SUBJECT: CHINESE NUCLEAR DEVELOPMENT" size={20} style={{ left: b + 70, top: b + h * 0.06 + 50 }} />
      {tl("W_r", 24, { left: b + 70, top: b + h * 0.19 })}
      {tl("W_m", 24, { left: b + 70 + 420, top: b + h * 0.19 })}
      {tl("W_b", 24, { left: b + 70, top: b + h * 0.19 + 56 })}
      {tl("W_c", 24, { left: b + 70 + 420, top: b + h * 0.19 + 56 })}
      {tl("X_quote", q, { left: b + 70, top: yq, color: T.color.ink, lineHeight: 1.3 }, false)}
      <Stamp text="NO STRIKE" t={E.X_stamp.t} x={b + L.w * 0.68} y={yq + 205} size={62} rot={-7} />
      {tl("Y_quote", q, { left: b + 70, top: y2, color: T.color.ink, lineHeight: 1.3 }, false)}
      <svg width={L.w + 2 * b} height={h + 3 * b} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
        <PenPath d={wobblyEllipse(b + 70 + monoW(14, q), y2 + 38, monoW(14, q) + 60, 70, 5)} t={E.Y_circle.t} dur={E.Y_circle.dur} width={6} />
      </svg>
    </Paper>
  </>;
};

const Strip: React.FC = () => {
  const { s } = useSec(); const L = LAY.strip; const ya = L.y; const ax = 5850, bx = 6900;
  const two = interpolate(s, [E.Z_strike.t + E.Z_strike.dur, E.Z_strike.t + E.Z_strike.dur + 0.2], [0, 1], clamp);
  const pin = (x: number, t: number) => s < t ? null : <div style={{ position: "absolute", left: x - 11, top: ya - 11, width: 22, height: 22, borderRadius: "50%", background: `radial-gradient(circle at 35% 35%, #e0605a, ${T.color.red} 55%, #5a0f12)`, boxShadow: "2px 4px 5px rgba(0,0,0,0.55)" }} />;
  return <>
    <svg width={9000} height={4500} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
      <StringLine a={[L.x0, ya]} b={[L.x1, ya]} t={E.Z_str.t} dur={E.Z_str.dur} sag={30} />
      <PenPath d={`M${ax + 60},${ya - 60} Q${(ax + bx) / 2},${ya - 230} ${bx + 40},${ya - 60}`} t={E.Z_strike.t} dur={E.Z_strike.dur} width={6} />
    </svg>
    {pin(ax, E.Z_a.t)}{pin(bx, E.Z_b.t)}
    {tl("Z_a", 28, { left: ax - 40, top: ya + 30 })}
    {tl("Z_b", 28, { left: bx - 40, top: ya + 30 })}
    <div style={{ position: "absolute", left: (ax + bx) / 2 - 90, top: ya - 250, fontFamily: T.font.mono, fontWeight: 700, fontSize: 40, color: T.color.red, opacity: two, letterSpacing: "0.08em" }}>2 DAYS</div>
  </>;
};

const Memo69: React.FC = () => {
  const { s } = useSec(); const L = LAY.m69; const b = L.w * T.shape.printBorder; const h = L.w / L.a; const y = E.AA_year;
  const op = interpolate(s, [y.t - 0.05, y.t + 0.12], [0, 1], clamp);
  return <>
    {s >= y.t - 0.05 ? <div style={{ position: "absolute", left: L.x - 400, width: 800, top: L.y - h / 2 - 260, textAlign: "center", fontFamily: T.font.serif, fontWeight: 700, fontSize: 150, color: T.color.title, opacity: op, textShadow: "0 6px 30px rgba(0,0,0,0.6)" }}>
      <Roll from={y.from} to={y.to} t={y.t} t2={y.t2} /><span style={{ color: T.color.red }}>.</span></div> : null}
    <Paper k="m69" src="doc.jpg" t0={E.AA_memo.t} r={2.2} from={[200, 100, 8]}>
      <Static t={E.AA_memo.t} text="MEMORANDUM OF CONVERSATION" size={22} style={{ left: b + 50, top: b + h * 0.07 }} />
      {tl("AA_head", 26, { left: b + 50, top: b + h * 0.07 + 46, color: T.color.ink }, false)}
      {tl("AA_body", 28, { left: b + 50, top: b + h * 0.36, color: T.color.ink, lineHeight: 1.35 }, false)}
    </Paper>
  </>;
};

// world-space links: Harriman's route to Moscow, string Harriman <-> Khrushchev
const Links: React.FC = () => {
  const { s } = useSec(); const H = LAY.har, KH = LAY.kh; const MOS = LAY.pl.mos as [number, number];
  const hk: K[] = [{ t: E.M_card.t, x: H.x, y: H.y, s: 1, r: -2 }], kk: K[] = [{ t: E.N_kh.t, x: KH.x, y: KH.y, s: 1, r: 3 }];
  const top = [H.x - 60, H.y - printBox(H.w, H.a).H / 2];
  return <svg width={9000} height={4500} style={{ position: "absolute", left: 0, top: 0, overflow: "visible" }}>
    <RouteLine d={`M${top[0]},${top[1]} Q${(top[0] + MOS[0]) / 2 + 300},${(top[1] + MOS[1]) / 2 - 500} ${MOS[0] + 10},${MOS[1] + 10}`} t={E.M_route.t} dur={E.M_route.dur} width={9} />
    {s >= E.N_kh.t + 0.3 ? <StringLine a={pinAt(H.w, H.a, hk, s)} b={pinAt(KH.w, KH.a, kk, s)} t={E.N_str.t} dur={E.N_str.dur} sag={90} /> : null}
  </svg>;
};

export const UsChinaBomb: React.FC = () => {
  const { s } = useSec(); const end = interpolate(s, [TL.duration - 0.6, TL.duration], [0, 1], clamp);
  const H = LAY.har, KH = LAY.kh;
  return <AbsoluteFill style={{ background: T.color.desk }}>
    <Gate shakes={[E.A_flash.t, E.C_target.t, E.O_stamp.t, E.X_stamp.t, E.AD_stamp.t]}>
      <WorldCam keys={TL.cam}>
        <WorldDesk w={9000} h={4200} />
        <DateCard />
        <MapSheet />
        <Card596 />
        <KennedyCard />
        <JcsDoc />
        <PersonCard k="har" t0={E.M_card.t} r={-2} no="63-07" name="M_name" from={[220, 40, -8]}>
          {tl("M_lab", 26, { left: -20, top: printBox(H.w, H.a).H - 10 })}
        </PersonCard>
        <Telegram />
        <PersonCard k="kh" t0={E.N_kh.t} r={3} no="USSR-01" name="N_khname" from={[300, -60, 10]}>
          <Stamp text="NO DEAL" t={E.O_stamp.t} x={(KH.w + 2 * KH.w * T.shape.printBorder) / 2} y={printBox(KH.w, KH.a).H * 0.68} size={64} rot={-10} />
        </PersonCard>
        <PersonCard k="bun" t0={E.P_card.t} r={-2.5} no="61-04" name="P_name" role="P_role" from={[-200, 80, -9]} />
        <PersonCard k="lbj" t0={E.R_card.t} r={1.5} no="63-11" name="R_name" role="R_role" from={[0, -120, 6]} />
        <PolicyDoc />
        <NumberCard />
        <Memo />
        <Strip />
        <Memo69 />
        <Links />
      </WorldCam>
      <AbsoluteFill style={{ isolation: "isolate" }}><Stamp text="CASE CLOSED" t={E.AD_stamp.t} x={960} y={560} size={96} rot={-8} /></AbsoluteFill>
    </Gate>
    <BurnFlash t={E.A_flash.t} dur={0.7} color="255,240,214" />
    <BurnFlash t={E.CH1.t} dur={0.45} />
    <BurnFlash t={E.CH2.t} dur={0.45} />
    <FilmLayer vignette={0.86} />
    <AbsoluteFill style={{ background: "#000", opacity: end }} />
    <Audio src={staticFile(DIR + "mix.wav")} />
  </AbsoluteFill>;
};
export const DURATION = TL.duration;

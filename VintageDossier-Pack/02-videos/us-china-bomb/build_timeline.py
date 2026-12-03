#!/usr/bin/env python3
"""build_timeline.py <vo_dir> <out timeline.json> <map json>: word-locked events + SFX for us-china-bomb."""
import json, sys, re
vo, out = sys.argv[1:3]
S = json.load(open(f'{vo}/sentences.json')); WD = json.load(open(f'{vo}/words_est.json'))
sw, i = [], 0
for s in S:
    n = len(s['text'].split()); sw.append(WD[i:i + n]); i += n
def W(si, word, k=1, end=False):
    c = 0
    for w in sw[si - 1]:
        if w['word'].lower().startswith(word.lower()):
            c += 1
            if c == k: return round(w['end'] if end else w['start'], 3)
    raise KeyError(f'{si}:{word}')
T0 = lambda si: S[si - 1]['t0']; T1 = lambda si: S[si - 1]['t1']
ev, sfx = {}, [{"t": 0, "name": "projector", "gain": -27, "loop": True}]
def ty(k, t, text, cps=22, ding=False): ev[k] = {"kind": "type", "t": round(t, 3), "text": text, "cps": cps, "ding": ding}
def at(k, t, kind="hit", dur=0.5, **kw): ev[k] = {"kind": kind, "t": round(t, 3), "dur": dur, **kw}
def fx(t, name, gain): sfx.append({"t": round(max(0, t), 3), "name": name, "gain": gain})
# --- cold open
ty("A_day", T0(1), "16 OCTOBER", 14, True)
ev["A_year"] = {"kind": "roll", "t": W(1, "nineteen"), "t2": W(1, "sixty-four", end=True) + 0.2, "from": 1959, "to": 1964}
at("A_flash", W(1, "flash")); fx(W(1, "flash") - 0.05, "boom", -8)
ty("A_lop", W(1, "Lop") + 0.05, "LOP NUR, XINJIANG", 20)
at("B_china", W(2, "China"), "focus"); fx(W(2, "China"), "beep", -24)
ty("B_596", W(2, "exploded"), "TEST 596: ABOUT 22 KILOTONS", 24, True)
at("C_circle", W(3, "studied"), "draw", 0.5); fx(W(3, "studied"), "pen", -15)
at("C_target", W(3, "destroy")); fx(W(3, "destroy"), "stamp", -11)
at("D_pull", W(4, "why"))
# --- chapter 1
at("CH1", T0(5) - 0.3); fx(T0(5) - 0.32, "flash", -16)
ty("E_june", W(5, "June"), "JUNE 1959", 18)
at("E_moscow", W(5, "Moscow"), "focus"); fx(W(5, "Moscow"), "beep", -24)
at("E_arrow", W(5, "give"), "draw", 0.6); fx(W(5, "give"), "whip", -19)
at("E_cross", W(5, "bomb", 1) , "draw", 0.35); fx(W(5, "bomb"), "pen", -15)
at("F_route", W(6, "advisers"), "draw", 1.6)
ty("F_lab", W(6, "packed"), "1960: SOVIET EXPERTS LEAVE", 26, True)
at("G_card", W(7, "scientists") - 0.15, "drop"); fx(W(7, "scientists") - 0.2, "paper", -15)
ty("G_num", W(7, "five"), "596", 8)
ty("G_dec", W(7, "month"), "59 / 6  =  JUNE 1959", 24, True)
at("G_under", W(7, "betrayal"), "draw", 0.4); fx(W(7, "betrayal"), "pen", -15)
at("H_card", W(8, "President") - 0.15, "drop"); fx(W(8, "President") - 0.2, "paper", -15)
ty("H_name", W(8, "John"), "KENNEDY, JOHN F.", 22)
ty("H_role", W(8, "saw"), "PRESIDENT, 1961-63", 24)
at("I_allies", W(9, "shake"), "focus", stagger=0.3)
for j in range(5): fx(W(9, "shake") + j * 0.3, "pin", -18)
at("J_plane", W(10, "spy") - 0.2, "icon", T1(10) - W(10, "spy") + 0.2); fx(W(10, "spy") - 0.2, "plane", -17)
at("J_lan", W(10, "Lanzhou"), "icon"); ty("J_lanL", W(10, "Lanzhou") + 0.1, "LANZHOU: URANIUM PLANT", 30)
at("J_lop", W(10, "Lop"), "icon"); ty("J_lopL", W(10, "Lop") + 0.1, "LOP NUR: TEST SITE", 30)
at("K_doc", W(11, "April") - 0.25, "drop"); fx(W(11, "April") - 0.3, "paper", -14)
ty("K_date", W(11, "April"), "29 APRIL 1963", 20)
ty("K_head", W(11, "Joint"), "JOINT CHIEFS OF STAFF", 26)
ty("K_title", W(11, "delivered"), "STUDY OF CHINESE\nCOMMUNIST VULNERABILITY", 30, True)
ty("L_quote", T0(12), "\"...THE CAPABILITY OF DESTROYING\nEITHER BY CONVENTIONAL OR NUCLEAR\nAIR ATTACK THE IDENTIFIED CHICOM\nATOMIC ENERGY FACILITIES.\"", 32)
at("L_under", W(12, "nuclear"), "draw", 0.6); fx(W(12, "nuclear"), "pen", -15)
at("M_card", W(13, "envoy") - 0.15, "drop"); fx(W(13, "envoy") - 0.2, "paper", -15)
ty("M_name", W(13, "Averell"), "HARRIMAN, W. AVERELL", 26)
at("M_route", W(13, "flew"), "draw", 1.3); fx(W(13, "flew"), "whip", -16)
ty("M_lab", W(13, "test"), "MOSCOW, JULY 1963", 22)
at("N_tel", W(14, "secret") - 0.15, "drop"); fx(W(14, "secret") - 0.2, "paper", -14)
ty("N_head", W(14, "instructions"), "TELEGRAM 15 JULY 1963: TO HARRIMAN", 30)
at("N_kh", W(14, "Khrushchev") - 0.1, "drop"); fx(W(14, "Khrushchev") - 0.15, "paper", -15)
ty("N_khname", W(14, "Khrushchev") + 0.2, "KHRUSHCHEV, NIKITA S.", 26)
ty("N_body", W(14, "about"), "\"...HIS WILLINGNESS EITHER TO TAKE\nSOVIET ACTION OR TO ACCEPT US\nACTION AIMED IN THIS DIRECTION.\"", 34)
at("N_str", W(14, "stopping"), "draw", 0.4); fx(W(14, "stopping"), "string", -15)
at("O_stamp", W(15, "no")); fx(W(15, "no"), "stamp", -10)
at("P_card", W(16, "adviser") - 0.1, "drop"); fx(W(16, "adviser") - 0.15, "paper", -15)
ty("P_name", W(16, "McGeorge"), "BUNDY, McGEORGE", 22)
ty("P_role", W(16, "Bundy") + 0.2, "NATIONAL SECURITY ADVISER", 30)
at("P_taiwan", W(16, "commandos"), "focus"); fx(W(16, "commandos"), "beep", -24)
at("P_boat", W(16, "raids"), "icon", 1.8)
ty("Q_nov", W(17, "November"), "22 NOVEMBER 1963: DALLAS", 24, True)
at("Q_dim", W(17, "assassinated"), "hit", 0.8)
# --- chapter 2
at("CH2", T0(18) - 0.25); fx(T0(18) - 0.3, "flash", -14)
at("R_card", T0(18), "drop"); fx(T0(18) - 0.05, "paper", -15)
ty("R_name", W(18, "Lyndon"), "JOHNSON, LYNDON B.", 24)
ty("R_role", W(18, "Johnson") + 0.25, "PRESIDENT FROM 22 NOV 1963", 30)
at("S_doc", W(19, "State") - 0.15, "drop"); fx(W(19, "State") - 0.2, "paper", -14)
ty("S_head", W(19, "State"), "POLICY PLANNING COUNCIL\n14 APRIL 1964", 30)
ty("S_title", W(19, "study"), "AN EXPLORATION OF THE POSSIBLE\nBASES FOR ACTION AGAINST THE\nCHINESE COMMUNIST NUCLEAR\nFACILITIES", 36)
ev["T_roll"] = {"kind": "roll", "t": W(20, "delay"), "t2": W(20, "five", end=True), "from": 0, "to": 5}
ty("T_lab", W(20, "years"), "YEARS OF DELAY, AT BEST", 26, True)
at("U_arrow", W(21, "drag"), "draw", 0.8); fx(W(21, "drag"), "whip", -16)
ty("U_lab", W(21, "war"), "RISK: ANOTHER WAR IN ASIA", 26)
ty("V_date", W(22, "September"), "15 SEPTEMBER 1964", 20, True)
at("V_memo", W(22, "September") + 0.1, "drop"); fx(W(22, "September") + 0.05, "paper", -14)
ty("V_head", W(22, "advisers"), "MEMORANDUM FOR THE RECORD", 26)
for k, w, txt in [("W_r", "Rusk", "RUSK: STATE"), ("W_m", "McNamara", "McNAMARA: DEFENSE"), ("W_b", "Bundy", "BUNDY: WHITE HOUSE"), ("W_c", "McCone", "McCONE: CIA")]:
    ty(k, W(23, w), txt, 26)
ty("X_quote", T0(24), "\"WE ARE NOT IN FAVOR OF UNPROVOKED\nUNILATERAL U.S. MILITARY ACTION\nAGAINST CHINESE NUCLEAR\nINSTALLATIONS AT THIS TIME.\"", 44)
at("X_stamp", W(24, "attack")); fx(W(24, "attack"), "stamp", -10)
ty("Y_quote", W(25, "would"), "\"WE WOULD PREFER TO HAVE A\nCHINESE TEST TAKE PLACE...\"", 36)
at("Y_circle", W(25, "test"), "draw", 0.5); fx(W(25, "test"), "pen", -15)
at("Z_str", T0(26) - 0.1, "draw", 0.5); fx(T0(26) - 0.1, "string", -15)
ty("Z_b", W(26, "blast"), "16 OCT 1964\nTEST 596", 22)
ty("Z_a", W(26, "Khrushchev"), "14 OCT 1964\nKHRUSHCHEV OUSTED", 26)
at("Z_strike", W(26, "power"), "draw", 0.35); fx(W(26, "power"), "pen", -15)
ev["AA_year"] = {"kind": "roll", "t": W(27, "Five"), "t2": W(27, "later", end=True) + 0.2, "from": 1964, "to": 1969}
at("AA_memo", W(27, "Soviet") - 0.15, "drop"); fx(W(27, "Soviet") - 0.2, "paper", -14)
ty("AA_head", W(27, "diplomat"), "18 AUGUST 1969: WASHINGTON", 26)
ty("AA_body", W(27, "asked"), "SOVIET DIPLOMAT B. DAVYDOV\nASKS STATE DEPT. OFFICIAL\nW. STEARMAN A QUESTION", 34)
at("AB_ussr", W(28, "Moscow"), "focus"); fx(W(28, "Moscow"), "beep", -24)
at("AB_arrow", W(28, "destroyed"), "draw", 0.7); fx(W(28, "destroyed"), "whip", -16)
ty("AB_q", W(28, "What"), "WHAT WOULD AMERICA DO?", 24)
at("AC_pull", T0(29))
at("AD_stamp", W(30, "knows")); fx(W(30, "knows"), "stamp", -9)
# --- layout (world px) + camera: single source for the TSX
import math
MP = json.load(open(sys.argv[3]))['proj'] if len(sys.argv) > 3 else None
MAP = {"x": 2400, "y": 200, "s": 0.6}
def mw(lon, lat): return [round(MAP["x"] + (lon - MP['lon0']) * MP['c'] * MP['k'] * MAP["s"], 1), round(MAP["y"] + (MP['latTop'] - lat) * MP['k'] * MAP["s"], 1)]
PL = {"lop": mw(89.8, 40.8), "lan": mw(103.8, 36.06), "bei": mw(116.4, 39.9), "mos": mw(37.6, 55.75), "tai": mw(121.5, 25.0), "fuj": mw(119.3, 26.1), "tok": mw(139.7, 35.7)}
lay = {"map": MAP, "pl": PL,
  "g596": {"x": 1500, "y": 2200, "w": 700, "a": 1.45}, "jfk": {"x": 2450, "y": 2250, "w": 640, "a": 1.6},
  "jcs": {"x": 3450, "y": 2300, "w": 760, "a": 0.77}, "har": {"x": 4500, "y": 2100, "w": 560, "a": 1.6},
  "tel": {"x": 4950, "y": 2850, "w": 900, "a": 1.75}, "kh": {"x": 5550, "y": 2150, "w": 560, "a": 1.6},
  "bun": {"x": 3350, "y": 3200, "w": 560, "a": 1.6}, "lbj": {"x": 6000, "y": 500, "w": 620, "a": 1.6},
  "ppc": {"x": 6950, "y": 700, "w": 700, "a": 0.77}, "num": {"x": 6000, "y": 1250},
  "memo": {"x": 6500, "y": 2350, "w": 1000, "a": 0.77}, "strip": {"y": 3450, "x0": 5600, "x1": 7300},
  "m69": {"x": 8200, "y": 3350, "w": 820, "a": 1.45}}
E = lambda k: ev[k]["t"]
L = lambda k: (lay[k]["x"], lay[k]["y"])
shots = [  # (arrive t, (x,y), z at arrival, z before leaving, glide dur, mid-zoom factor)
 (0, (960, 540), 1.0, 1.06, 0, 0),
 (E("A_flash"), PL["lop"], 1.3, 1.42, 0.8, 0.5),
 (E("B_china") + 0.1, (3850, 850), 0.85, 0.92, 0.6, 1),
 (E("C_circle"), PL["lop"], 1.3, 1.4, 0.6, 1),
 (E("D_pull") + 0.6, (3550, 800), 0.6, 0.64, 1.0, 1),
 (T0(5), (3390, 580), 0.92, 1.0, 0.7, 1),
 (E("G_card"), L("g596"), 1.08, 1.16, 1.0, 0.55),
 (E("H_card"), L("jfk"), 1.05, 1.12, 0.8, 0.75),
 (W(9, "communist") + 0.5, (4200, 900), 0.95, 1.02, 1.0, 0.55),
 (T0(10) + 0.2, (3900, 880), 1.1, 1.18, 0.5, 1),
 (E("K_doc"), (3450, 2250), 0.95, 1.0, 1.0, 0.55),
 (T0(12), (3450, 2420), 1.15, 1.2, 0.5, 1),
 (E("M_card"), L("har"), 1.1, 1.12, 0.8, 0.75),
 (E("M_route") + 0.5, (3600, 1250), 0.5, 0.52, 0.7, 1),
 (E("N_tel"), (4950, 2820), 1.0, 1.04, 0.7, 1),
 (E("N_kh") + 0.2, (5100, 2520), 0.75, 0.78, 0.6, 1),
 (E("O_stamp") - 0.1, L("kh"), 1.15, 1.2, 0.5, 1),
 (E("P_card"), L("bun"), 1.1, 1.15, 0.9, 0.55),
 (W(16, "commandos"), (4150, 1040), 1.3, 1.38, 0.9, 0.5),
 (E("Q_nov"), L("jfk"), 1.1, 1.18, 0.9, 0.55),
 (E("R_card") + 0.15, L("lbj"), 1.05, 1.1, 0.5, 1),
 (E("S_doc"), L("ppc"), 1.0, 1.06, 0.6, 0.8),
 (E("T_roll"), L("num"), 1.1, 1.16, 0.6, 0.8),
 (E("U_arrow"), (4250, 950), 0.9, 0.96, 0.9, 0.6),
 (E("V_date"), (6500, 2000), 0.85, 0.95, 1.0, 0.6),
 (E("X_quote"), (6500, 2350), 1.1, 1.14, 0.5, 1),
 (E("Y_quote"), (6500, 2620), 1.1, 1.14, 0.5, 1),
 (E("Z_str"), (6450, 3420), 1.05, 1.1, 0.7, 0.8),
 (E("AA_year"), (8200, 3150), 0.9, 0.96, 0.8, 0.8),
 (W(28, "What"), (3200, 640), 0.95, 1.0, 1.0, 0.4),
 (E("AC_pull") + 1.4, (5100, 1750), 0.36, 0.38, 1.4, 1),
]
cam, roll = [], 1.5
for i, (ta, (x, y), z0, z1, dur, mf) in enumerate(shots):
    if i:
        pt, (px, py), pz0, pz1, _, _ = shots[i - 1]
        lv = ta - dur; assert lv > pt + 0.3, (i, lv, pt)
        cam.append({"t": round(lv, 3), "x": px, "y": py, "z": pz1, "r": 0})
        if mf < 1:
            roll = -roll; cam.append({"t": round(ta - dur / 2, 3), "x": (px + x) / 2, "y": (py + y) / 2, "z": round(min(pz1, z0) * mf, 3), "r": roll})
        if math.hypot(x - px, y - py) > 500: fx(lv - 0.05, "whip", -18 if dur >= 0.7 else -20)
    cam.append({"t": round(ta, 3), "x": x, "y": y, "z": z0, "r": 0})
cam.append({"t": round(S[-1]['t1'] + 1.0, 3), "x": shots[-1][1][0], "y": shots[-1][1][1], "z": shots[-1][3], "r": 0})
dur = round(S[-1]['t1'] + 1.0, 3)
json.dump({"fps": 30, "duration": dur, "cam": cam, "lay": lay, "sent": [[s['t0'], s['t1']] for s in S], "ev": ev, "sfx": sfx}, open(out, 'w'), indent=1)
print('timeline ok', dur, 's,', len(ev), 'events,', len(sfx), 'sfx')

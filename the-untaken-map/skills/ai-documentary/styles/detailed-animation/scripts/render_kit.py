"""Detailed Animation starter kit: draws a demo shot (warm room, chibi kid idle + push-in) to MP4.
Usage: python render_kit.py out.mp4 [seconds]
"""
import sys, math, subprocess, random
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS, SS = 1920, 1080, 30, 2
OUT = "#1a1410"

def shade(hex_, k=0.75):
    h = hex_.lstrip("#"); r, g, b = (int(h[i:i+2], 16) for i in (0, 2, 4))
    return (int(r*k), int(g*k), int(b*k*0.95))

def poly(d, pts, fill, w=5):
    d.polygon([(x*SS, y*SS) for x, y in pts], fill=fill, outline=OUT, width=w*SS)

def ell(d, box, fill, w=5):
    d.ellipse([v*SS for v in box], fill=fill, outline=OUT, width=w*SS)

def room(d):
    poly(d, [(0,0),(W,0),(W,H),(0,H)], "#6b4524", 0)
    poly(d, [(260,120),(1660,120),(1660,760),(260,760)], "#c89a5a", 3)          # back wall
    for x in range(300, 1660, 90):                                                # wallpaper dots
        for y in range(160, 740, 90):
            d.ellipse([(x-6)*SS,(y-6)*SS,(x+6)*SS,(y+6)*SS], fill=shade("#c89a5a", .82))
    poly(d, [(0,0),(260,120),(260,760),(0,H)], shade("#c89a5a"), 3)               # side walls
    poly(d, [(W,0),(1660,120),(1660,760),(W,H)], shade("#c89a5a"), 3)
    poly(d, [(260,760),(1660,760),(W,H),(0,H)], "#7a4a2a", 3)                     # floor
    poly(d, [(560,820),(1360,820),(1500,980),(420,980)], "#a8322e", 3)            # rug
    poly(d, [(1180,430),(1420,430),(1420,620),(1180,620)], "#3b3b3b", 4)          # CRT TV
    poly(d, [(1205,452),(1395,452),(1395,598),(1205,598)], "#6fa3b3", 3)
    poly(d, [(1160,620),(1440,620),(1440,760),(1160,760)], "#8a5e34", 4)
    ell(d, (330,380,430,480), "#f2b04a", 4)                                       # lamp
    poly(d, [(372,480),(388,480),(388,760),(372,760)], "#3a2a1a", 3)

def chibi(d, cx, base, t):
    bob = math.sin(t*math.pi) * 3
    blink = (t % 4) < 0.07
    y = base + bob
    poly(d, [(cx-55,y-170),(cx+55,y-170),(cx+60,y-40),(cx-60,y-40)], "#5b8fd6")   # body
    poly(d, [(cx-50,y-40),(cx-8,y-40),(cx-10,y),(cx-48,y)], shade("#5b8fd6"))      # legs
    poly(d, [(cx+8,y-40),(cx+50,y-40),(cx+48,y),(cx+10,y)], shade("#5b8fd6"))
    ell(d, (cx-95,y-360,cx+95,y-160), "#f1c9a0")                                  # head
    d.chord([(cx-98)*SS,(y-372)*SS,(cx+98)*SS,(y-230)*SS], 180, 360, fill="#2a1d14", outline=OUT, width=5*SS)  # hair
    for ex in (cx-38, cx+38):                                                     # eyes
        if blink:
            d.line([(ex-14)*SS,(y-262)*SS,(ex+14)*SS,(y-262)*SS], fill=OUT, width=5*SS)
        else:
            ell(d, (ex-14,y-280,ex+14,y-246), OUT, 1)
            d.ellipse([(ex-6)*SS,(y-276)*SS,(ex+2)*SS,(y-268)*SS], fill="white")
    d.arc([(cx-18)*SS,(y-235)*SS,(cx+18)*SS,(y-210)*SS], 20, 160, fill=OUT, width=4*SS)

def grade(img, t, dur):
    s = 1 + 0.06 * (0.5 - 0.5*math.cos(math.pi*min(t/dur, 1)))                     # eased push-in
    w, h = int(W/s), int(H/s)
    img = img.crop(((W-w)//2, (H-h)//2, (W-w)//2+w, (H-h)//2+h)).resize((W, H), Image.LANCZOS)
    vig = Image.new("L", (W//8, H//8), 0); vd = ImageDraw.Draw(vig)
    vd.ellipse([-W//32, -H//32, W//8+W//32, H//8+H//32], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(18)).resize((W, H))
    img = Image.composite(img, Image.new("RGB", (W, H), "#0b0806"), vig)
    noise = Image.effect_noise((W//2, H//2), 10).resize((W, H)).convert("RGB")
    return Image.blend(img, noise, 0.03)

def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "demo.mp4"
    dur = float(sys.argv[2]) if len(sys.argv) > 2 else 4
    ff = subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),
                           "-i","-","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",out], stdin=subprocess.PIPE)
    for f in range(int(dur*FPS)):
        t = f / FPS
        big = Image.new("RGB", (W*SS, H*SS)); d = ImageDraw.Draw(big)
        room(d); chibi(d, 860, 900, t)
        frame = grade(big.resize((W, H), Image.LANCZOS), t, dur)
        ff.stdin.write(frame.tobytes())
    ff.stdin.close(); ff.wait()

if __name__ == "__main__":
    main()

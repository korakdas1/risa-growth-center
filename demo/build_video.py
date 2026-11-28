"""Frames + captions -> a silent captioned MP4 (1600x900, ~6 s per frame, caption bar at the bottom)."""
import json, os, subprocess, sys, tempfile, textwrap

FR, OUT = sys.argv[1], sys.argv[2]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
caps = json.load(open(os.path.join(FR, "captions.json")))
tmp = tempfile.mkdtemp(prefix="demo-video-")
segs = []
title = os.path.join(tmp, "title.txt")
open(title, "w").write("CampusFest Growth Center: live demo")
sub = os.path.join(tmp, "sub.txt")
open(sub, "w").write("Korak Das (EP22B031) - RISA Labs Growth APM, Challenge A - silent walkthrough of the live app")
first = os.path.join(FR, "01.png")
seg = os.path.join(tmp, "s00.mp4")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", "3", "-i", first, "-vf",
                f"scale=1600:900,boxblur=8,drawbox=x=0:y=0:w=iw:h=ih:color=black@0.55:t=fill,"
                f"drawtext=fontfile={BOLD}:textfile={title}:fontcolor=white:fontsize=56:x=(w-tw)/2:y=(h/2)-60,"
                f"drawtext=fontfile={FONT}:textfile={sub}:fontcolor=white:fontsize=26:x=(w-tw)/2:y=(h/2)+20,format=yuv420p",
                "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", seg], check=True)
segs.append(seg)
for i, cap in enumerate(caps, 1):
    img = os.path.join(FR, f"{i:02d}.png")
    tf = os.path.join(tmp, f"c{i:02d}.txt")
    lines = textwrap.wrap(f"{i}/{len(caps)}  {cap}", 100)
    open(tf, "w").write("\n".join(lines))
    bar = 40 + 34 * len(lines)
    seg = os.path.join(tmp, f"s{i:02d}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", "6", "-i", img, "-vf",
                    f"scale=1600:900,drawbox=x=0:y=ih-{bar}:w=iw:h={bar}:color=black@0.78:t=fill,"
                    f"drawtext=fontfile={FONT}:textfile={tf}:fontcolor=white:fontsize=26:line_spacing=8:x=30:y=h-{bar}+20,format=yuv420p",
                    "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p", seg], check=True)
    segs.append(seg)
lst = os.path.join(tmp, "list.txt")
open(lst, "w").write("".join(f"file '{s}'\n" for s in segs))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", OUT], check=True)
print(OUT, os.path.getsize(OUT) // 1024, "KB")

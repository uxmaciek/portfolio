"""Render portrait (mobile) engine scenes: 996x1080 design -> 664x720 output.  usage: python3 render_m.py <scene_fn> [still T png]"""
import sys, engine
engine.DESIGN_W, engine.OUT_W = 996, 664          # OS stays 2/3
from scenes import SCENES
fn = sys.argv[1]; sc = SCENES[fn]()
if len(sys.argv) > 2 and sys.argv[2] == "still":
    sc.still(float(sys.argv[3]), sys.argv[4]); sys.exit()
slug = sc.name
sc.render(f"master/{slug}.mkv"); sc.still(0, f"master/{slug}.png"); print("rendered", slug)

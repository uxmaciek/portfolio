import sys, time, subprocess
from scenes import SCENES
names = sys.argv[1:] or list(SCENES)
for n in names:
    sc = SCENES[n](); slug = sc.name
    t0 = time.time()
    sc.render(f"master/{slug}.mkv")
    sc.still(0, f"master/{slug}.png")
    print(f"rendered {slug} in {time.time()-t0:.0f}s", flush=True)

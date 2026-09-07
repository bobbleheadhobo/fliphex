import bpy, math, os, re, time, requests

# ------------------------------------------------ parse small_world.c into a 2D bit array
def parse_c_file(path):
    txt = open(path, 'r', encoding='utf-8').read()
    m = re.search(r"\{\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,", txt)
    if not m:
        raise RuntimeError("Couldn't parse width/height/bpp")
    w, h, bpp = map(int, m.groups())
    if bpp != 3:
        raise RuntimeError("Only RGB(3) supported")
    frags = re.findall(r'"((?:\\.|[^"\\])*)"', txt)[1:]
    raw   = ''.join(frags) \
           .encode('utf-8') \
           .decode('unicode_escape') \
           .encode('latin-1')
    raw   = raw[: w * h * 3]
    bits  = [
        [
            1 if raw[(y*w + x)*3:(y*w + x)*3+3] == b'\x00\x00\x00'
              else 0
            for x in range(w)
        ]
        for y in range(h)
    ]
    return w, h, bits

# ------------------------------------------------ Bresenham line for continuous track
def bresenham_line(x0, y0, x1, y1):
    pts = []
    dx, dy = abs(x1 - x0), abs(y1 - y0)
    sx, sy = (1 if x1 > x0 else -1), (1 if y1 > y0 else -1)
    if dx > dy:
        err = dx/2
        while x0 != x1:
            pts.append((x0, y0))
            err -= dy
            if err < 0:
                y0 += sy
                err += dx
            x0 += sx
    else:
        err = dy/2
        while y0 != y1:
            pts.append((x0, y0))
            err -= dx
            if err < 0:
                x0 += sx
                err += dy
            y0 += sy
    pts.append((x1, y1))
    return pts

# ------------------------------------------------ fetch ISS track in ≤10‐timestamp batches
def fetch_iss_track(minutes=90, step=60, batch=10):
    now_ts = int(time.time())
    times  = [now_ts - i*step for i in range(minutes)]
    url    = "https://api.wheretheiss.at/v1/satellites/25544/positions"
    track  = []
    for i in range(0, len(times), batch):
        chunk = times[i:i+batch]
        params = {"timestamps": ",".join(str(t) for t in chunk)}
        resp = requests.get(url, params=params)
        resp.raise_for_status()
        for p in resp.json():
            track.append((p['latitude'], p['longitude']))
        time.sleep(1.0)  # respect 1 req/sec limit
    return track

# ------------------------------------------------ display & grid settings
proj_dir        = os.path.dirname(bpy.data.filepath)
cfile           = os.path.join(proj_dir, "medium_world.c")

GRID_W, GRID_H  = 100, 60
IMAGE_OFFSET_X  = 0
IMAGE_OFFSET_Y  = 4

FPS             = bpy.context.scene.render.fps
FLIP_TIME_MS    = 150

HEX_DIA         = 0.020
ROW_SPACING     = math.sqrt(3)*HEX_DIA/2
COL_SPACING     = HEX_DIA

# ------------------------------------------------ FlipDot helper
cells = []
class FlipDot:
    def __init__(self, leaf):
        self.leaf  = leaf
        self.state = None
    def flip_to(self, state, now):
        if state == self.state:
            return
        self.state = state
        frames = int(FLIP_TIME_MS * FPS / 1000)
        s, e   = now, now + frames
        a0, a1 = (0, -math.pi) if state else (-math.pi, 0)
        self.leaf.rotation_euler = (0, a0, 0)
        self.leaf.keyframe_insert("rotation_euler", frame=s)
        self.leaf.rotation_euler = (0, a1, 0)
        self.leaf.keyframe_insert("rotation_euler", frame=e)

def set_dot(x, y, st):
    cells[y][x].flip_to(st, bpy.context.scene.frame_current)

# ------------------------------------------------ build / clear grid
def clear_grid():
    for o in list(bpy.data.objects):
        if o.name.startswith(("Base_","Leaf_")):
            bpy.data.objects.remove(o, do_unlink=True)

def build_grid():
    global cells
    cells = []
    leaf_t = bpy.data.objects['Leaf']
    base_t = bpy.data.objects['Base']
    off    = leaf_t.location - base_t.location
    for y in range(GRID_H):
        row = []
        for x in range(GRID_W):
            dx = x*COL_SPACING + (COL_SPACING/2 if y & 1 else 0)
            dy = y*ROW_SPACING
            b = base_t.copy(); b.data = base_t.data
            l = leaf_t.copy(); l.data = leaf_t.data
            bpy.context.collection.objects.link(b)
            bpy.context.collection.objects.link(l)
            b.location = (dx, dy, 0)
            l.location = (dx+off.x, dy+off.y, off.z)
            b.name = f"Base_{x}_{y}"
            l.name = f"Leaf_{x}_{y}"
            row.append(FlipDot(l))
        cells.append(row)

# ------------------------------------------------ globals for dynamic update
last_fetch_frame = -FPS*60  # force fetch immediately
IMAGE_W = IMAGE_H = 0
image_bits = []
track_coords = []
track_pts = set()
blink = False

# ------------------------------------------------ single function to fetch & redraw static parts
def fetch_and_draw():
    global track_coords, track_pts

    # fetch new lat/lon list
    latlons = fetch_iss_track()

    # map to grid coords (cartesian Y: -90→0, +90→GRID_H)
    track_coords = []
    for lat, lon in latlons:
        gx = int((lon + 180)/360 * GRID_W) + IMAGE_OFFSET_X
        gy = int((lat +  90)/180 * GRID_H) + IMAGE_OFFSET_Y
        if 0 <= gx < GRID_W and 0 <= gy < GRID_H:
            track_coords.append((gx, gy))

    # build continuous line, skipping date‐line wrap
    track_pts.clear()
    for (x0,y0),(x1,y1) in zip(track_coords, track_coords[1:]):
        if abs(x1 - x0) > GRID_W // 2:
            continue
        for pt in bresenham_line(x0, y0, x1, y1):
            track_pts.add(pt)
    track_pts.add(track_coords[-1])

    # redraw base image inverted
    for y_img in range(IMAGE_H):
        for x_img in range(IMAGE_W):
            raw = image_bits[y_img][x_img]
            st  = 1 - raw
            gx  = x_img + IMAGE_OFFSET_X
            gy  = (IMAGE_H - 1 - y_img) + IMAGE_OFFSET_Y
            if 0 <= gx < GRID_W and 0 <= gy < GRID_H:
                set_dot(gx, gy, st)

    # draw track by inverting those pts again
    for gx, gy in track_pts:
        # recover raw under
        y_img = IMAGE_H - 1 - (gy - IMAGE_OFFSET_Y)
        x_img = gx - IMAGE_OFFSET_X
        raw   = image_bits[y_img][x_img]
        set_dot(gx, gy, raw)

# ------------------------------------------------ frame‐change handler
def display_update(scene):
    global last_fetch_frame, blink

    f = scene.frame_current

    # fetch & redraw every 60 s
    if f - last_fetch_frame >= FPS*60:
        last_fetch_frame = f
        # on first fetch, parse image & build grid
        global IMAGE_W, IMAGE_H, image_bits
        if IMAGE_W == 0:
            IMAGE_W, IMAGE_H, image_bits = parse_c_file(cfile)
            clear_grid()
            build_grid()
        fetch_and_draw()

    # blink only the current ISS cell at 1 Hz
    if f % FPS == 0 and track_coords:
        blink = not blink
        cx, cy = track_coords[-1]
        y_img = IMAGE_H - 1 - (cy - IMAGE_OFFSET_Y)
        x_img = cx - IMAGE_OFFSET_X
        raw      = image_bits[y_img][x_img]
        base_inv = 1 - raw
        track_st = raw
        set_dot(cx, cy, base_inv if blink else track_st)

# ------------------------------------------------ install handler & kick off
bpy.app.handlers.frame_change_pre.clear()
bpy.app.handlers.frame_change_pre.append(display_update)

# force initial draw
display_update(bpy.context.scene)

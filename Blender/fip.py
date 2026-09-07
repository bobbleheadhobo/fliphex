import bpy, math, os, re

# ------------------------------------------------------------------ parse small_world.c
def parse_c_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        text = f.read()
    m = re.search(r"\{\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,", text)
    if not m:
        raise RuntimeError("Couldn't parse width/height/bpp")
    width, height, bpp = map(int, m.groups())
    if bpp != 3:
        raise RuntimeError("Only RGB(3) supported")
    # concatenate all pixel-data fragments (skip first literal = comment)
    literals = re.findall(r'"((?:\\.|[^"\\])*)"', text)[1:]
    data = ''.join(literals) \
           .encode('utf-8') \
           .decode('unicode_escape') \
           .encode('latin-1')
    data = data[: width * height * bpp ]
    # build 2D bit array: 1 for black, 0 for white
    bits = [
        [
            1 if data[(y*width + x)*3:(y*width + x)*3+3] == b'\x00\x00\x00'
            else 0
            for x in range(width)
        ]
        for y in range(height)
    ]
    return width, height, bits

# ------------------------------------------------------------------ project & image
proj_dir = os.path.dirname(bpy.data.filepath)
cfile    = os.path.join(proj_dir, "small_world.c")
IMAGE_W, IMAGE_H, image_bits = parse_c_file(cfile)

# ------------------------------------------------------------------ display config
# hard‐set your flipdot panel dimensions:
GRID_W = 50   # columns
GRID_H = 30   # rows

# allow shifting the image within the panel:
IMAGE_OFFSET_X = 0
IMAGE_OFFSET_Y = 2

FPS          = bpy.context.scene.render.fps
FLIP_TIME_MS = 150

HEX_DIA     = 0.020
ROW_SPACING = math.sqrt(3) * HEX_DIA / 2
COL_SPACING = HEX_DIA

# ------------------------------------------------------------------ storage
cells = []

# ------------------------------------------------------------------ FlipDot helper
class FlipDot:
    def __init__(self, leaf):
        self.leaf  = leaf
        self.state = 0
    def flip_to(self, state, now):
        if state == self.state:
            return
        self.state = state
        frames = int(FLIP_TIME_MS * FPS / 1000)
        start, end = now, now + frames
        ang_from, ang_to = (0, -math.pi) if state else (-math.pi, 0)
        self.leaf.rotation_euler = (0, ang_from, 0)
        self.leaf.keyframe_insert("rotation_euler", frame=start)
        self.leaf.rotation_euler = (0, ang_to,   0)
        self.leaf.keyframe_insert("rotation_euler", frame=end)

def set_dot(x, y, state):
    cells[y][x].flip_to(state, bpy.context.scene.frame_current)

# ------------------------------------------------------------------ grid management
def clear_grid():
    for obj in list(bpy.data.objects):
        if obj.name.startswith(("Base_", "Leaf_")):
            bpy.data.objects.remove(obj, do_unlink=True)

def build_grid():
    global cells
    cells = []
    leaf_tmpl = bpy.data.objects['Leaf']
    base_tmpl = bpy.data.objects['Base']
    leaf_offset = leaf_tmpl.location - base_tmpl.location

    for y in range(GRID_H):
        row = []
        for x in range(GRID_W):
            dx = x * COL_SPACING + (COL_SPACING/2 if y & 1 else 0)
            dy = y * ROW_SPACING
            base = base_tmpl.copy(); base.data = base_tmpl.data
            leaf = leaf_tmpl.copy(); leaf.data = leaf_tmpl.data
            bpy.context.collection.objects.link(base)
            bpy.context.collection.objects.link(leaf)
            base.location = (dx, dy, 0)
            leaf.location = (
                dx + leaf_offset.x,
                dy + leaf_offset.y,
                leaf_offset.z
            )
            base.name = f"Base_{x}_{y}"
            leaf.name = f"Leaf_{x}_{y}"
            row.append(FlipDot(leaf))
        cells.append(row)

def reconnect_grid():
    """Rebuild the cells list from existing Leaf_x_y objects."""
    global cells
    cells = []
    for y in range(GRID_H):
        row = []
        for x in range(GRID_W):
            name = f"Leaf_{x}_{y}"
            if name not in bpy.data.objects:
                raise ValueError(f"Missing {name}")
            row.append(FlipDot(bpy.data.objects[name]))
        cells.append(row)

# ------------------------------------------------------------------ dynamic updater
def display_update(scene):
    # only update once per second (approx)
    if scene.frame_current % FPS != 0:
        return
    now = scene.frame_current
    # paste entire image, inverted, and with y flipped + offset
    for y_img in range(IMAGE_H):
        for x_img in range(IMAGE_W):
            bit = image_bits[y_img][x_img]
            state = 1 - bit  # invert colors
            gx = x_img + IMAGE_OFFSET_X
            # image y=0 at top; grid y=0 at bottom
            gy = (IMAGE_H - 1 - y_img) + IMAGE_OFFSET_Y
            if 0 <= gx < GRID_W and 0 <= gy < GRID_H:
                set_dot(gx, gy, state)

def frame_change_handler(scene):
    display_update(scene)

# ------------------------------------------------------------------ initialize
clear_grid()
build_grid()
# install our handler (clearing any previous)
bpy.app.handlers.frame_change_pre.clear()
bpy.app.handlers.frame_change_pre.append(frame_change_handler)

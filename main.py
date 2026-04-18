"""
Mail Rush - a top-down mail delivery game.

Phase 2: Kenney assets wired in. Buildings, character, items, and trees
use Kenney CC0 .glb models when present in ./assets/, with clean
procedural fallbacks if any file is missing.
"""
from ursina import (
    Ursina, Entity, Sky, Text, camera, color, window, time, destroy,
    application, held_keys, Vec3, DirectionalLight, AmbientLight,
    distance_xz, lerp,
)
import random
import math
import os

app = Ursina()

# ============================================================
# CONFIG
# ============================================================

window.title = 'Mail Rush'
window.borderless = False
window.fps_counter.enabled = False
window.exit_button.visible = False
window.color = color.rgb(0.55, 0.75, 0.92)

PLAYER_SPEED = 7.5
PLAYER_TURN_SPEED = 14
CAMERA_HEIGHT = 16
CAMERA_BEHIND = 11
INTERACT_RADIUS = 3.2


def rgb(r, g, b):
    return color.rgb(r / 255, g / 255, b / 255)


# ============================================================
# ASSET PATHS  (drop CC0 Kenney .glbs in ./assets/ and this "just works")
# ============================================================

def _first_existing(*paths):
    for p in paths:
        if os.path.isfile(p):
            return p
    return None


def safe_entity(parent=None, model=None, fallback=None, **kwargs):
    """Create an Entity; if loading model fails (e.g. unsupported glTF
    features like skinned meshes), create the fallback entity instead.
    fallback is a callable that returns an Entity."""
    try:
        return Entity(parent=parent, model=model, **kwargs)
    except Exception as e:
        print(f'[asset] failed to load {model!r}: {e}')
        if fallback is not None:
            return fallback()
        return Entity(parent=parent, model='cube',
                      color=color.rgb(0.5, 0.5, 0.5), **kwargs)


MODEL = {
    # Kenney character GLBs are rigged (skinned meshes); Ursina's gltf
    # loader crashes on those. Keep None so we fall back to the blocky
    # player. Replace with an OBJ/static GLB if you want a human model.
    'player': None,
    'post_office': _first_existing('assets/buildings/building-a.glb'),
    'houses': [p for p in [
        _first_existing('assets/buildings/building-type-a.glb'),
        _first_existing('assets/buildings/building-type-b.glb'),
        _first_existing('assets/buildings/building-type-c.glb'),
        _first_existing('assets/buildings/building-type-e.glb'),
        _first_existing('assets/buildings/building-type-g.glb'),
        _first_existing('assets/buildings/building-type-i.glb'),
    ] if p],
    'trees': [p for p in [
        _first_existing('assets/props/tree_default.glb'),
        _first_existing('assets/props/tree_cone.glb'),
        _first_existing('assets/props/tree_fat.glb'),
        _first_existing('assets/props/tree_detailed.glb'),
    ] if p],
    'flower': _first_existing(
        'assets/props/flower_redA.glb',
        'assets/props/flower_yellowA.glb',
    ),
}

ITEM_MODEL = {
    'Letter':       _first_existing('assets/items/bag-flat.glb'),
    'Small Parcel': _first_existing('assets/items/carton-small.glb'),
    'Big Parcel':   _first_existing('assets/items/carton.glb'),
    'Pizza Box':    _first_existing('assets/items/pizza-box.glb'),
    'Flowers':      _first_existing('assets/props/flower_redA.glb'),
    'Priority':     _first_existing('assets/items/cake-birthday.glb'),
}


# ============================================================
# COLORS (fallback palette)
# ============================================================

C_GRASS = rgb(110, 170, 80)
C_ROAD = rgb(70, 70, 75)
C_ROAD_LINE = rgb(230, 220, 90)
C_SIDEWALK = rgb(190, 190, 185)
C_POST_OFFICE = rgb(220, 60, 60)
C_POST_ROOF = rgb(170, 40, 40)
C_POST_ACCENT = rgb(250, 230, 120)
C_HOUSE_WALLS = [
    rgb(240, 220, 190), rgb(205, 180, 150), rgb(180, 210, 220),
    rgb(240, 190, 160), rgb(200, 220, 180), rgb(225, 205, 225),
]
C_HOUSE_ROOFS = [
    rgb(90, 50, 40), rgb(60, 80, 120), rgb(120, 70, 50),
    rgb(70, 90, 70), rgb(150, 90, 60), rgb(100, 60, 90),
]
C_TREE_LEAVES = rgb(60, 130, 60)
C_TREE_TRUNK = rgb(100, 70, 45)
C_TARGET = rgb(250, 210, 60)


# ============================================================
# ENVIRONMENT
# ============================================================

Sky(color=color.rgb(0.55, 0.75, 0.92))
sun = DirectionalLight(shadows=False)
sun.look_at(Vec3(1, -2, 1))
AmbientLight(color=color.rgba(0.5, 0.55, 0.6, 0.3))

Entity(
    model='plane', color=C_GRASS, scale=(200, 1, 200), position=(0, 0, 0),
    texture='white_cube', texture_scale=(60, 60), collider='box',
)

ROAD_WIDTH = 6
SIDEWALK_WIDTH = 1.5


def make_road(x, z, w, d):
    Entity(model='cube', color=C_ROAD, scale=(w, 0.05, d), position=(x, 0.02, z))
    if d > w:
        for zz in range(int(-d / 2) + 1, int(d / 2), 3):
            Entity(model='cube', color=C_ROAD_LINE, scale=(0.25, 0.06, 1.2),
                   position=(x, 0.04, z + zz))
    else:
        for xx in range(int(-w / 2) + 1, int(w / 2), 3):
            Entity(model='cube', color=C_ROAD_LINE, scale=(1.2, 0.06, 0.25),
                   position=(x + xx, 0.04, z))


def make_sidewalk(x, z, w, d):
    Entity(model='cube', color=C_SIDEWALK, scale=(w, 0.1, d), position=(x, 0.05, z))


make_sidewalk(-ROAD_WIDTH / 2 - SIDEWALK_WIDTH / 2, 0, SIDEWALK_WIDTH, 80)
make_sidewalk(ROAD_WIDTH / 2 + SIDEWALK_WIDTH / 2, 0, SIDEWALK_WIDTH, 80)
make_road(0, 0, ROAD_WIDTH, 80)
make_sidewalk(0, -ROAD_WIDTH / 2 - SIDEWALK_WIDTH / 2, 80, SIDEWALK_WIDTH)
make_sidewalk(0, ROAD_WIDTH / 2 + SIDEWALK_WIDTH / 2, 80, SIDEWALK_WIDTH)
make_road(0, 0, 80, ROAD_WIDTH)


# ============================================================
# BUILDING (Kenney GLB with fallback to procedural boxes)
# ============================================================

class Building(Entity):
    def __init__(self, position, rotation_y, name='house',
                 model_path=None, model_scale=4, footprint=(6, 7),
                 wall_color=None, roof_color=None, is_post_office=False):
        super().__init__(position=position, rotation_y=rotation_y)
        self.display_name = name
        self.is_post_office = is_post_office
        self.footprint = footprint  # (x_extent, z_extent)

        loaded = False
        if model_path:
            try:
                Entity(parent=self, model=model_path, scale=model_scale,
                       position=(0, 0, 0), collider='box')
                loaded = True
            except Exception as e:
                print(f'[asset] building {model_path!r} failed: {e}')
        if not loaded:
            self._build_fallback(
                wall_color or C_HOUSE_WALLS[0],
                roof_color or C_HOUSE_ROOFS[0],
                is_post_office,
                (footprint[0], 4, footprint[1]),
            )

        # Mailbox (always rendered for a clear interact target)
        mb_z = footprint[1] / 2 + 1.4
        mb_color = rgb(200, 50, 50) if not is_post_office else C_POST_ACCENT
        Entity(parent=self, model='cube', color=rgb(90, 70, 50),
               scale=(0.15, 1.0, 0.15), position=(0, 0.5, mb_z))
        self.mailbox = Entity(
            parent=self, model='cube', color=mb_color,
            scale=(0.8, 0.5, 0.5), position=(0, 1.2, mb_z),
        )
        Entity(parent=self.mailbox, model='cube', color=rgb(220, 40, 40),
               scale=(0.1, 0.5, 0.1), position=(0.5, 0.6, 0))
        Entity(parent=self.mailbox, model='cube', color=rgb(240, 60, 60),
               scale=(0.1, 0.3, 0.4), position=(0.5, 0.8, 0.2))

        if is_post_office:
            Entity(parent=self, model='cube', color=C_POST_ACCENT,
                   scale=(2.5, 0.6, 0.2), position=(0, 4.2, mb_z + 0.1))

        self._interact_offset = Vec3(0, 1.2, mb_z)

    def _build_fallback(self, wall, roof, is_post_office, size):
        sx, sy, sz = size
        Entity(parent=self, model='cube', color=wall,
               scale=(sx, sy, sz), position=(0, sy / 2, 0), collider='box')
        roof_h = 1.6
        Entity(parent=self, model='cube', color=roof,
               scale=(sx + 0.4, roof_h, sz + 0.4),
               position=(0, sy + roof_h / 2, 0))
        Entity(parent=self, model='cube', color=rgb(70, 45, 30),
               scale=(1.1, 2.0, 0.1), position=(0, 1, sz / 2 + 0.05))
        window_color = rgb(180, 220, 240)
        for dx in (-sx / 3, sx / 3):
            Entity(parent=self, model='cube', color=window_color,
                   scale=(1.0, 1.0, 0.06), position=(dx, sy * 0.6, sz / 2 + 0.02))
        if is_post_office:
            Entity(parent=self, model='cube', color=C_POST_ACCENT,
                   scale=(sx, 0.5, sz + 0.42), position=(0, sy - 0.3, 0))

    @property
    def interact_world(self):
        rad = math.radians(self.rotation_y)
        ox, oy, oz = self._interact_offset
        wx = self.x + ox * math.cos(rad) + oz * math.sin(rad)
        wz = self.z - ox * math.sin(rad) + oz * math.cos(rad)
        return Vec3(wx, oy, wz)


# ============================================================
# PLACE BUILDINGS
# ============================================================

buildings = []

post_office = Building(
    position=(0, 0, -28), rotation_y=180,
    name='Post Office', is_post_office=True,
    model_path=MODEL['post_office'], model_scale=4.5, footprint=(9, 9),
    wall_color=C_POST_OFFICE, roof_color=C_POST_ROOF,
)
buildings.append(post_office)

HOUSE_SPOTS = [
    (-14, 10, 90, 'Willow Cottage'),
    (-14, 24, 90, 'Maple House'),
    (14, 10, 270, 'Oak Villa'),
    (14, 24, 270, 'Birch Lodge'),
    (-24, -10, 0, 'Ridge Home'),
    (24, -10, 180, 'Sunset Place'),
]

house_models = MODEL['houses'] or [None] * len(HOUSE_SPOTS)
houses = []
for i, (x, z, rot, name) in enumerate(HOUSE_SPOTS):
    mp = house_models[i % len(house_models)]
    h = Building(
        position=(x, 0, z), rotation_y=rot, name=name,
        model_path=mp, model_scale=4, footprint=(6, 6.5),
        wall_color=C_HOUSE_WALLS[i % len(C_HOUSE_WALLS)],
        roof_color=C_HOUSE_ROOFS[i % len(C_HOUSE_ROOFS)],
    )
    houses.append(h)
    buildings.append(h)


# ============================================================
# TREES / DECOR
# ============================================================

def make_tree(x, z):
    tree_models = MODEL['trees']
    if tree_models:
        mp = random.choice(tree_models)
        try:
            Entity(model=mp, scale=random.uniform(3.5, 5),
                   rotation_y=random.uniform(0, 360),
                   position=(x, 0, z), collider='box')
            return
        except Exception as e:
            print(f'[asset] tree {mp!r} failed: {e}')
    if True:
        parent = Entity(position=(x, 0, z))
        Entity(parent=parent, model='cube', color=C_TREE_TRUNK,
               scale=(0.6, 2, 0.6), position=(0, 1, 0), collider='box')
        Entity(parent=parent, model='sphere', color=C_TREE_LEAVES,
               scale=(2.4, 2.6, 2.4), position=(0, 3, 0))


TREE_SPOTS = [
    (-8, -18), (8, -18), (-8, 18), (8, 18),
    (-32, -4), (32, -4), (-32, 18), (32, 18),
    (-20, 34), (20, 34), (-20, -20), (20, -20),
    (-5, 34), (5, 34), (-5, -34), (5, -34),
    (-35, 30), (35, 30), (-35, -30), (35, -30),
]
for tx, tz in TREE_SPOTS:
    make_tree(tx, tz)


# ============================================================
# PLAYER
# ============================================================

class Player(Entity):
    def __init__(self):
        super().__init__(position=(0, 0, 4))
        if MODEL['player']:
            self.body = Entity(parent=self, model=MODEL['player'], scale=2.0,
                               position=(0, 0, 0), rotation_y=180)
        else:
            # Fallback blocky character
            Entity(parent=self, model='cube', color=rgb(70, 130, 220),
                   scale=(0.9, 1.2, 0.6), position=(0, 0.6, 0))
            Entity(parent=self, model='sphere', color=rgb(240, 205, 170),
                   scale=(0.65, 0.7, 0.65), position=(0, 1.55, 0))
            Entity(parent=self, model='cube', color=rgb(30, 70, 160),
                   scale=(0.75, 0.2, 0.75), position=(0, 1.85, 0))

        # Mail bag (always visible, indicates the profession)
        Entity(parent=self, model='cube', color=rgb(160, 120, 80),
               scale=(0.55, 0.55, 0.3), position=(-0.55, 1.1, 0),
               rotation_z=10)

        self.held_item = None
        self.held_entity = None
        self.walk_time = 0

    def update(self):
        dx = (held_keys['d'] or held_keys['right arrow']) - (held_keys['a'] or held_keys['left arrow'])
        dz = (held_keys['w'] or held_keys['up arrow']) - (held_keys['s'] or held_keys['down arrow'])
        moving = dx != 0 or dz != 0
        if moving:
            mag = math.hypot(dx, dz)
            dx, dz = dx / mag, dz / mag
            new_x = self.x + dx * PLAYER_SPEED * time.dt
            new_z = self.z + dz * PLAYER_SPEED * time.dt
            self.x = max(-95, min(95, new_x))
            self.z = max(-95, min(95, new_z))
            target_rot = math.degrees(math.atan2(dx, dz))
            self.rotation_y = lerp(self.rotation_y, target_rot,
                                   min(1, time.dt * PLAYER_TURN_SPEED))
            self.walk_time += time.dt * 10
            self.y = abs(math.sin(self.walk_time * 0.5)) * 0.05
        else:
            self.walk_time = 0
            self.y = 0

        if self.held_entity is not None:
            self.held_entity.world_position = self.world_position + Vec3(0, 2.2, 0)
            self.held_entity.rotation_y += 90 * time.dt


player = Player()


# ============================================================
# CAMERA (top-down, slight angle)
# ============================================================

camera.rotation_x = 55
camera.fov = 60


def update_camera():
    target = player.position + Vec3(0, CAMERA_HEIGHT, -CAMERA_BEHIND)
    camera.position = lerp(camera.position, target, min(1, time.dt * 6))


# ============================================================
# ITEMS / ORDERS
# ============================================================

ITEM_TYPES = [
    # name, fallback_color, fallback_scale, payout, weight, model_scale_override
    ('Letter',       rgb(250, 245, 220), (0.35, 0.07, 0.5),  5,  5, 3.0),
    ('Small Parcel', rgb(200, 150, 90),  (0.5, 0.5, 0.5),   10, 4, 3.0),
    ('Big Parcel',   rgb(180, 130, 80),  (0.8, 0.7, 0.8),   18, 3, 4.0),
    ('Pizza Box',    rgb(220, 60, 40),   (0.7, 0.15, 0.7),  14, 2, 3.0),
    ('Flowers',      rgb(240, 120, 160), (0.35, 0.8, 0.35), 12, 2, 3.0),
    ('Priority',     rgb(230, 200, 60),  (0.55, 0.55, 0.55),30, 1, 3.0),
]


def random_item():
    weights = [it[4] for it in ITEM_TYPES]
    return random.choices(ITEM_TYPES, weights=weights, k=1)[0]


class Order:
    def __init__(self, pickup_building, dropoff_building, item):
        self.pickup = pickup_building
        self.dropoff = dropoff_building
        self.item = item
        self.picked_up = False


def make_order():
    if random.random() < 0.7:
        return Order(post_office, random.choice(houses), random_item())
    return Order(random.choice(houses), post_office, random_item())


def spawn_held_item(item):
    name, col, scl, payout, weight, model_scale = item
    mp = ITEM_MODEL.get(name)
    if mp:
        try:
            return Entity(model=mp, scale=model_scale)
        except Exception as e:
            print(f'[asset] item {mp!r} failed: {e}')
    return Entity(model='cube', color=col, scale=scl)


# ============================================================
# TARGET INDICATOR
# ============================================================

indicator = Entity(model='cube', color=C_TARGET,
                   scale=(0.6, 0.6, 0.6), position=(0, 5, 0))
indicator_cone = Entity(parent=indicator, model='cube', color=C_TARGET,
                        scale=(0.3, 0.3, 1.2), position=(0, -0.6, 0),
                        rotation=(45, 0, 0))


# ============================================================
# HUD
# ============================================================

money_text = Text(text='$0', scale=2.2, position=(-0.88, 0.46),
                  color=rgb(50, 120, 50))
task_text = Text(text='', scale=1.3, origin=(0, 0), position=(0, 0.44),
                 color=color.black, background=True)
hint_text = Text(text='[E] interact   [WASD] move   [ESC] quit', scale=1,
                 position=(-0.88, -0.46), color=rgb(60, 60, 60))
popup_text = Text(text='', scale=1.6, origin=(0, 0), position=(0, 0.25),
                  color=color.yellow)
streak_text = Text(text='', scale=1.1, position=(0.7, 0.46),
                   color=rgb(200, 100, 40))

assets_note = Text(
    text='' if (MODEL['player'] and MODEL['houses']) else
         'Running with placeholders — see assets/README.md',
    scale=0.8, position=(-0.88, -0.42), color=rgb(200, 60, 60),
)


# ============================================================
# GAME STATE
# ============================================================

state = {'money': 0, 'streak': 0, 'order': None, 'popup_timer': 0}


def refresh_task_ui():
    o = state['order']
    if not o:
        task_text.text = ''
        return
    if not o.picked_up:
        task_text.text = f'PICK UP  {o.item[0]}  at  {o.pickup.display_name}'
    else:
        task_text.text = f'DELIVER  {o.item[0]}  to  {o.dropoff.display_name}'


def flash_popup(msg, popup_color=color.yellow, dur=1.6):
    popup_text.text = msg
    popup_text.color = popup_color
    state['popup_timer'] = dur


def start_new_order():
    state['order'] = make_order()
    refresh_task_ui()


def attempt_interact():
    o = state['order']
    if not o:
        return
    target = o.pickup if not o.picked_up else o.dropoff
    d = distance_xz(player.world_position, target.interact_world)
    if d > INTERACT_RADIUS:
        flash_popup('Too far from the mailbox', color.orange, 1.2)
        return

    name = o.item[0]
    payout = o.item[3]
    if not o.picked_up:
        o.picked_up = True
        player.held_entity = spawn_held_item(o.item)
        player.held_item = name
        flash_popup(f'Picked up {name}', color.azure, 1.2)
        refresh_task_ui()
    else:
        state['streak'] += 1
        bonus = min(state['streak'], 10)
        earn = payout + bonus
        state['money'] += earn
        money_text.text = f'${state["money"]}'
        streak_text.text = f'Streak x{state["streak"]}'
        flash_popup(f'Delivered! +${earn}', color.lime, 1.4)
        if player.held_entity:
            destroy(player.held_entity)
            player.held_entity = None
            player.held_item = None
        start_new_order()


# ============================================================
# MAIN LOOP
# ============================================================

def update():
    update_camera()
    o = state['order']
    if o:
        target = o.pickup if not o.picked_up else o.dropoff
        tw = target.interact_world
        bob = math.sin(time.time() * 4) * 0.4
        indicator.position = tw + Vec3(0, 4 + bob, 0)
        indicator.rotation_y += 80 * time.dt
        indicator.color = C_TARGET if not o.picked_up else rgb(120, 240, 120)
        indicator_cone.color = indicator.color
    if state['popup_timer'] > 0:
        state['popup_timer'] -= time.dt
        if state['popup_timer'] <= 0:
            popup_text.text = ''


def input(key):
    if key == 'escape':
        application.quit()
        return
    if key == 'e':
        attempt_interact()


start_new_order()
money_text.text = f'${state["money"]}'

app.run()

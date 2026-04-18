"""
Mail Rush - a top-down mail delivery game.

Phase 1: playable scaffold. Procedural town, top-down camera, pickup/deliver
loop, 4 item types. Placeholder geometry that auto-swaps to Kenney .glb
assets when present in ./assets/.
"""
from ursina import (
    Ursina, Entity, Sky, Text, camera, color, window, time, destroy,
    application, held_keys, Vec3, Vec2, DirectionalLight, AmbientLight,
    distance_xz, curve, lerp,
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

ASSETS_DIR = 'assets'
PLAYER_SPEED = 7.5
PLAYER_TURN_SPEED = 14
CAMERA_HEIGHT = 16
CAMERA_BEHIND = 11
INTERACT_RADIUS = 2.8


# ============================================================
# COLORS (Ursina color.rgb takes 0-1 floats)
# ============================================================

def rgb(r, g, b):
    return color.rgb(r / 255, g / 255, b / 255)

C_GRASS = rgb(110, 170, 80)
C_ROAD = rgb(70, 70, 75)
C_ROAD_LINE = rgb(230, 220, 90)
C_SIDEWALK = rgb(190, 190, 185)
C_DIRT = rgb(150, 115, 80)
C_PLAYER = rgb(70, 130, 220)
C_PLAYER_HAT = rgb(30, 70, 160)
C_PLAYER_SKIN = rgb(240, 205, 170)
C_POST_OFFICE = rgb(220, 60, 60)
C_POST_ROOF = rgb(170, 40, 40)
C_POST_ACCENT = rgb(250, 230, 120)
C_HOUSE_WALLS = [
    rgb(240, 220, 190),
    rgb(205, 180, 150),
    rgb(180, 210, 220),
    rgb(240, 190, 160),
    rgb(200, 220, 180),
    rgb(225, 205, 225),
]
C_HOUSE_ROOFS = [
    rgb(90, 50, 40),
    rgb(60, 80, 120),
    rgb(120, 70, 50),
    rgb(70, 90, 70),
    rgb(150, 90, 60),
    rgb(100, 60, 90),
]
C_TREE_LEAVES = rgb(60, 130, 60)
C_TREE_TRUNK = rgb(100, 70, 45)
C_TARGET = rgb(250, 210, 60)


# ============================================================
# ASSET LOADING (swap to Kenney .glb when present)
# ============================================================

def asset_exists(relpath):
    return os.path.isfile(os.path.join(ASSETS_DIR, relpath))


def asset_path(relpath):
    return os.path.join(ASSETS_DIR, relpath)


# ============================================================
# ENVIRONMENT
# ============================================================

Sky(color=color.rgb(0.55, 0.75, 0.92))
sun = DirectionalLight(shadows=False)
sun.look_at(Vec3(1, -2, 1))
AmbientLight(color=color.rgba(0.5, 0.55, 0.6, 0.3))

# Ground
Entity(
    model='plane',
    color=C_GRASS,
    scale=(200, 1, 200),
    position=(0, 0, 0),
    texture='white_cube',
    texture_scale=(60, 60),
    collider='box',
)

# Road layout: cross-shaped main roads + perimeter
ROAD_WIDTH = 6
SIDEWALK_WIDTH = 1.5


def make_road(x, z, w, d):
    Entity(model='cube', color=C_ROAD, scale=(w, 0.05, d), position=(x, 0.02, z))
    # Center yellow line on longer axis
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


# N-S main road
make_sidewalk(-ROAD_WIDTH / 2 - SIDEWALK_WIDTH / 2, 0, SIDEWALK_WIDTH, 80)
make_sidewalk(ROAD_WIDTH / 2 + SIDEWALK_WIDTH / 2, 0, SIDEWALK_WIDTH, 80)
make_road(0, 0, ROAD_WIDTH, 80)
# E-W main road
make_sidewalk(0, -ROAD_WIDTH / 2 - SIDEWALK_WIDTH / 2, 80, SIDEWALK_WIDTH)
make_sidewalk(0, ROAD_WIDTH / 2 + SIDEWALK_WIDTH / 2, 80, SIDEWALK_WIDTH)
make_road(0, 0, 80, ROAD_WIDTH)


# ============================================================
# BUILDINGS
# ============================================================

class Building(Entity):
    """A building with a front-facing mailbox/door anchor for deliveries."""

    def __init__(self, position, rotation_y, wall_color, roof_color,
                 size=(6, 4, 7), is_post_office=False, name='house'):
        super().__init__(position=position, rotation_y=rotation_y)
        self.size = size
        self.is_post_office = is_post_office
        self.display_name = name
        sx, sy, sz = size

        # Walls
        Entity(parent=self, model='cube', color=wall_color,
               scale=(sx, sy, sz), position=(0, sy / 2, 0),
               collider='box')

        # Roof (pyramid-ish using a scaled cube)
        roof_h = 1.6
        Entity(parent=self, model='cube', color=roof_color,
               scale=(sx + 0.4, roof_h, sz + 0.4),
               position=(0, sy + roof_h / 2, 0))
        # Roof highlight ridge
        Entity(parent=self, model='cube', color=roof_color * 0.8,
               scale=(sx + 0.5, 0.2, 0.3),
               position=(0, sy + roof_h - 0.1, 0))

        # Door (front = +Z)
        door_color = rgb(70, 45, 30) if not is_post_office else rgb(40, 30, 25)
        Entity(parent=self, model='cube', color=door_color,
               scale=(1.1, 2.0, 0.1), position=(0, 1, sz / 2 + 0.05))
        # Door frame
        Entity(parent=self, model='cube', color=wall_color * 0.6,
               scale=(1.3, 2.2, 0.05), position=(0, 1.1, sz / 2 + 0.09))

        # Windows (simple bright squares on front + sides)
        window_color = rgb(180, 220, 240)
        for dx in (-sx / 3, sx / 3):
            Entity(parent=self, model='cube', color=window_color,
                   scale=(1.0, 1.0, 0.06), position=(dx, sy * 0.6, sz / 2 + 0.02))
        for side in (-sx / 2 - 0.03, sx / 2 + 0.03):
            Entity(parent=self, model='cube', color=window_color,
                   scale=(0.06, 1.0, 1.2), position=(side, sy * 0.6, 0))

        if is_post_office:
            # Signage stripe
            Entity(parent=self, model='cube', color=C_POST_ACCENT,
                   scale=(sx, 0.5, sz + 0.42),
                   position=(0, sy - 0.3, 0))
            # Flag
            Entity(parent=self, model='cube', color=rgb(80, 60, 40),
                   scale=(0.15, 3, 0.15),
                   position=(sx / 2 - 0.3, sy + 3, sz / 2 - 0.3))
            Entity(parent=self, model='cube', color=C_POST_ACCENT,
                   scale=(1.4, 0.9, 0.05),
                   position=(sx / 2 + 0.4, sy + 3.5, sz / 2 - 0.3))

        # Mailbox out front
        mb_x, mb_z = 0, sz / 2 + 1.6
        Entity(parent=self, model='cube', color=rgb(90, 70, 50),
               scale=(0.15, 1.0, 0.15), position=(mb_x, 0.5, mb_z))
        self.mailbox = Entity(
            parent=self, model='cube',
            color=rgb(200, 50, 50) if not is_post_office else C_POST_ACCENT,
            scale=(0.8, 0.5, 0.5),
            position=(mb_x, 1.2, mb_z),
        )
        # Red flag on mailbox
        Entity(parent=self.mailbox, model='cube', color=rgb(220, 40, 40),
               scale=(0.1, 0.5, 0.1), position=(0.5, 0.6, 0))
        Entity(parent=self.mailbox, model='cube', color=rgb(240, 60, 60),
               scale=(0.1, 0.3, 0.4), position=(0.5, 0.8, 0.2))

        # Interaction anchor (world-space) cached each frame via property
        self._interact_offset = Vec3(0, 1.2, sz / 2 + 1.6)

    @property
    def interact_world(self):
        # Account for rotation_y (0/90/180/270)
        rad = math.radians(self.rotation_y)
        ox, oy, oz = self._interact_offset
        wx = self.x + ox * math.cos(rad) + oz * math.sin(rad)
        wz = self.z - ox * math.sin(rad) + oz * math.cos(rad)
        return Vec3(wx, oy, wz)


# Place buildings along the cross roads on BOTH sides
buildings = []

# Post office: at north end, facing south (rotation 180 so door faces -z)
post_office = Building(
    position=(0, 0, -28),
    rotation_y=180,
    wall_color=C_POST_OFFICE,
    roof_color=C_POST_ROOF,
    size=(10, 5, 9),
    is_post_office=True,
    name='Post Office',
)
buildings.append(post_office)

HOUSE_SPOTS = [
    # (x, z, rotation_y facing road, name)
    (-14, 10, 90, 'Willow Cottage'),
    (-14, 24, 90, 'Maple House'),
    (14, 10, 270, 'Oak Villa'),
    (14, 24, 270, 'Birch Lodge'),
    (-24, -10, 0, 'Ridge Home'),
    (24, -10, 180, 'Sunset Place'),
]

houses = []
for i, (x, z, rot, name) in enumerate(HOUSE_SPOTS):
    wall = C_HOUSE_WALLS[i % len(C_HOUSE_WALLS)]
    roof = C_HOUSE_ROOFS[i % len(C_HOUSE_ROOFS)]
    h = Building(position=(x, 0, z), rotation_y=rot,
                 wall_color=wall, roof_color=roof,
                 size=(6, 4, 6.5), name=name)
    houses.append(h)
    buildings.append(h)


# ============================================================
# TREES / DECOR
# ============================================================

def make_tree(x, z):
    parent = Entity(position=(x, 0, z))
    Entity(parent=parent, model='cube', color=C_TREE_TRUNK,
           scale=(0.6, 2, 0.6), position=(0, 1, 0), collider='box')
    Entity(parent=parent, model='sphere', color=C_TREE_LEAVES,
           scale=(2.4, 2.6, 2.4), position=(0, 3, 0))
    Entity(parent=parent, model='sphere', color=C_TREE_LEAVES * 0.85,
           scale=(1.8, 1.8, 1.8), position=(0.6, 3.6, 0.4))


TREE_SPOTS = [
    (-8, -18), (8, -18), (-8, 18), (8, 18),
    (-32, -4), (32, -4), (-32, 18), (32, 18),
    (-20, 34), (20, 34), (-20, -20), (20, -20),
    (-5, 34), (5, 34), (-5, -34), (5, -34),
]
for tx, tz in TREE_SPOTS:
    make_tree(tx, tz)


# ============================================================
# PLAYER
# ============================================================

class Player(Entity):
    def __init__(self):
        super().__init__(position=(0, 0, 4))
        # Body
        Entity(parent=self, model='cube', color=C_PLAYER,
               scale=(0.9, 1.2, 0.6), position=(0, 0.6, 0))
        # Head
        Entity(parent=self, model='sphere', color=C_PLAYER_SKIN,
               scale=(0.65, 0.7, 0.65), position=(0, 1.55, 0))
        # Cap
        Entity(parent=self, model='cube', color=C_PLAYER_HAT,
               scale=(0.75, 0.2, 0.75), position=(0, 1.85, 0))
        Entity(parent=self, model='cube', color=C_PLAYER_HAT,
               scale=(0.6, 0.1, 0.3), position=(0, 1.75, 0.45))
        # Backpack (mail bag)
        self.bag = Entity(parent=self, model='cube', color=rgb(160, 120, 80),
                          scale=(0.7, 0.7, 0.35), position=(0, 0.8, -0.45))
        Entity(parent=self.bag, model='cube', color=rgb(140, 100, 70),
               scale=(1.05, 0.1, 1.05), position=(0, 0.5, 0))
        # Legs
        self.leg_l = Entity(parent=self, model='cube', color=rgb(50, 55, 70),
                            scale=(0.3, 0.7, 0.3), position=(-0.22, 0.0, 0))
        self.leg_r = Entity(parent=self, model='cube', color=rgb(50, 55, 70),
                            scale=(0.3, 0.7, 0.3), position=(0.22, 0.0, 0))
        # Held item slot
        self.held_item = None
        self.held_entity = None
        # Walk bob
        self.walk_time = 0

    def update(self):
        # Movement from WASD / arrows
        dx = (held_keys['d'] or held_keys['right arrow']) - (held_keys['a'] or held_keys['left arrow'])
        dz = (held_keys['w'] or held_keys['up arrow']) - (held_keys['s'] or held_keys['down arrow'])
        moving = dx != 0 or dz != 0
        if moving:
            mag = math.hypot(dx, dz)
            dx, dz = dx / mag, dz / mag
            new_x = self.x + dx * PLAYER_SPEED * time.dt
            new_z = self.z + dz * PLAYER_SPEED * time.dt
            # Simple bounds clamp
            new_x = max(-95, min(95, new_x))
            new_z = max(-95, min(95, new_z))
            self.x, self.z = new_x, new_z
            # Face movement direction
            target_rot = math.degrees(math.atan2(dx, dz))
            self.rotation_y = lerp(self.rotation_y, target_rot, min(1, time.dt * PLAYER_TURN_SPEED))
            self.walk_time += time.dt * 10
            bob = math.sin(self.walk_time) * 0.07
            self.leg_l.y = 0 + bob
            self.leg_r.y = 0 - bob
            self.y = abs(math.sin(self.walk_time * 0.5)) * 0.05
        else:
            self.walk_time = 0
            self.leg_l.y = 0
            self.leg_r.y = 0
            self.y = 0

        if self.held_entity is not None:
            self.held_entity.world_position = self.world_position + Vec3(0, 1.8, 0)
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
    # name, color, scale, tip, payout, weight
    ('Letter',       rgb(250, 245, 220), (0.35, 0.07, 0.5), 'envelope',        5,  5),
    ('Small Parcel', rgb(200, 150, 90),  (0.5, 0.5, 0.5),   'brown box',       10, 4),
    ('Big Parcel',   rgb(180, 130, 80),  (0.8, 0.7, 0.8),   'big brown box',   18, 3),
    ('Pizza Box',    rgb(220, 60, 40),   (0.7, 0.15, 0.7),  'hot pizza',       14, 2),
    ('Flowers',      rgb(240, 120, 160), (0.35, 0.8, 0.35), 'bouquet',         12, 2),
    ('Priority',     rgb(230, 200, 60),  (0.55, 0.55, 0.55), 'PRIORITY stamp', 30, 1),
]


def random_item():
    weights = [it[5] for it in ITEM_TYPES]
    return random.choices(ITEM_TYPES, weights=weights, k=1)[0]


class Order:
    def __init__(self, pickup_building, dropoff_building, item):
        self.pickup = pickup_building
        self.dropoff = dropoff_building
        self.item = item  # tuple (name, color, scale, desc, payout, weight)
        self.picked_up = False


def make_order():
    # 70%: from post office to a house (deliver)
    # 30%: from a house to post office (pickup outgoing mail)
    if random.random() < 0.7:
        house = random.choice(houses)
        return Order(post_office, house, random_item())
    house = random.choice(houses)
    return Order(house, post_office, random_item())


# ============================================================
# TARGET INDICATOR (floating arrow)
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
hint_text = Text(text='[E] interact   [WASD] move', scale=1,
                 position=(-0.88, -0.46), color=rgb(60, 60, 60))
popup_text = Text(text='', scale=1.6, origin=(0, 0), position=(0, 0.25),
                  color=color.yellow)
streak_text = Text(text='', scale=1.1, position=(0.7, 0.46),
                   color=rgb(200, 100, 40))


# ============================================================
# GAME STATE
# ============================================================

state = {
    'money': 0,
    'streak': 0,
    'order': None,
    'popup_timer': 0,
}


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

    if not o.picked_up:
        o.picked_up = True
        name, col, scl, desc, payout, _ = o.item
        player.held_entity = Entity(model='cube', color=col, scale=scl)
        player.held_item = name
        flash_popup(f'Picked up {name}', color.azure, 1.2)
        refresh_task_ui()
    else:
        name, col, scl, desc, payout, _ = o.item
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
    # Popup timer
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


# Start
start_new_order()
money_text.text = f'${state["money"]}'

app.run()

# Assets

Mail Rush is designed to run with placeholder geometry out of the box. When you want it to *look* better, drop free 3D assets here. Everything below is **CC0 (public domain — free to use, even commercially)**.

## Recommended packs (download & extract into the matching folder)

### 1. Characters — `assets/characters/`
- **Kenney Mini Characters 1** — https://kenney.nl/assets/mini-characters-1
  - Use `character_male*.glb` as the player.

### 2. Buildings — `assets/buildings/`
- **Kenney City Kit (Suburban)** — https://kenney.nl/assets/city-kit-suburban
  - Houses, fences, driveways.
- **Kenney City Kit (Commercial)** — https://kenney.nl/assets/city-kit-commercial
  - Post office / shops.
- **Kenney City Kit (Roads)** — https://kenney.nl/assets/city-kit-roads
  - Road tiles and sidewalks.

### 3. Items (mail / parcels) — `assets/items/`
- **Kenney Food Kit** — https://kenney.nl/assets/food-kit
  - Pizzas, drinks, packaging that doubles as parcels.
- **Kenney Prototype Kit** — https://kenney.nl/assets/prototype-kit
  - Stand-in boxes and envelopes.

### 4. Props (trees, lamps, benches) — `assets/props/`
- **Quaternius Ultimate Nature Pack** — https://quaternius.com/packs/ultimatenaturepack.html
  - Trees, bushes, flowers, rocks.
- **Kenney Furniture Kit** — https://kenney.nl/assets/furniture-kit
  - Benches, mailboxes.

## Format

Ursina loads `.glb` directly. If a pack ships `.obj` + `.mtl`, keep both files together. Folder layout example:

```
assets/
├── characters/
│   └── character_male.glb
├── buildings/
│   ├── house_type01.glb
│   ├── house_type05.glb
│   └── post_office.glb
├── items/
│   ├── envelope.glb
│   └── box_small.glb
└── props/
    └── tree_default.glb
```

## How the swap works

`main.py` has an `asset_exists()` helper. In Phase 2 I'll wire the builder code to prefer the `.glb` when present and fall back to the primitive geometry otherwise — so the game never crashes if a file is missing. For now the hooks are in place but unused.

## Licensing note

Kenney and Quaternius assets are CC0 — no attribution required, though a **thank-you donation** is appreciated. Keep a `CREDITS.md` listing the packs you use anyway; it's good practice.

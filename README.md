# Mail Rush

A top-down mail delivery game built in Python with [Ursina](https://www.ursinaengine.org/). Drive from house to house, pick up mail and packages, and run the neighborhood's delivery circuit.

## Current status — Phase 1 (playable scaffold)

- Procedurally placed town with post office, 6 houses, road grid, sidewalks, and trees
- Top-down follow camera at a slight angle
- WASD + arrow-key movement with direction-based character facing and walk bob
- Pickup / delivery loop with streak-based payout
- 6 item types with weighted spawn and varying payouts
- Yellow floating arrow highlights current objective
- HUD: money, current task, popup messages, streak
- Placeholder geometry is intentionally clean — swap in Kenney `.glb` assets when ready (see `assets/README.md`)

## Controls

| Key            | Action                               |
| -------------- | ------------------------------------ |
| W / A / S / D  | Move                                 |
| Arrow keys     | Move (alt)                           |
| E              | Interact (pickup / deliver)          |
| Esc            | Quit                                 |

## Install & Run

```bash
py -m pip install -r requirements.txt
py main.py
```

## Roadmap

- **Phase 2** — swap in Kenney assets for houses, player, items; add animated NPCs at houses.
- **Phase 3** — time-limited shifts; money shop for upgrades (faster bike, bigger bag).
- **Phase 4** — weather, day/night cycle, ambient town sound.
- **Phase 5** — multiple districts, mini-map, quest chaining.

# AI Fruit Ninja — Upgraded Edition 🍉

A webcam-powered Fruit Ninja clone controlled by your hands using MediaPipe.

## What's New in the Upgrade

| Feature | Description |
|---|---|
| 🖐️ **Dual-hand slicing** | Both hands tracked — slice with either or both! |
| 🌊 **Wave system** | Fruits come in waves with a short break in between |
| ✨ **Golden fruits** | Rare glowing fruits worth 3× points |
| 🧊 **Freeze powerup** | Slice the snowflake item to slow all fruit for 3 seconds |
| 💥 **Slice animation** | Fruit splits into two spinning halves |
| ❤️ **Extra life milestones** | Earn +1 life every 100 points |
| 💣 **Bomb rework** | Bomb no longer instant-kills — costs 2 lives instead |
| 📊 **Better difficulty curve** | Smoother scaling so early game isn't too easy or hard |
| 🎨 **Improved HUD** | Freeze bar, wave banner, better game-over screen |

## Controls

- Move your **index finger(s)** in front of the webcam to slice fruit
- **Q** — Quit
- **R** — Restart (after game over)

## Install & Run

```bash
pip install -r requirements.txt
python -m src.main
```

## Tips

- **Combos**: Slice multiple fruits quickly to build up the combo multiplier (up to 5×)
- **Golden fruits**: They pulse with a cyan glow — prioritise these for massive points
- **Freeze**: The snowflake item slows all fruit — great when things get hectic
- **Bombs**: Avoid them — they cost 2 lives!
- **Extra lives**: You gain a life every 100 points, so play for score!

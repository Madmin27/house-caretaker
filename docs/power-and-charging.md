# Power and charging

The loads are estimates for a robot of about 2.4 kg and will be measured once the parts arrive.

| Mode | Load |
|---|---|
| Driving, hard floor | ~15 W |
| Driving, thin carpet | ~18 W |
| Watching (parked, listening) | ~4 W |
| Peak (motors stalled, servos loaded) | ~84 W, 7.5 A |
| Extra while the arms move | ~10 W, short peaks up to ~45 W |

## Choice: LiFePO4 4S, 26650 cells, 3.2 Ah (12.8 V, 41 Wh)

- About 104 x 65 x 27 mm with four cells side by side, ~350 g plus the protection board
- With 80 % usable: ~2.2 h driving, ~1.8 h on carpet, ~8 h watching
- 4S LiFePO4 BMS rated for at least 10 A, plus a 10 A fuse
- Heavier than LiPo but thermally more stable; chosen because the robot should charge unattended on a dock
- A full pack can reach 14.6 V, so two DRV8871 drivers replace the TB6612FNG
- Fallback if this is not enough: 3S2P Li-ion, 5.2 Ah (58 Wh, ~3 h driving)

## Charging from a Roborock dock

- Dock ratings differ by model: 20 V at 1.2 A, 1.5 A or 1.8 A. Read the label first.
- The robot carries its own LiFePO4 charger: 20 V in, 14.4-14.6 V / 1.0 A out. That draws ~20 W (~1.0 A) from the dock and takes ~3.5 h.
- Never connect the dock output directly to the battery.
- **Open question:** about 4.2 V has been measured on the contacts of a dock with no robot on it. What makes it switch to 20 V is not confirmed.
- To measure: label, contact voltage when empty and with the vacuum docked, contact spacing and height above the floor.
- The robot and the vacuum cannot use the same dock at the same time.
- Do not open the dock: it contains mains voltage.

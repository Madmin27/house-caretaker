# Power and charging

The loads are estimates for a robot of about 2.4 kg and will be measured once the parts arrive.

| Mode | Load |
|---|---|
| Driving, hard floor | ~15 W |
| Driving, thin carpet | ~18 W |
| Resting: the board watches, the phone sleeps | ~1.2 W |
| Awake, camera on | ~6 W |
| Peak (motors stalled, servos loaded) | ~84 W, 7.5 A |
| Extra while the arms move | ~10 W, up to ~87 W if every servo is blocked; never together with driving |
| Charging the phone | ~3 W on average, 10 W at most |

## Choice: LiFePO4 4S, 26650 cells, 3.2 Ah (12.8 V, 41 Wh)

- About 104 x 65 x 27 mm with four cells side by side, ~350 g plus the protection board
- With 80 % usable: ~1.9 h driving, ~1.6 h on carpet, ~27 h resting, ~5 h awake with the camera on. How the two mix: [senses](senses.md)
- 4S LiFePO4 BMS rated for at least 10 A, plus a 10 A fuse
- Heavier than LiPo but thermally more stable; chosen because the robot should charge unattended on a dock
- A full pack can reach 14.6 V, so two DRV8871 drivers replace the TB6612FNG
- Fallback if this is not enough: 3S2P Li-ion, 5.2 Ah (58 Wh, ~3 h driving)

## Charging from a Roborock dock

- The dock at hand belongs to a Roborock S5 Max (CDZ11RR or CDZ12RR): 20 V, 1.2 A, 28 W, 151 x 130 x 98 mm. Other Roborock docks give 20 V at 0.8 to 2.5 A.
- The robot carries its own LiFePO4 charger: 20 V in, 14.2 V / 1.0 A out. That draws about 0.8 A from the dock and takes ~3.5 h.
- 14.2 V instead of 14.6 V, because the robot keeps drawing a little current on the dock and the charger may never see the end of the charge.
- A diode in front of the charger keeps the battery voltage off the open contacts.
- Never connect the dock output directly to the battery.
- The robot backs onto the dock, see [the dimensions](../hardware/v0.4#charging-dock). The firmware drives the last 36 cm slowly with the feet down, and stops as soon as the feet feel more than 2.5 V. It reports *charging* only at 15 V or more.
- **Measured on 28 December 2026:** 4.2 V on the contacts with no vacuum, and still 4.2 V with the contacts pressed down. So the dock has no mechanical switch. It gives 20 V only after it notices something electrical from the vacuum.
- **To find out what that is:** the resistance between the two charging contacts under the vacuum (vacuum switched off, both ways round), and which contact of the dock is positive. Then try the same resistance across the contacts of the dock.
- Never short the contacts, and never use less than 470 ohm for the test: at 20 V that is already 0.85 W.
- The robot and the vacuum cannot use the same dock at the same time.
- Do not open the dock: it contains mains voltage.

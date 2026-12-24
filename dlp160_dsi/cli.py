"""Command-line interface for Intellar DSI-DLP160CP (TI DLPDLCR160CPEVM)."""

from __future__ import annotations

import argparse
import json
import sys

from .dlpc3421 import DLPC3421, TestPattern, dsi_stream_paused


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="dlp160-dsi",
        description="Control TI DLPDLCR160CPEVM (DLPC3421) over Raspberry Pi 5 DSI I2C",
    )
    p.add_argument("--bus", type=int, default=None, help="I2C bus number (auto-detect if omitted)")
    p.add_argument("--addr", type=lambda x: int(x, 0), default=0x1B, help="7-bit I2C address (default: 0x1B)")
    p.add_argument("--dry-run", action="store_true", help="Run without opening /dev/i2c-*")

    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Read DLPC3421 status, DSI lock & auto-framing timings")

    s_init = sub.add_parser("init-dsi", help="Switch DLPC3421 into MIPI DSI video mode")
    s_init.add_argument("--width", type=int, default=640)
    s_init.add_argument("--height", type=int, default=360)
    s_init.add_argument("--hs-clk", type=int, default=96, help="DSI HS clock in MHz (80..235, default 96 for 60Hz)")
    s_init.add_argument("--fb", default="/sys/class/graphics/fb0",
                        help="fbdev sysfs node used to pause the Pi DSI stream (default: fb0)")
    s_init.add_argument("--no-pause", action="store_true",
                        help="Do NOT stop the DSI stream during configuration (not recommended)")

    s_led = sub.add_parser("leds", help="Set RGB LED currents (DAC units, clamped to EVM safe max)")
    s_led.add_argument("r", type=int)
    s_led.add_argument("g", type=int)
    s_led.add_argument("b", type=int)

    s_mono = sub.add_parser("mono", help="Enable pure monochrome channel (r, g, b, rgb, or off)")
    s_mono.add_argument("mode", choices=["r", "g", "b", "rgb", "off"])

    s_flip = sub.add_parser("flip", help="Set horizontal/vertical image flip")
    s_flip.add_argument("--h", action="store_true", help="Horizontal flip")
    s_flip.add_argument("--v", action="store_true", help="Vertical flip")

    s_ks = sub.add_parser("keystone", help="Configure 1D vertical keystone correction")
    s_ks.add_argument("--enable", action="store_true")
    s_ks.add_argument("--pitch", type=float, default=0.0, help="Pitch angle in degrees (-40..+40)")

    s_pat = sub.add_parser("pattern", help="Display built-in DLPC3421 calibration test pattern")
    s_pat.add_argument("name", choices=[t.name.lower() for t in TestPattern])

    s_byp = sub.add_parser("bypass", help="Enable/disable structured-light linear bypass (LABB/CAIC/CCA off)")
    s_byp.add_argument("state", choices=["on", "off"])

    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    with DLPC3421(bus=args.bus, addr=args.addr, dry_run=args.dry_run) as dlp:
        if args.cmd == "status":
            print(json.dumps(dlp.get_status(), indent=2))
        elif args.cmd == "init-dsi":
            if args.no_pause or args.dry_run:
                dlp.init_dsi(width=args.width, height=args.height, hs_clock_mhz=args.hs_clk)
            else:
                # Lanes must be LP11 while configuring the DLPC3421 (TI DLPU134 §5.1)
                with dsi_stream_paused(args.fb):
                    dlp.init_dsi(width=args.width, height=args.height, hs_clock_mhz=args.hs_clk)
            print(f"OK: DLPC3421 switched to MIPI DSI ({args.width}x{args.height}, HS_CLK={args.hs_clk} MHz)")
        elif args.cmd == "leds":
            dlp.set_led_current(args.r, args.g, args.b)
            print(f"OK: LED currents set to R={args.r}, G={args.g}, B={args.b}")
        elif args.cmd == "mono":
            m = args.mode
            dlp.set_led_enable(red=("r" in m), green=("g" in m), blue=("b" in m))
            print(f"OK: LED channels set to {m.upper()}")
        elif args.cmd == "flip":
            dlp.set_orientation(flip_h=args.h, flip_v=args.v)
            print(f"OK: Orientation flip_h={args.h}, flip_v={args.v}")
        elif args.cmd == "keystone":
            dlp.set_keystone(enable=args.enable, pitch_deg=args.pitch)
            print(f"OK: Keystone enable={args.enable}, pitch={args.pitch} deg")
        elif args.cmd == "pattern":
            pat = TestPattern[args.name.upper()]
            dlp.set_test_pattern(pat)
            print(f"OK: Test pattern set to {pat.name}")
        elif args.cmd == "bypass":
            dlp.set_structured_light_bypass(args.state == "on")
            print(f"OK: Structured-light linear bypass {args.state.upper()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

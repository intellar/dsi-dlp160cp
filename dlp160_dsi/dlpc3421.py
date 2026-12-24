"""
Low-level I2C driver for TI DLPC3421 Display Controller (DLPDLCR160CPEVM).

All opcodes and byte layouts verified against TI DLPU115B (DLPC3420/DLPC3421
Software Programmer's Guide) and DLPU134 (DLPDLCR160CPEVM Software Guide).

Default 7-bit I2C address: 0x1B (8-bit write=0x36, read=0x37).
"""

from __future__ import annotations

import contextlib
import glob
import struct
import subprocess
import sys
import time
from enum import IntEnum
from typing import Dict, List, Optional, Tuple

try:
    from smbus2 import SMBus, i2c_msg
except ImportError:  # pragma: no cover - allows offline import/tests on Windows
    SMBus = None
    i2c_msg = None


class InputSource(IntEnum):
    EXTERNAL_VIDEO = 0x00
    TEST_PATTERN = 0x01
    SPLASH_SCREEN = 0x02


class TestPattern(IntEnum):
    SOLID_FIELD = 0x00
    HORIZONTAL_RAMP = 0x01
    VERTICAL_RAMP = 0x02
    HORIZONTAL_LINES = 0x03
    DIAGONAL_LINES = 0x04
    VERTICAL_LINES = 0x05
    GRID = 0x06
    CHECKERBOARD = 0x07
    COLORBARS = 0x08


# Safe EVM LED current limits (TI DLPU131A Table 1-1: Max 0.30A R, 0.40A G, 0.40A B)
# DLPA2005 / DLPC3421 10-bit DAC scale: ~0..1023 (typical EVM defaults: R~200mA, G~250mA, B~250mA)
EVM_MAX_LED_DAC = (450, 600, 600)


def _write_fb_blank(fb_sysfs: str, value: int) -> bool:
    """Write a fbdev blank level (0=unblank, 4=powerdown). Falls back to 'sudo -n tee'."""
    path = f"{fb_sysfs}/blank"
    try:
        with open(path, "w") as f:
            f.write(f"{value}\n")
        return True
    except PermissionError:
        try:
            subprocess.run(["sudo", "-n", "tee", path], input=f"{value}\n", text=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
            return True
        except (OSError, subprocess.CalledProcessError):
            return False
    except OSError:
        return False


@contextlib.contextmanager
def dsi_stream_paused(fb_sysfs: str = "/sys/class/graphics/fb0", settle_s: float = 0.3):
    """
    Stop the Raspberry Pi DSI HS stream (lanes back to LP11) for the duration of the block.

    TI DLPU134 §5.1 / DSI Setup Guide: the DSI lanes must stay in LP11 while the DLPC3421
    is configured (D7h/BDh/05h/07h); video may only be sent afterwards. Configuring the
    DLPC while the Pi already streams leaves the DSI receiver unlocked (the DMD keeps the
    last image, e.g. the checkerboard). Blanking fbdev (powerdown) disables the DRM CRTC,
    which stops rp1-dsi; unblanking restarts it with a fresh LP11 -> HS start.
    """
    paused = _write_fb_blank(fb_sysfs, 4)
    if not paused:
        print(f"WARNING: could not blank {fb_sysfs} (need root?); DSI stream not paused",
              file=sys.stderr)
    else:
        time.sleep(settle_s)
    try:
        yield paused
    finally:
        if paused:
            time.sleep(settle_s)
            _write_fb_blank(fb_sysfs, 0)


def find_dlpc3421_bus(addr: int = 0x1B) -> Optional[int]:
    """Scan Raspberry Pi 5 CAM/DISP I2C buses for a responding DLPC3421."""
    if SMBus is None:
        return None
    # On Raspberry Pi 5, CAM/DISP0 and CAM/DISP1 typically enumerate on i2c-10..i2c-15
    candidates: List[int] = []
    for path in sorted(glob.glob("/dev/i2c-*")):
        try:
            num = int(path.rsplit("-", 1)[1])
            if num >= 10:
                candidates.append(num)
        except ValueError:
            continue
    for bus_num in candidates + [1, 0]:
        try:
            with SMBus(bus_num) as bus:
                # Read Controller Device ID (0xD4) -> 1 byte (DLPC3421 = 0x0B or similar non-zero)
                w = i2c_msg.write(addr, [0xD4])
                r = i2c_msg.read(addr, 1)
                bus.i2c_rdwr(w, r)
                dev_id = list(r)[0]
                if dev_id not in (0x00, 0xFF):
                    return bus_num
        except OSError:
            continue
    return None


class DLPC3421:
    """I2C controller interface for TI DLPC3421 on DLPDLCR160CPEVM."""

    DEFAULT_ADDR = 0x1B  # 8-bit 0x36 >> 1

    # Verified DLPU115B opcodes
    OP_INPUT_SOURCE_W = 0x05
    OP_INPUT_SOURCE_R = 0x06
    OP_EXT_VIDEO_FMT_W = 0x07
    OP_EXT_VIDEO_FMT_R = 0x08
    OP_TEST_PATTERN_W = 0x0B
    OP_IMAGE_CROP_W = 0x10
    OP_DISPLAY_SIZE_W = 0x12
    OP_ORIENTATION_W = 0x14
    OP_CURTAIN_W = 0x16
    OP_FREEZE_W = 0x1A
    OP_INPUT_IMAGE_SIZE_W = 0x2E
    OP_LED_CTRL_METHOD_W = 0x50
    OP_LED_ENABLE_W = 0x52
    OP_LED_ENABLE_R = 0x53
    OP_LED_CURRENT_W = 0x54
    OP_LED_CURRENT_R = 0x55
    OP_LABB_CTRL_W = 0x80
    OP_CAIC_CTRL_W = 0x84
    OP_CCA_CTRL_W = 0x86
    OP_KEYSTONE_CTRL_W = 0x88
    OP_AUTO_FRAMING_R = 0xBA
    OP_KEYSTONE_PITCH_W = 0xBB
    OP_DSI_HS_CLK_W = 0xBD
    OP_DSI_HS_CLK_R = 0xBE
    OP_SHORT_STATUS_R = 0xD0
    OP_SYS_STATUS_R = 0xD1
    OP_SW_VERSION_R = 0xD2
    OP_DEV_ID_R = 0xD4
    OP_DSI_PORT_EN_W = 0xD7
    OP_DSI_PORT_EN_R = 0xD8

    def __init__(self, bus: Optional[int] = None, addr: int = DEFAULT_ADDR, dry_run: bool = False):
        self.addr = addr
        self.dry_run = dry_run
        if dry_run:
            self.bus_num = bus if bus is not None else -1
            self._bus = None
        else:
            if SMBus is None:
                raise RuntimeError("smbus2 is required on Linux/Raspberry Pi (pip install smbus2)")
            if bus is None:
                bus = find_dlpc3421_bus(addr)
                if bus is None:
                    raise RuntimeError(
                        f"DLPC3421 (0x{addr:02X}) not found on any /dev/i2c-* bus. "
                        "Verify EVM SW1 is ON and 4-pin JST ZH cable connects J3 -> EVM J8."
                    )
            self.bus_num = bus
            self._bus = SMBus(bus)

    def close(self) -> None:
        if self._bus is not None:
            self._bus.close()
            self._bus = None

    def __enter__(self) -> "DLPC3421":
        return self

    def __exit__(self, *args) -> None:
        self.close()

    def write(self, opcode: int, payload: List[int]) -> None:
        data = [opcode & 0xFF] + [b & 0xFF for b in payload]
        if self.dry_run:
            return
        msg = i2c_msg.write(self.addr, data)
        self._bus.i2c_rdwr(msg)

    def read(self, opcode: int, length: int) -> bytes:
        if self.dry_run:
            return bytes(length)
        w = i2c_msg.write(self.addr, [opcode & 0xFF])
        r = i2c_msg.read(self.addr, length)
        self._bus.i2c_rdwr(w, r)
        return bytes(list(r))

    # ------------------------------------------------------------------
    # DSI Bring-up (TI DLPU134 §5.1 exact sequence)
    # ------------------------------------------------------------------
    def init_dsi(self, width: int = 640, height: int = 360, hs_clock_mhz: int = 96) -> None:
        """
        Configure DLPC3421 to display external MIPI DSI video.
        Sequence: 1Ah(freeze) -> D7h -> 10h -> 2Eh -> BDh -> 07h -> 05h -> 1Ah(unfreeze).
        (0x12 DisplaySize does not exist on DLPC3421; 07h must precede 05h.)

        IMPORTANT: the host DSI lanes must be in LP11 (no HS stream) while this runs
        (TI DLPU134 §5.1). Wrap the call in ``dsi_stream_paused()`` (the CLI does it).
        """
        if not (80 <= hs_clock_mhz <= 235):
            raise ValueError(f"DSI HS clock {hs_clock_mhz} MHz outside DLPC3421 spec [80..235 MHz]")

        # Freeze image briefly to avoid transition glitches
        self.set_freeze(True)
        try:
            # 1. DsiPortEnable (D7h): 0x00 = enable DSI port (confirmed in TI DSI Guide p.3: W 36 d7 00)
            self.write(self.OP_DSI_PORT_EN_W, [0x00])
            time.sleep(0.02)

            # 2. ImageCrop (10h): start_x=0, start_y=0, width, height (4 x uint16 LE)
            crop = list(struct.pack("<HHHH", 0, 0, width, height))
            self.write(self.OP_IMAGE_CROP_W, crop)

            # 3. ExternalInputImageSize (2Eh): width, height (2 x uint16 LE)
            size = list(struct.pack("<HH", width, height))
            self.write(self.OP_INPUT_IMAGE_SIZE_W, size)

            # 4. DsiHsClockInput (BDh): HS clock in MHz (uint16 LE)
            clk = list(struct.pack("<H", int(hs_clock_mhz)))
            self.write(self.OP_DSI_HS_CLK_W, clk)

            # 5. ExternalVideoSourceFormat (07h): 0x00 = DSI auto-detect (MUST precede 05h per DLPU115B)
            self.write(self.OP_EXT_VIDEO_FMT_W, [0x00])

            # 6. InputSourceSelect (05h): 0x00 = External Video Port (applies 07h & 2Eh)
            self.write(self.OP_INPUT_SOURCE_W, [int(InputSource.EXTERNAL_VIDEO)])
        finally:
            time.sleep(0.02)
            self.set_freeze(False)

    # ------------------------------------------------------------------
    # Illumination (RGB LEDs)
    # ------------------------------------------------------------------
    def set_led_enable(self, red: bool = True, green: bool = True, blue: bool = True) -> None:
        val = (int(bool(red)) << 0) | (int(bool(green)) << 1) | (int(bool(blue)) << 2)
        self.write(self.OP_LED_ENABLE_W, [val])

    def get_led_enable(self) -> Tuple[bool, bool, bool]:
        b = self.read(self.OP_LED_ENABLE_R, 1)[0]
        return bool(b & 1), bool(b & 2), bool(b & 4)

    def set_led_current(self, red: int, green: int, blue: int, clamp_safe: bool = True) -> None:
        """Set manual RGB LED DAC currents (switches off CAIC auto-current first)."""
        if clamp_safe:
            red = max(0, min(red, EVM_MAX_LED_DAC[0]))
            green = max(0, min(green, EVM_MAX_LED_DAC[1]))
            blue = max(0, min(blue, EVM_MAX_LED_DAC[2]))
        self.write(self.OP_LED_CTRL_METHOD_W, [0x00])  # Manual LED current
        payload = list(struct.pack("<HHH", red, green, blue))
        self.write(self.OP_LED_CURRENT_W, payload)

    def get_led_current(self) -> Tuple[int, int, int]:
        raw = self.read(self.OP_LED_CURRENT_R, 6)
        return struct.unpack("<HHH", raw)

    # ------------------------------------------------------------------
    # Display Geometry, Patterns & Structured-Light Bypass
    # ------------------------------------------------------------------
    def set_orientation(self, flip_h: bool = False, flip_v: bool = False) -> None:
        # DLPU115B §3.1.14: b1 = short-axis (V) flip, b2 = long-axis (H) flip
        val = (int(bool(flip_v)) << 1) | (int(bool(flip_h)) << 2)
        self.write(self.OP_ORIENTATION_W, [val])

    def set_curtain(self, enable: bool, color: int = 0) -> None:
        # DLPU115B §3.1.16: b0=enable, b3:1=color (0=Black..7=White)
        val = (int(bool(enable)) & 1) | ((color & 0x7) << 1)
        self.write(self.OP_CURTAIN_W, [val])

    def set_freeze(self, enable: bool) -> None:
        self.write(self.OP_FREEZE_W, [1 if enable else 0])

    def set_test_pattern(self, pattern: TestPattern, fg_color: int = 7, bg_color: int = 0) -> None:
        # DLPU115B §3.1.7: Byte1 = b3:0 pattern, Byte2 = b6:4 fg, b2:0 bg
        # Byte count depends on the pattern (Table 3-15). Unused bytes MUST NOT be sent,
        # otherwise the DLPC3421 flags a communication error (short_status 0x83).
        # Verified on hardware: checkerboard takes 6 bytes (Table 3-15 says 7 -> TI typo).
        b1 = int(pattern) & 0x0F
        b2 = ((fg_color & 0x07) << 4) | (bg_color & 0x07)
        params = {
            TestPattern.SOLID_FIELD: [b1, b2],
            TestPattern.HORIZONTAL_RAMP: [b1, b2, 0, 255],          # start, end
            TestPattern.VERTICAL_RAMP: [b1, b2, 0, 255],
            TestPattern.HORIZONTAL_LINES: [b1, b2, 1, 9],           # fg width, bg width
            TestPattern.VERTICAL_LINES: [b1, b2, 1, 9],
            TestPattern.DIAGONAL_LINES: [b1, b2, 15, 15],           # h / v spacing
            TestPattern.GRID: [b1, b2, 1, 9, 1, 9],
            # 11-bit checker counts: H = 16, V = 9 (LSB, MSB[2:0])
            TestPattern.CHECKERBOARD: [b1, b2, 16, 0, 9, 0],
            TestPattern.COLORBARS: [b1],
        }[TestPattern(pattern)]
        self.write(self.OP_TEST_PATTERN_W, params)
        self.write(self.OP_INPUT_SOURCE_W, [int(InputSource.TEST_PATTERN)])

    def set_keystone(self, enable: bool, pitch_deg: float = 0.0, throw_ratio: float = 1.2, dmd_offset: float = 1.0) -> None:
        """Enable/disable 1D vertical keystone correction."""
        tr_u16 = int(round(throw_ratio * 256))
        off_u16 = int(round(dmd_offset * 256))
        self.write(self.OP_KEYSTONE_CTRL_W, list(struct.pack("<BHH", 1 if enable else 0, tr_u16, off_u16)))
        if enable:
            pitch_s16 = int(round(max(-40.0, min(40.0, pitch_deg)) * 256))
            self.write(self.OP_KEYSTONE_PITCH_W, list(struct.pack("<h", pitch_s16)))

    def set_structured_light_bypass(self, bypass: bool = True) -> None:
        """
        Disable LABB, CAIC, and CCA for linear optical response in structured
        light, 3D scanning, and projection mapping applications.
        """
        if bypass:
            self.write(self.OP_LABB_CTRL_W, [0x00, 0x00])  # LABB off
            self.write(self.OP_LED_CTRL_METHOD_W, [0x00])  # Manual LED (CAIC off)
            self.write(self.OP_CCA_CTRL_W, [0x00])         # CCA identity matrix
        else:
            self.write(self.OP_CCA_CTRL_W, [0x01])         # CCA enabled

    # ------------------------------------------------------------------
    # Diagnostics (including Auto-Framing BAh for DSI link debug!)
    # ------------------------------------------------------------------
    def get_auto_framing(self) -> Dict[str, float]:
        """Read detected external video timings directly from DLPC3421 (BAh)."""
        raw = self.read(self.OP_AUTO_FRAMING_R, 14)
        vsync_cnt, htot, vtot, hact, vact, pclk_raw = struct.unpack("<IHHHHH", raw)
        fps = (15_000_000.0 / vsync_cnt) if vsync_cnt > 0 else 0.0
        return {
            "fps": round(fps, 2),
            "htotal": htot,
            "vtotal": vtot,
            "hactive": hact,
            "vactive": vact,
            "pclk_raw": pclk_raw,
        }

    def get_status(self) -> Dict[str, object]:
        short_st = self.read(self.OP_SHORT_STATUS_R, 1)[0]
        sys_st = struct.unpack("<I", self.read(self.OP_SYS_STATUS_R, 4))[0]
        dev_id = self.read(self.OP_DEV_ID_R, 1)[0]
        src = self.read(self.OP_INPUT_SOURCE_R, 1)[0] & 0x03
        fmt = self.read(self.OP_EXT_VIDEO_FMT_R, 1)[0]
        hs_clk = struct.unpack("<H", self.read(self.OP_DSI_HS_CLK_R, 2))[0]
        dsi_en = self.read(self.OP_DSI_PORT_EN_R, 1)[0]
        leds = self.get_led_enable()
        currents = self.get_led_current()
        return {
            "i2c_bus": self.bus_num,
            "i2c_addr": f"0x{self.addr:02X}",
            "device_id": f"0x{dev_id:02X}",
            "short_status": f"0x{short_st:02X}",
            "system_status": f"0x{sys_st:08X}",
            "input_source": InputSource(src).name if src in (0, 1, 2) else f"0x{src:02X}",
            "ext_video_fmt": f"0x{fmt:02X}",
            "dsi_hs_clock_mhz": hs_clk,
            "dsi_port_reg": f"0x{dsi_en:02X}",
            "leds_enabled": {"R": leds[0], "G": leds[1], "B": leds[2]},
            "led_currents_dac": {"R": currents[0], "G": currents[1], "B": currents[2]},
            "auto_framing": self.get_auto_framing(),
        }

#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from dataclasses import dataclass
from typing import Iterable


@dataclass(frozen=True)
class RGBA:
    r: float
    g: float
    b: float
    a: float


@dataclass(frozen=True)
class OKLCH:
    l: float
    c: float
    h_rad: float


def clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def srgb_channel_to_linear(channel_255: float) -> float:
    srgb = channel_255 / 255.0
    if srgb <= 0.04045:
        return srgb / 12.92
    return ((srgb + 0.055) / 1.055) ** 2.4


def linear_channel_to_srgb_255(linear: float) -> float:
    if linear <= 0.0031308:
        srgb = 12.92 * linear
    else:
        srgb = 1.055 * (max(0.0, linear) ** (1.0 / 2.4)) - 0.055
    return srgb * 255.0


def parse_alpha(token: str | None) -> float:
    if token is None:
        return 1.0
    cleaned = token.strip()
    if cleaned.endswith("%"):
        return clamp(float(cleaned[:-1]) / 100.0, 0.0, 1.0)
    return clamp(float(cleaned), 0.0, 1.0)


def parse_angle_radians(token: str) -> float:
    s = token.strip().lower()
    if s.endswith("deg"):
        return math.radians(float(s[:-3]))
    if s.endswith("rad"):
        return float(s[:-3])
    if s.endswith("grad"):
        return math.radians(float(s[:-4]) * 0.9)
    if s.endswith("turn"):
        return float(s[:-4]) * 2.0 * math.pi
    return math.radians(float(s))


def oklab_to_linear_srgb(l_val: float, a_val: float, b_val: float) -> tuple[float, float, float]:
    l_p = l_val + 0.3963377774 * a_val + 0.2158037573 * b_val
    m_p = l_val - 0.1055613458 * a_val - 0.0638541728 * b_val
    s_p = l_val - 0.0894841775 * a_val - 1.2914855480 * b_val

    l_c = l_p * l_p * l_p
    m_c = m_p * m_p * m_p
    s_c = s_p * s_p * s_p

    r_lin = +4.0767416621 * l_c - 3.3077115913 * m_c + 0.2309699292 * s_c
    g_lin = -1.2684380046 * l_c + 2.6097574011 * m_c - 0.3413193965 * s_c
    b_lin = -0.0041960863 * l_c - 0.7034186147 * m_c + 1.7076147010 * s_c
    return r_lin, g_lin, b_lin


def rgba_to_oklch(color: RGBA) -> OKLCH:
    r_lin = srgb_channel_to_linear(color.r)
    g_lin = srgb_channel_to_linear(color.g)
    b_lin = srgb_channel_to_linear(color.b)

    l_c = 0.4122214708 * r_lin + 0.5363325363 * g_lin + 0.0514459929 * b_lin
    m_c = 0.2119034982 * r_lin + 0.6806995451 * g_lin + 0.1073969566 * b_lin
    s_c = 0.0883024619 * r_lin + 0.2817188376 * g_lin + 0.6299787005 * b_lin

    l_p = math.cbrt(l_c)
    m_p = math.cbrt(m_c)
    s_p = math.cbrt(s_c)

    l_val = 0.2104542553 * l_p + 0.7936177850 * m_p - 0.0040720468 * s_p
    a_val = 1.9779984951 * l_p - 2.4285922050 * m_p + 0.4505937099 * s_p
    b_val = 0.0259040371 * l_p + 0.7827717662 * m_p - 0.8086757660 * s_p

    return OKLCH(l_val, math.hypot(a_val, b_val), math.atan2(b_val, a_val))


def oklch_to_gamut_srgb(l_val: float, chroma: float, h_rad: float, alpha: float) -> RGBA:
    # 超出 sRGB 色域时固定 L 与 H 二分收敛色度 C，避免通道硬截断造成色相漂移
    if l_val <= 0.0:
        return RGBA(0.0, 0.0, 0.0, alpha)
    if l_val >= 1.0:
        return RGBA(255.0, 255.0, 255.0, alpha)

    def try_chroma(c_try: float) -> tuple[bool, float, float, float]:
        r_l, g_l, b_l = oklab_to_linear_srgb(l_val, c_try * math.cos(h_rad), c_try * math.sin(h_rad))
        valid = (-1e-5 <= r_l <= 1.00001) and (-1e-5 <= g_l <= 1.00001) and (-1e-5 <= b_l <= 1.00001)
        return valid, r_l, g_l, b_l

    valid, r_l, g_l, b_l = try_chroma(chroma)
    if not valid:
        lo_c, hi_c = 0.0, chroma
        for _ in range(24):
            mid_c = (lo_c + hi_c) * 0.5
            mid_ok, r_m, g_m, b_m = try_chroma(mid_c)
            if mid_ok:
                lo_c = mid_c
                r_l, g_l, b_l = r_m, g_m, b_m
            else:
                hi_c = mid_c

    return RGBA(
        clamp(linear_channel_to_srgb_255(clamp(r_l, 0.0, 1.0)), 0.0, 255.0),
        clamp(linear_channel_to_srgb_255(clamp(g_l, 0.0, 1.0)), 0.0, 255.0),
        clamp(linear_channel_to_srgb_255(clamp(b_l, 0.0, 1.0)), 0.0, 255.0),
        alpha,
    )


def format_oklch_css(color: RGBA) -> str:
    o = rgba_to_oklch(color)
    hue_deg = (math.degrees(o.h_rad) % 360.0 + 360.0) % 360.0
    if o.c < 1e-4:
        return f"oklch({o.l:.3f} 0 0)"
    return f"oklch({o.l:.3f} {o.c:.3f} {hue_deg:.1f})"


def split_func_args(inner: str) -> tuple[list[str], str | None]:
    if "/" in inner:
        main_part, alpha_part = inner.split("/", 1)
        tokens = [t for t in re.split(r"[\s,]+", main_part.strip()) if t]
        return tokens, alpha_part.strip()
    tokens = [t for t in re.split(r"[\s,]+", inner.strip()) if t]
    if len(tokens) == 4:
        return tokens[:3], tokens[3]
    return tokens, None


def parse_rgb_channel(token: str) -> float:
    if token.endswith("%"):
        return clamp(float(token[:-1]) * 2.55, 0.0, 255.0)
    return clamp(float(token), 0.0, 255.0)


def parse_unit_or_percent(token: str) -> float:
    if token.endswith("%"):
        return float(token[:-1]) / 100.0
    return float(token)


def hsl_to_rgba(h_rad: float, s_val: float, l_val: float, alpha: float) -> RGBA:
    h_deg = (math.degrees(h_rad) % 360.0 + 360.0) % 360.0
    s_clamped = clamp(s_val, 0.0, 1.0)
    l_clamped = clamp(l_val, 0.0, 1.0)
    c = (1.0 - abs(2.0 * l_clamped - 1.0)) * s_clamped
    x = c * (1.0 - abs((h_deg / 60.0) % 2.0 - 1.0))
    m = l_clamped - c * 0.5
    sector = int(h_deg // 60.0) % 6
    rgb_table = [
        (c, x, 0.0),
        (x, c, 0.0),
        (0.0, c, x),
        (0.0, x, c),
        (x, 0.0, c),
        (c, 0.0, x),
    ]
    r_1, g_1, b_1 = rgb_table[sector]
    return RGBA((r_1 + m) * 255.0, (g_1 + m) * 255.0, (b_1 + m) * 255.0, alpha)


def parse_color(raw: str) -> RGBA:
    s = raw.strip().lower()
    if s == "transparent":
        return RGBA(0.0, 0.0, 0.0, 0.0)

    if s.startswith("#"):
        h = s[1:]
        if len(h) == 3:
            r, g, b = (int(c * 2, 16) for c in h)
            return RGBA(float(r), float(g), float(b), 1.0)
        if len(h) == 4:
            r, g, b, a = (int(c * 2, 16) for c in h)
            return RGBA(float(r), float(g), float(b), a / 255.0)
        if len(h) == 6:
            return RGBA(float(int(h[0:2], 16)), float(int(h[2:4], 16)), float(int(h[4:6], 16)), 1.0)
        if len(h) == 8:
            return RGBA(
                float(int(h[0:2], 16)),
                float(int(h[2:4], 16)),
                float(int(h[4:6], 16)),
                int(h[6:8], 16) / 255.0,
            )
        raise ValueError(f"Invalid hex color: {raw}")

    fn_match = re.match(r"^([a-z]+)\((.*)\)$", s)
    if not fn_match:
        raise ValueError(f"Unsupported color format: {raw}")

    fn_name, inner = fn_match.group(1), fn_match.group(2)
    tokens, alpha_tok = split_func_args(inner)
    if len(tokens) != 3:
        raise ValueError(f"Invalid channel count in color: {raw}")
    alpha = parse_alpha(alpha_tok)

    if fn_name in ("rgb", "rgba"):
        return RGBA(
            parse_rgb_channel(tokens[0]),
            parse_rgb_channel(tokens[1]),
            parse_rgb_channel(tokens[2]),
            alpha,
        )

    if fn_name in ("hsl", "hsla"):
        return hsl_to_rgba(
            parse_angle_radians(tokens[0]),
            parse_unit_or_percent(tokens[1]),
            parse_unit_or_percent(tokens[2]),
            alpha,
        )

    if fn_name == "oklch":
        l_val = clamp(parse_unit_or_percent(tokens[0]), 0.0, 1.0)
        c_raw = float(tokens[1][:-1]) * 0.004 if tokens[1].endswith("%") else float(tokens[1])
        h_rad = 0.0 if tokens[2] == "none" else parse_angle_radians(tokens[2])
        return oklch_to_gamut_srgb(l_val, max(0.0, c_raw), h_rad, alpha)

    if fn_name == "oklab":
        l_val = clamp(parse_unit_or_percent(tokens[0]), 0.0, 1.0)
        a_val = float(tokens[1][:-1]) * 0.004 if tokens[1].endswith("%") else float(tokens[1])
        b_val = float(tokens[2][:-1]) * 0.004 if tokens[2].endswith("%") else float(tokens[2])
        return oklch_to_gamut_srgb(l_val, math.hypot(a_val, b_val), math.atan2(b_val, a_val), alpha)

    raise ValueError(f"Unsupported color function: {raw}")


def composite_over(fg: RGBA, bg: RGBA, extra_opacity: float) -> RGBA:
    alpha = clamp(fg.a * extra_opacity, 0.0, 1.0)
    return RGBA(
        alpha * fg.r + (1.0 - alpha) * bg.r,
        alpha * fg.g + (1.0 - alpha) * bg.g,
        alpha * fg.b + (1.0 - alpha) * bg.b,
        1.0,
    )


def to_hex(color: RGBA) -> str:
    return "#{:02X}{:02X}{:02X}".format(
        int(round(clamp(color.r, 0.0, 255.0))),
        int(round(clamp(color.g, 0.0, 255.0))),
        int(round(clamp(color.b, 0.0, 255.0))),
    )


def relative_luminance(color: RGBA) -> float:
    return (
        0.2126 * srgb_channel_to_linear(color.r)
        + 0.7152 * srgb_channel_to_linear(color.g)
        + 0.0722 * srgb_channel_to_linear(color.b)
    )


def contrast_ratio(c1: RGBA, c2: RGBA) -> float:
    l1 = relative_luminance(c1)
    l2 = relative_luminance(c2)
    bright, dark = (l1, l2) if l1 >= l2 else (l2, l1)
    return (bright + 0.05) / (dark + 0.05)


def apca_contrast_lc(fg: RGBA, bg: RGBA) -> float:
    # APCA 0.0.98G-4g 区分前景/背景极性，修正 WCAG 2.x 在深色模式与高饱和底色上的感知偏差
    def soft_clamp(y_val: float) -> float:
        if y_val < 0.0:
            return 0.0
        if y_val < 0.022:
            return y_val + ((0.022 - y_val) ** 1.414)
        return y_val

    def apca_y(c: RGBA) -> float:
        r_s = (clamp(c.r, 0.0, 255.0) / 255.0) ** 2.4
        g_s = (clamp(c.g, 0.0, 255.0) / 255.0) ** 2.4
        b_s = (clamp(c.b, 0.0, 255.0) / 255.0) ** 2.4
        return soft_clamp(0.2126729 * r_s + 0.7151522 * g_s + 0.0721750 * b_s)

    y_txt = apca_y(fg)
    y_bg = apca_y(bg)
    if abs(y_bg - y_txt) < 0.0005:
        return 0.0

    if y_bg > y_txt:
        sapc = ((y_bg ** 0.56) - (y_txt ** 0.57)) * 1.14
        if sapc < 0.1:
            return 0.0
        return (sapc - 0.027) * 100.0

    sapc = ((y_bg ** 0.65) - (y_txt ** 0.62)) * 1.14
    if sapc > -0.1:
        return 0.0
    return (sapc + 0.027) * 100.0


def apca_tier_label(abs_lc: float) -> str:
    if abs_lc >= 75.0:
        return "body-fluent(>=75)"
    if abs_lc >= 60.0:
        return "content-ok(>=60)"
    if abs_lc >= 45.0:
        return "large-text(>=45)"
    if abs_lc >= 30.0:
        return "ui-boundary(>=30)"
    return "sub-threshold(<30)"


def suggest_accessible_color(
    fg: RGBA,
    bg: RGBA,
    target_wcag: float,
    target_apca: float,
) -> dict[str, object] | None:
    def meets_targets(candidate: RGBA) -> bool:
        wcag_ok = contrast_ratio(candidate, bg) >= target_wcag
        apca_ok = abs(apca_contrast_lc(candidate, bg)) >= target_apca
        return wcag_ok and apca_ok

    current_quant = parse_color(to_hex(fg))
    if meets_targets(current_quant):
        return {
            "hex": to_hex(current_quant),
            "oklch": format_oklch_css(current_quant),
            "ratio": round(contrast_ratio(current_quant, bg), 2),
            "apca_lc": round(apca_contrast_lc(current_quant, bg), 1),
            "direction": "unchanged",
        }

    origin = rgba_to_oklch(fg)
    candidates: list[tuple[float, str, RGBA]] = []

    for direction, extreme_l in (("darken", 0.0), ("lighten", 1.0)):
        extreme_rgba = RGBA(0.0, 0.0, 0.0, 1.0) if extreme_l == 0.0 else RGBA(255.0, 255.0, 255.0, 1.0)
        if not meets_targets(extreme_rgba):
            continue

        near_l = origin.l
        far_l = extreme_l
        for _ in range(30):
            mid_l = (near_l + far_l) * 0.5
            cand = oklch_to_gamut_srgb(mid_l, origin.c, origin.h_rad, 1.0)
            if meets_targets(cand):
                far_l = mid_l
            else:
                near_l = mid_l

        chosen_l = far_l
        quant = parse_color(to_hex(oklch_to_gamut_srgb(chosen_l, origin.c, origin.h_rad, 1.0)))
        step = -0.002 if direction == "darken" else 0.002
        guards = 0
        while not meets_targets(quant) and guards < 256:
            chosen_l = clamp(chosen_l + step, 0.0, 1.0)
            quant = parse_color(to_hex(oklch_to_gamut_srgb(chosen_l, origin.c, origin.h_rad, 1.0)))
            guards += 1

        if meets_targets(quant):
            delta_l = abs(rgba_to_oklch(quant).l - origin.l)
            candidates.append((delta_l, direction, quant))

    if not candidates:
        return None
    candidates.sort(key=lambda item: item[0])
    _, direction, winner = candidates[0]
    return {
        "hex": to_hex(winner),
        "oklch": format_oklch_css(winner),
        "ratio": round(contrast_ratio(winner, bg), 2),
        "apca_lc": round(apca_contrast_lc(winner, bg), 1),
        "direction": direction,
    }


def generate_tinted_neutral_scale(brand_raw: str, chroma_strength: float) -> dict[str, object]:
    brand_rgba = parse_color(brand_raw)
    brand_oklch = rgba_to_oklch(brand_rgba)
    hue_deg = (math.degrees(brand_oklch.h_rad) % 360.0 + 360.0) % 360.0
    # 浅底与极暗底减小色度防止发脏，中灰阶略提色度保持品牌冷暖性格
    ladder = [
        ("50", 0.985, 0.003),
        ("100", 0.965, 0.005),
        ("200", 0.925, 0.007),
        ("300", 0.870, 0.010),
        ("400", 0.710, 0.014),
        ("500", 0.560, 0.016),
        ("600", 0.450, 0.015),
        ("700", 0.370, 0.013),
        ("800", 0.275, 0.011),
        ("900", 0.205, 0.009),
        ("950", 0.150, 0.007),
    ]
    white = RGBA(255.0, 255.0, 255.0, 1.0)
    dark_surface = oklch_to_gamut_srgb(0.150, 0.007 * chroma_strength, brand_oklch.h_rad, 1.0)

    steps: list[dict[str, object]] = []
    for step_name, l_val, base_c in ladder:
        c_val = base_c * chroma_strength if brand_oklch.c > 0.005 else 0.0
        swatch = parse_color(to_hex(oklch_to_gamut_srgb(l_val, c_val, brand_oklch.h_rad, 1.0)))
        steps.append(
            {
                "step": step_name,
                "hex": to_hex(swatch),
                "oklch": format_oklch_css(swatch),
                "wcag_on_white": round(contrast_ratio(swatch, white), 2),
                "apca_on_white": round(apca_contrast_lc(swatch, white), 1),
                "wcag_on_950": round(contrast_ratio(swatch, dark_surface), 2),
                "apca_on_950": round(apca_contrast_lc(swatch, dark_surface), 1),
            }
        )

    return {
        "brand_input": brand_raw,
        "brand_hex": to_hex(brand_rgba),
        "hue_deg": round(hue_deg, 1),
        "scale": steps,
    }


def evaluate_pair(
    fg_raw: str,
    bg_raw: str,
    opacity: float,
    base_bg_raw: str,
    suggest: bool,
    target_wcag: float,
    target_apca: float,
) -> dict[str, object]:
    base_bg = parse_color(base_bg_raw)
    bg_parsed = parse_color(bg_raw)
    effective_bg = composite_over(bg_parsed, base_bg, 1.0) if bg_parsed.a < 1.0 else bg_parsed

    fg_parsed = parse_color(fg_raw)
    effective_fg = composite_over(fg_parsed, effective_bg, opacity)

    ratio = contrast_ratio(effective_fg, effective_bg)
    lc = apca_contrast_lc(effective_fg, effective_bg)
    abs_lc = abs(lc)
    result: dict[str, object] = {
        "fg_input": fg_raw,
        "bg_input": bg_raw,
        "effective_fg": to_hex(effective_fg),
        "effective_fg_oklch": format_oklch_css(effective_fg),
        "effective_bg": to_hex(effective_bg),
        "ratio": round(ratio, 2),
        "ratio_exact": round(ratio, 4),
        "apca_lc": round(lc, 1),
        "apca_tier": apca_tier_label(abs_lc),
        "pass_aa_normal": ratio >= 4.5,
        "pass_aa_large_ui": ratio >= 3.0,
        "pass_aaa_normal": ratio >= 7.0,
        "pass_apca_body": abs_lc >= 60.0,
        "pass_apca_large": abs_lc >= 45.0,
        "formatted": f"{to_hex(effective_fg)} on {to_hex(effective_bg)} = {ratio:.2f}:1 (APCA Lc {lc:+.1f})",
    }
    if suggest:
        result["suggestion"] = suggest_accessible_color(effective_fg, effective_bg, target_wcag, target_apca)
    return result


def parse_batch_pairs(items: Iterable[str]) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for item in items:
        if "|" not in item:
            raise ValueError(f"Batch item must use 'foreground|background' separator: {item}")
        fg, bg = item.split("|", 1)
        pairs.append((fg.strip(), bg.strip()))
    return pairs


def format_status_label(item: dict[str, object]) -> str:
    if item["pass_aaa_normal"]:
        return "AAA"
    if item["pass_aa_normal"]:
        return "AA-normal"
    if item["pass_aa_large_ui"]:
        return "AA-large/UI"
    return "FAIL"


def main() -> int:
    parser = argparse.ArgumentParser(
        description="WCAG 2.x + APCA dual-track contrast engine & OKLCH tinted-neutral generator"
    )
    parser.add_argument("fg", nargs="?", help="Foreground color (#hex, rgb, hsl, oklab, oklch)")
    parser.add_argument("bg", nargs="?", help="Background color (#hex, rgb, hsl, oklab, oklch)")
    parser.add_argument("--opacity", type=float, default=1.0, help="Additional element opacity (0..1)")
    parser.add_argument("--base-bg", default="#FFFFFF", help="Backdrop solid color when bg is translucent")
    parser.add_argument("--suggest", action="store_true", help="Recommend nearest accessible color in OKLCH")
    parser.add_argument("--target", type=float, default=4.5, help="Target WCAG contrast ratio for --suggest")
    parser.add_argument("--apca-target", type=float, default=0.0, help="Optional minimum |Lc| APCA target for --suggest")
    parser.add_argument("--batch", nargs="+", help="Batch pairs formatted as 'fg|bg'")
    parser.add_argument(
        "--tinted-neutrals",
        metavar="BRAND_COLOR",
        help="Generate an 11-step (50-950) OKLCH brand-tinted neutral palette",
    )
    parser.add_argument(
        "--tint-strength",
        type=float,
        default=1.0,
        help="Chroma multiplier for --tinted-neutrals (default 1.0)",
    )
    parser.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output")

    args = parser.parse_args()

    if args.tinted_neutrals:
        palette = generate_tinted_neutral_scale(args.tinted_neutrals, clamp(args.tint_strength, 0.0, 2.5))
        if args.as_json:
            print(json.dumps(palette, ensure_ascii=False, indent=2))
            return 0
        print(f"Tinted Neutrals from {palette['brand_hex']} (Hue {palette['hue_deg']} deg):")
        for s in palette["scale"]:
            print(
                f"  neutral-{s['step']:3s}  {s['hex']}  {s['oklch']:26s}  "
                f"onWhite={s['wcag_on_white']:5.2f}:1 (Lc {s['apca_on_white']:+6.1f})  "
                f"on950={s['wcag_on_950']:5.2f}:1 (Lc {s['apca_on_950']:+6.1f})"
            )
        return 0

    if args.batch:
        pairs = parse_batch_pairs(args.batch)
    elif args.fg and args.bg:
        pairs = [(args.fg, args.bg)]
    else:
        parser.print_help()
        return 1

    results = [
        evaluate_pair(fg, bg, args.opacity, args.base_bg, args.suggest, args.target, args.apca_target)
        for fg, bg in pairs
    ]

    if args.as_json:
        payload = results[0] if len(results) == 1 else results
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    for item in results:
        line = f"{item['formatted']}  [{format_status_label(item)} | {item['apca_tier']}]"
        suggestion = item.get("suggestion")
        if args.suggest and isinstance(suggestion, dict):
            line += (
                f"  -> suggest(>={args.target}): {suggestion['hex']} / {suggestion['oklch']} "
                f"({suggestion['ratio']:.2f}:1, Lc {suggestion['apca_lc']:+.1f}, {suggestion['direction']})"
            )
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""TheShiningFakeCompiler - A fake build script that slowly loses its mind."""

from __future__ import annotations

import argparse
import os
import random
import re
import shutil
import sys
import textwrap
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator

DEFAULT_PHRASE = "All work and no play makes Jack a dull boy."

KEY_NEIGHBORS: dict[str, str] = {
    "a": "qwsz",   "b": "vghn",   "c": "xdfv",   "d": "serfcx",
    "e": "wsdfr",  "f": "dcvgtr", "g": "fvbhyt", "h": "gbnjuy",
    "i": "ujko",   "j": "hnmklu", "k": "jmloi",  "l": "mkop",
    "m": "njkl",   "n": "bhjm",   "o": "iklp",   "p": "ol",
    "q": "wa",     "r": "edft",   "s": "wazxde", "t": "rfgy",
    "u": "yhji",   "v": "cfgb",   "w": "qase",   "x": "zsdc",
    "y": "tghu",   "z": "asx",
}

SUBTLE_WARNINGS: tuple[str, ...] = (
    "src/overlook/hotel.c:237:14: warning: unused variable 'play' [-Wunused-variable]",
    "src/core/scheduler.c:1980:9: warning: 'jack' is implicitly marked dull [-Woverlook]",
    "include/caretaker.h:42:5: warning: infinite loop detected in winter_isolation() [-Wforever]",
    "src/ui/typewriter.c:114:22: warning: comparison between 'work' and 'play' always favors 'work'",
    "src/net/radio.c:88:3: warning: unreachable host 'outside_world' (snowstorm timeout)",
    "src/memory/maze.c:237:1: warning: control reaches end of non-void corridor [-Wreturn-type]",
)

FATAL_GLITCH_LINES: tuple[str, ...] = (
    "ld: warning: duplicate symbol '_all_work' in room_237.o",
    "src/core/sanity.c:237:19: error: expected 'play' before 'dull' token",
    "ld: fatal error: room 237: symbol '_play' not found for architecture x86_64",
    "clang: error: linker command failed with exit code 237 (use -v to see who's here)",
)

FALLBACK_BUILD_LOG: tuple[str, ...] = (
    "-- The C compiler identification is AppleClang 16.0.0",
    "-- Detecting C compiler ABI info - done",
    "-- Check for working C compiler: /usr/bin/cc - skipped",
    "-- Configuring done (0.4s)",
    "-- Generating done (0.1s)",
    "[  4%] Building C object CMakeFiles/overlook.dir/src/main.c.o",
    "[  9%] Building C object CMakeFiles/overlook.dir/src/core/engine.c.o",
    "[ 14%] Building C object CMakeFiles/overlook.dir/src/core/memory.c.o",
    "[ 21%] Building C object CMakeFiles/overlook.dir/src/io/stream.c.o",
    "[ 28%] Building C object CMakeFiles/overlook.dir/src/io/buffer.c.o",
    "[ 35%] Building C object CMakeFiles/overlook.dir/src/net/socket.c.o",
    "[ 43%] Building C object CMakeFiles/overlook.dir/src/net/tls.c.o",
    "[ 52%] Building C object CMakeFiles/overlook.dir/src/ui/render.c.o",
    "[ 61%] Building C object CMakeFiles/overlook.dir/src/ui/layout.c.o",
    "[ 69%] Building C object CMakeFiles/overlook.dir/src/core/scheduler.c.o",
    "[ 77%] Building C object CMakeFiles/overlook.dir/src/overlook/boiler.c.o",
    "[ 84%] Building C object CMakeFiles/overlook.dir/src/overlook/maze.c.o",
    "[ 91%] Building C object CMakeFiles/overlook.dir/src/overlook/room237.c.o",
    "[ 96%] Linking C executable overlook-daemon",
)

TRAP_MESSAGES: tuple[str, ...] = (
    "SIGINT ignored: Here's Johnny. (Press Ctrl+C again to escape)",
    "SIGINT ignored: You've always been the caretaker here. (Press Ctrl+C again to quit)",
    "SIGINT ignored: We don't leave the Overlook in winter. (Press Ctrl+C again to force exit)",
)


class Ansi:
    RESET = "\033[0m"
    DIM = "\033[2m"
    BOLD = "\033[1m"
    RED = "\033[31m"
    GREEN = "\033[32m"
    YELLOW = "\033[33m"
    CYAN = "\033[36m"


@dataclass(frozen=True)
class Config:
    mode: str
    phrase: str
    log_path: Path
    speed: float
    max_lines: int | None
    seed: int | None
    use_color: bool
    trap_sigint: bool
    bell: bool


def apply_case(replacement: str, reference: str, rng: random.Random) -> str:
    """Usually preserve original letter case, occasionally simulating a missed Shift key."""
    if reference.isupper() and rng.random() < 0.75:
        return replacement.upper()
    return replacement.lower()


def apply_single_typo(text: str, rng: random.Random) -> str:
    """Apply one realistic typing error without crashing on edge cases or no-ops."""
    if not text:
        return text

    letter_indices = [i for i, ch in enumerate(text) if ch.lower() in KEY_NEIGHBORS]
    space_indices = [i for i, ch in enumerate(text) if ch == " "]
    swap_indices = [i for i in range(len(text) - 1) if text[i] != text[i + 1]]

    # Weighted choices matching the original distribution:
    # reversed 50%, missing 20%, wrong 10%, extra 10%, missing space 10%
    candidates: list[tuple[str, float]] = []
    if swap_indices:
        candidates.append(("reverse", 0.50))
    if len(text) > 1:
        candidates.append(("missing", 0.20))
    if letter_indices:
        candidates.append(("wrong", 0.10))
        candidates.append(("extra", 0.10))
    if space_indices:
        candidates.append(("missing_space", 0.10))

    if not candidates:
        return text

    ops, weights = zip(*candidates)
    op = rng.choices(ops, weights=weights, k=1)[0]

    if op == "extra":
        idx = rng.choice(letter_indices)
        neighbor = rng.choice(KEY_NEIGHBORS[text[idx].lower()])
        extra_char = apply_case(neighbor, text[idx], rng)
        return text[:idx] + extra_char + text[idx:]

    if op == "missing":
        idx = rng.randrange(len(text))
        return text[:idx] + text[idx + 1 :]

    if op == "wrong":
        idx = rng.choice(letter_indices)
        neighbor = rng.choice(KEY_NEIGHBORS[text[idx].lower()])
        wrong_char = apply_case(neighbor, text[idx], rng)
        return text[:idx] + wrong_char + text[idx + 1 :]

    if op == "missing_space":
        idx = rng.choice(space_indices)
        return text[:idx] + text[idx + 1 :]

    # op == "reverse"
    idx = rng.choice(swap_indices)
    chars = list(text)
    chars[idx], chars[idx + 1] = chars[idx + 1], chars[idx]
    return "".join(chars)


def generate_typo(text: str, rng: random.Random, madness: float = 0.0) -> str:
    """
    Generate a line with realistic typos.
    madness in [0.0, 1.0] controls typo probability and occasional multi-typo bursts.
    """
    typo_prob = min(0.92, 0.50 + madness * 0.35)
    if rng.random() >= typo_prob:
        return text

    result = apply_single_typo(text, rng)
    # As madness deepens, occasionally introduce a second or third slip.
    if madness > 0.45 and rng.random() < (madness - 0.35) * 0.6:
        result = apply_single_typo(result, rng)
    if madness > 0.8 and rng.random() < 0.2:
        result = apply_single_typo(result, rng)
    return result


def paint(text: str, color: str, enabled: bool) -> str:
    return f"{color}{text}{Ansi.RESET}" if enabled else text


def highlight_compiler_line(line: str, use_color: bool) -> str:
    if not use_color:
        return line
    lower = line.lower()
    if "fatal error" in lower or "error:" in lower:
        return paint(line, Ansi.RED + Ansi.BOLD, True)
    if "warning:" in lower:
        return paint(line, Ansi.YELLOW, True)
    if re.match(r"^\[\s*\d+%\]", line):
        return re.sub(
            r"^(\[\s*\d+%\])",
            lambda m: paint(m.group(1), Ansi.GREEN, True),
            line,
        )
    if line.startswith("-- "):
        return paint(line, Ansi.CYAN, True)
    return line


def load_log_lines(log_path: Path) -> list[str]:
    if log_path.is_file():
        with log_path.open("r", encoding="utf-8", errors="replace") as f:
            lines = [line.rstrip("\r\n") for line in f]
            if lines:
                return lines
    return list(FALLBACK_BUILD_LOG)


def scaled_sleep(seconds: float, speed: float) -> None:
    if seconds > 0 and speed > 0:
        time.sleep(seconds / speed)


def type_line(
    line: str,
    rng: random.Random,
    speed: float,
    madness: float,
    color: str = "",
    use_color: bool = False,
    bell: bool = False,
) -> None:
    """Print a line character-by-character with organic typewriter cadence."""
    if use_color and color:
        sys.stdout.write(color)

    # Typing accelerates as madness rises, with jitter and micro-hesitations.
    base_delay = max(0.012, 0.048 - madness * 0.028)
    for ch in line:
        sys.stdout.write(ch)
        sys.stdout.flush()
        if ch == " ":
            delay = rng.uniform(base_delay * 0.5, base_delay * 1.6)
        elif ch in ".,;:!?":
            delay = rng.uniform(base_delay * 1.5, base_delay * 3.5)
        else:
            delay = rng.uniform(base_delay * 0.4, base_delay * 1.9)
        scaled_sleep(delay, speed)

    if use_color and color:
        sys.stdout.write(Ansi.RESET)
    if bell and rng.random() < 0.25:
        sys.stdout.write("\a")
    sys.stdout.write("\n")
    sys.stdout.flush()
    scaled_sleep(rng.uniform(0.06, max(0.14, 0.35 - madness * 0.18)), speed)


def play_build_log(cfg: Config, rng: random.Random) -> None:
    lines = load_log_lines(cfg.log_path)
    total = max(1, len(lines))
    warnings_pool = list(SUBTLE_WARNINGS)
    rng.shuffle(warnings_pool)

    for idx, line in enumerate(lines):
        progress = idx / total

        # Authentic bursty compiler timing
        if rng.random() < 0.08:
            scaled_sleep(rng.uniform(0.08, 0.45), cfg.speed)
        else:
            scaled_sleep(rng.uniform(0.002, 0.018), cfg.speed)

        print(highlight_compiler_line(line, cfg.use_color), flush=True)

        if cfg.mode != "cinematic":
            continue

        # Act 2: subtle infiltration starting past halfway
        if 0.55 < progress < 0.92:
            if warnings_pool and rng.random() < 0.045:
                warn = warnings_pool.pop()
                print(highlight_compiler_line(warn, cfg.use_color), flush=True)
                scaled_sleep(rng.uniform(0.05, 0.18), cfg.speed)
            elif progress > 0.72 and rng.random() < 0.015:
                # A fleeting blink-and-you-miss-it flash of the phrase
                print(paint(cfg.phrase, Ansi.DIM, cfg.use_color), flush=True)

    if cfg.mode == "cinematic":
        # Act 3: dramatic breakdown before the typewriter takes over
        scaled_sleep(0.35, cfg.speed)
        for glitch in FATAL_GLITCH_LINES:
            print(highlight_compiler_line(glitch, cfg.use_color), flush=True)
            scaled_sleep(rng.uniform(0.08, 0.25), cfg.speed)
        if cfg.bell:
            sys.stdout.write("\a")
            sys.stdout.flush()
        scaled_sleep(1.3, cfg.speed)
        print(flush=True)


def kubrick_lines(phrase: str, rng: random.Random) -> Iterator[tuple[str, float, str]]:
    """
    Yield (formatted_line, madness_level, ansi_color) cycling through
    Kubrick-inspired manuscript layouts as sanity decays.
    """
    styles = ("plain", "cascade", "centered", "paragraph", "script", "manic")
    style_idx = 0
    lines_in_style = 0
    style_budget = rng.randint(6, 11)
    cascade_step = 0
    cascade_dir = 1
    line_num = 0

    while True:
        line_num += 1
        madness = min(1.0, line_num / 65.0)
        width = max(48, shutil.get_terminal_size(fallback=(80, 24)).columns)

        # Rotate layout after completing a block
        if lines_in_style >= style_budget:
            style_idx = (style_idx + 1) % len(styles)
            # After first full cycle, pick styles semi-randomly
            if line_num > 40:
                style_idx = rng.randrange(len(styles))
            lines_in_style = 0
            style_budget = rng.randint(5, 10)
            yield ("", madness, "")

        style = styles[style_idx]
        lines_in_style += 1

        # Rare Room 237 / REDRUM easter egg at high madness
        if madness > 0.65 and rng.random() < 0.025:
            secret = rng.choice(["REDRUM", "R E D R U M", "ROOM 237"])
            yield (secret.center(width), madness, Ansi.RED + Ansi.BOLD)
            continue

        raw = generate_typo(phrase, rng, madness)

        if style == "plain":
            yield (raw, madness, "")

        elif style == "cascade":
            max_indent = max(4, min(32, width - len(raw) - 2))
            indent = " " * (cascade_step * 2)
            yield (f"{indent}{raw}", madness, "")
            cascade_step += cascade_dir
            if cascade_step * 2 >= max_indent or cascade_step <= 0:
                cascade_dir *= -1
                cascade_step = max(0, min(cascade_step, max_indent // 2))

        elif style == "centered":
            yield (raw.center(width), madness, "")

        elif style == "paragraph":
            block = "  ".join(generate_typo(phrase, rng, madness) for _ in range(3))
            wrapped = textwrap.fill(block, width=min(width - 4, 76))
            for subline in wrapped.splitlines():
                yield (subline, madness, "")

        elif style == "script":
            speaker = rng.choice(["JACK", "JACK", "JACK", "WENDY", "DANNY"])
            yield (f"{speaker:>6}: {raw}", madness, Ansi.DIM if speaker != "JACK" else "")

        elif style == "manic":
            roll = rng.random()
            if roll < 0.35:
                yield (raw.upper(), madness, Ansi.BOLD)
            elif roll < 0.65:
                spaced = " ".join(raw.upper())
                yield (spaced[:width], madness, Ansi.RED)
            else:
                yield (f"[ERROR] {raw}", madness, Ansi.RED)


def run_classic_loop(cfg: Config, rng: random.Random) -> None:
    count = 0
    while cfg.max_lines is None or count < cfg.max_lines:
        scaled_sleep(rng.random() * 0.5, cfg.speed)
        print(generate_typo(cfg.phrase, rng, madness=0.25), flush=True)
        count += 1


def run_cinematic_loop(cfg: Config, rng: random.Random) -> None:
    count = 0
    for line, madness, color in kubrick_lines(cfg.phrase, rng):
        if cfg.max_lines is not None and count >= cfg.max_lines:
            break
        if not line:
            print(flush=True)
            scaled_sleep(0.25, cfg.speed)
            continue
        type_line(
            line,
            rng=rng,
            speed=cfg.speed,
            madness=madness,
            color=color,
            use_color=cfg.use_color,
            bell=cfg.bell,
        )
        count += 1


def parse_args(argv: Iterable[str] | None = None) -> Config:
    script_dir = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(
        prog="build.py",
        description="A fake compiler that slowly descends into The Shining.",
    )
    parser.add_argument(
        "--mode",
        choices=("cinematic", "classic", "typewriter"),
        default="cinematic",
        help="Presentation style (default: cinematic).",
    )
    parser.add_argument(
        "--phrase",
        default=DEFAULT_PHRASE,
        help="Phrase to repeat during the breakdown.",
    )
    parser.add_argument(
        "--log",
        type=Path,
        default=script_dir / "log-trim.log",
        help="Path to the compiler log file (defaults to log-trim.log beside script).",
    )
    parser.add_argument(
        "--speed",
        type=float,
        default=1.0,
        help="Playback speed multiplier (>1 faster, <1 slower; default: 1.0).",
    )
    parser.add_argument(
        "--lines",
        type=int,
        default=None,
        help="Stop after N breakdown lines (useful for demos/recordings).",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducible output.",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="Disable ANSI colors.",
    )
    parser.add_argument(
        "--no-trap",
        action="store_true",
        help="Exit immediately on the first Ctrl+C without the easter egg.",
    )
    parser.add_argument(
        "--bell",
        action="store_true",
        help="Emit occasional terminal bell sounds on errors/carriage returns.",
    )

    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.speed <= 0:
        parser.error("--speed must be a positive number.")
    if args.lines is not None and args.lines < 0:
        parser.error("--lines must be >= 0.")

    is_tty = sys.stdout.isatty()
    no_color_env = "NO_COLOR" in os.environ
    use_color = (not args.no_color) and (not no_color_env) and is_tty

    return Config(
        mode=args.mode,
        phrase=args.phrase,
        log_path=args.log,
        speed=args.speed,
        max_lines=args.lines,
        seed=args.seed,
        use_color=use_color,
        trap_sigint=(not args.no_trap) and is_tty,
        bell=args.bell,
    )


def main(argv: Iterable[str] | None = None) -> int:
    cfg = parse_args(argv)
    rng = random.Random(cfg.seed)
    trapped_once = False

    def run_phase(phase_fn) -> bool:
        """Run a phase with optional single-use Ctrl+C easter egg. Returns True if aborted."""
        nonlocal trapped_once
        while True:
            try:
                phase_fn()
                return False
            except KeyboardInterrupt:
                if not cfg.trap_sigint or trapped_once:
                    sys.stdout.write(f"{Ansi.RESET}\n")
                    sys.stdout.flush()
                    return True
                trapped_once = True
                msg = rng.choice(TRAP_MESSAGES)
                sys.stdout.write(f"\n{paint(msg, Ansi.RED + Ansi.BOLD, cfg.use_color)}\n\n")
                sys.stdout.flush()
                try:
                    time.sleep(0.9)
                except KeyboardInterrupt:
                    sys.stdout.write(f"{Ansi.RESET}\n")
                    sys.stdout.flush()
                    return True

    if cfg.mode in ("cinematic", "classic"):
        if run_phase(lambda: play_build_log(cfg, rng)):
            return 130

    if cfg.mode == "classic":
        if run_phase(lambda: run_classic_loop(cfg, rng)):
            return 130
    else:
        if run_phase(lambda: run_cinematic_loop(cfg, rng)):
            return 130

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

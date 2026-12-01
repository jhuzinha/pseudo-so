"""Generates a reproducible stress test (fixed seed) for the pseudo-OS."""
import random
import sys
from pathlib import Path

SEED = 42
PROCESS_COUNT = 60
DISK_BLOCKS = 30
FILE_OPERATION_COUNT = 40


def build_process_line(rng):
    is_real_time = rng.random() < 0.2
    start_time = rng.randint(0, 40)
    priority = 0 if is_real_time else rng.randint(1, 4)
    cpu_time = rng.randint(1, 8)
    max_frames = rng.randint(1, 8 if is_real_time else 12)
    printers = rng.choice([0, 0, 1, 2])
    scanners = rng.choice([0, 0, 1])
    modems = rng.choice([0, 0, 1])
    drives = rng.choice([0, 0, 1, 2])
    fields = [start_time, priority, cpu_time, max_frames, printers, scanners, modems, drives]
    return ", ".join(str(value) for value in fields)


def build_reference_line(rng):
    length = rng.randint(1, 20)
    return ",".join(str(rng.randint(0, 9)) for _ in range(length))


def build_files_content(rng):
    lines = [str(DISK_BLOCKS), "2", "P, 4, 3", "Q, 12, 2"]
    file_names = [chr(code) for code in range(ord("A"), ord("L"))]
    for _ in range(FILE_OPERATION_COUNT):
        pid = rng.randint(0, PROCESS_COUNT + 2)
        name = rng.choice(file_names + ["P", "Q"])
        if rng.random() < 0.6:
            lines.append(f"{pid}, 0, {name}, {rng.randint(1, 6)}")
        else:
            lines.append(f"{pid}, 1, {name}")
    return "\n".join(lines) + "\n"


def main(output_dir):
    rng = random.Random(SEED)
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    processes = [build_process_line(rng) for _ in range(PROCESS_COUNT)]
    references = [build_reference_line(rng) for _ in range(PROCESS_COUNT)]
    (output / "processes.txt").write_text("\n".join(processes) + "\n")
    (output / "string.txt").write_text("\n".join(references) + "\n")
    (output / "files.txt").write_text(build_files_content(rng))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "teste_estresse")

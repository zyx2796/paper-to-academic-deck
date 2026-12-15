#!/usr/bin/env python3
"""No-shell entry point: same three stages as run.sh, driven by python itself.

Why this exists: the execution image is a slim Python image, which ships `sh`
but not `bash`.  A skill that can only be started by `bash run.sh` is a skill
that may not start at all.  This file needs nothing but the interpreter that is
already running it.

    python3 /skills/weekly-skill/main.py [input_dir] [output_dir] [work_dir]

Defaults are the execution contract: /input, /app/output, /app/work.
Exit code 0 whenever output/result.json exists.
"""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(HERE, "resources")


def main(argv):
    input_dir = argv[1] if len(argv) > 1 else "/input"
    out_dir = argv[2] if len(argv) > 2 else "/app/output"
    work_dir = argv[3] if len(argv) > 3 else "/app/work"
    # absolute before anything changes directory: the stages run with cwd=HERE,
    # and a relative output path would then land inside the skill directory
    input_dir = os.path.abspath(input_dir)
    out_dir = os.path.abspath(out_dir)
    work_dir = os.path.abspath(work_dir)
    stage = os.path.join(work_dir, "stage")

    for path in (out_dir, work_dir):
        try:
            os.makedirs(path, exist_ok=True)
        except OSError as error:
            sys.stderr.write("main.py: cannot create %s: %s\n" % (path, error))
            return 3
    # stage is rebuilt every run: a stale stage file would be merged as if it
    # had just been produced
    for name in sorted(os.listdir(stage)) if os.path.isdir(stage) else []:
        full = os.path.join(stage, name)
        try:
            os.remove(full)
        except OSError:
            pass

    steps = [
        ("[1/3] baseline", "floor.py", ["--input", input_dir, "--out", out_dir,
                                       "--work", work_dir], 150),
        ("[2/3] engine", "compile.py", ["--input", input_dir, "--out", stage,
                                        "--work", work_dir], 600),
        ("[3/3] merge", "merge.py", ["--input", input_dir, "--out", out_dir,
                                     "--stage", stage, "--work", work_dir], 150),
    ]
    for label, script, args, budget in steps:
        print(label, flush=True)
        try:
            subprocess.run([sys.executable, os.path.join(RES, script)] + args,
                           cwd=HERE, timeout=budget)
        except Exception as error:  # a dead stage is reported, not fatal
            sys.stderr.write("main.py: %s failed: %s\n" % (script, error))

    result = os.path.join(out_dir, "result.json")
    if os.path.isfile(result):
        print("result:", result, flush=True)
        return 0
    sys.stderr.write("main.py: no result.json produced\n")
    return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv))

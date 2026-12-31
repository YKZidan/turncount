#!/usr/bin/env bash
# check-150.sh : one setting of the spiral fitter of the Vesuvius Challenge, tried at two values.
#
#   bash check-150.sh            works in the folder check-150 in your home folder
#   bash check-150.sh FOLDER     works in another folder
#
# It fits a spiral to one part of a Herculaneum scroll (PHercParis4, slices 16800 to 17200), twice.
# The only difference is the setting loss_weight_dense_spacing: 12, which is the default, and 150.
# Then it asks both fits how many turns lie between points whose turns people have counted by hand.
#
# The fitter is villa's own, unchanged: https://github.com/ScrollPrize/villa, folder spiral-fitting.
# The scripts that get the data, start a fit and score it are those of
# https://github.com/YKZidan/turncount, folder eval/fit, unchanged. Both at a fixed version, below.
#
# TWO STAND-INS, said openly. villa's fitter loads two packages that a fit of this kind never uses:
#   vc_object_store   villa's database for its inputs. Here the inputs come from plain files, so
#                     nothing is read from a database. Building it would need more tools on a Mac.
#   wandb             sends the progress of a fit to a web service. It is off here anyway.
# This script puts two tiny packages of the same names in their place. They can do nothing but be
# loaded. If the fitter did ask them for anything, the run would stop with an error message.
#
# For Macs with Apple chips (macOS 14 or newer) and for Linux.

set -eu
set -o pipefail

VILLA=9ee16ebed686ee367225fb700c64758f603a9459            # villa's main on 31 December 2026
TURNCOUNT=653992b973cd5680cb9c6f6489395e1ad5535e0c
PYTHON=3.14.6
TORCH=2.12.1
UV=0.11.32                                                # installs Python and its packages
CMAKE_JOBS=2

say() { printf '%s\n' "$*"; }
stop() { printf '\nSTOPPED: %s\n' "$*" >&2; exit 1; }
step() { printf '\n[%s] %s\n' "$(date +%H:%M)" "$*"; }

# Runs a command with its output in a file. Shows the end of the file if it fails.
quietly() {
  local file=$1; shift
  if ! "$@" > "$file" 2>&1; then
    tail -n 15 "$file" >&2
    return 1
  fi
}

check_computer() {
  if [ "$system" = Darwin ]; then
    if [ "$machine" != arm64 ]; then
      if [ "$(sysctl -n hw.optional.arm64 2>/dev/null || echo 0)" = 1 ]; then
        stop "This Terminal runs in Intel mode (Rosetta). Start it like this instead:
  arch -arm64 /bin/bash \"$0\""
      fi
      stop "This needs a Mac with an Apple chip. torch $TORCH is not made for Intel Macs."
    fi
    local release
    release=$(sw_vers -productVersion | cut -d. -f1)
    [ "$release" -ge 14 ] || stop "This needs macOS 14 or newer. This Mac has macOS $release."
    if ! xcode-select -p > /dev/null 2>&1; then
      stop "Apple's command line tools are missing (git and a compiler, about 1 to 3 GB). Install them with
  xcode-select --install
Click Install in the window that opens, wait until it is done, and start this script again."
    fi
    if ! quiet=$(git --version 2>&1) || ! quiet=$(c++ --version 2>&1); then
      stop "Apple's command line tools are there but do not work:
$quiet
If it speaks of a licence, run:  sudo xcodebuild -license accept
Otherwise install them again:    xcode-select --install"
    fi
  elif [ "$system" = Linux ]; then
    for tool in git c++ make curl tar; do
      command -v "$tool" > /dev/null || stop "The program $tool is missing. On Ubuntu or Debian:
  sudo apt install git g++ make curl"
    done
  else
    stop "This runs on macOS and Linux only, not on $system."
  fi
}

# Two fits run side by side. Both get the same number of threads.
count_threads() {
  local fast
  if [ "$system" = Darwin ]; then       # only the fast cores: a slow one would hold up the others
    fast=$(sysctl -n hw.perflevel0.logicalcpu 2>/dev/null || sysctl -n hw.ncpu)
  else
    fast=$(getconf _NPROCESSORS_ONLN)
  fi
  threads=$((fast / 2))
  if [ "$threads" -lt 1 ]; then threads=1; fi
  if [ "$threads" -gt 4 ]; then threads=4; fi
}

introduce() {
  local free
  free=$(df -Pk "$work" | awk 'NR == 2 { printf "%d", $4 / 1000000 }')
  cat <<TEXT
This tries one setting of a program that unrolls a scroll by computer, at its usual value 12 and at 150.

What it will do, all inside $work
  1. get Python $PYTHON with 41 add-on packages, torch among them      0.3 GB on a Mac
  2. get the fitter (villa) and the scripts around it (turncount)     25 MB
  3. build three small parts of the fitter                            about a minute
  4. get the public scan data of one part of a scroll                 2 GB
  5. fit that part twice, side by side, with $threads threads each
  6. count what is right, and write result.txt and before-after.png

Room needed: about 3 GB. Free here: $free GB. Memory: about 6 GB.
Time: the two fits took 82 minutes on the Linux computer where this was tested (4 cores, very busy
with other work); single fits of this size took 36 to 54 minutes there before. The rest takes 5 to 10
minutes. Not timed on a Mac. It says how long is left.
You can stop it with Ctrl-C and start it again with the same command. Finished parts are kept; a fit
that was cut off starts again from its beginning. Keep the computer plugged in and the lid open.
No admin rights, nothing outside that folder. To remove it all, delete the folder.
TEXT
  if [ "$free" -lt 3 ] && [ ! -e "$work/inputs-ready" ]; then
    say "WARNING: there may be too little free room."
  fi
}

fetch_uv() {
  local name sum got
  case "$system-$machine" in
    Darwin-arm64) name=aarch64-apple-darwin
      sum=ed336d0ba49db8ef89b2b41fffa372ce63bd032f22a56f001c265891aec32829 ;;
    Linux-x86_64) name=x86_64-unknown-linux-gnu
      sum=aab924fd522efd06f1c5f3b93a243864fc453132c94b2dc49f1371b528a4b967 ;;
    Linux-aarch64) name=aarch64-unknown-linux-gnu
      sum=4d4fa08d95b06642e5800df6a22bd71455f23f988269e18da2847971d8c0bf31 ;;
    *) stop "There is no ready-made uv for $system on $machine" ;;
  esac
  mkdir -p tools
  curl -fsSL --retry 3 -o tools/uv.tar.gz \
    "https://github.com/astral-sh/uv/releases/download/$UV/uv-$name.tar.gz" \
    || stop "uv could not be downloaded from github.com. Check the connection and start again."
  if command -v shasum > /dev/null; then
    got=$(shasum -a 256 tools/uv.tar.gz)
  else
    got=$(sha256sum tools/uv.tar.gz)
  fi
  [ "${got%% *}" = "$sum" ] || stop "The download of uv is damaged. Start again."
  tar -xzf tools/uv.tar.gz -C tools
  uv=$work/tools/uv-$name/uv
}

make_environment() {
  if [ -e env/ready ]; then return; fi
  step "1 of 6: Python and its packages"
  if [ -x env/bin/python ]; then :
  elif command -v uv > /dev/null && uv=$(command -v uv) \
      && quietly log/python.txt "$uv" venv --clear --python "$PYTHON" env 2> /dev/null; then
    say "  with the uv that is on this computer"
  else
    fetch_uv
    quietly log/python.txt "$uv" venv --clear --python "$PYTHON" env \
      || stop "Python could not be installed. See $work/log/python.txt"
  fi
  if [ -z "$uv" ]; then uv=$(command -v uv || true); fi
  if [ -z "$uv" ]; then fetch_uv; fi
  write_package_list
  quietly log/packages.txt "$uv" pip install --python env/bin/python --no-deps \
    --only-binary :all: --index-url https://pypi.org/simple -r scripts/packages.txt \
    || stop "The packages could not be installed. See $work/log/packages.txt"
  install_torch
  write_stand_ins
  env/bin/python -c 'import torch, scipy, zarr, kornia, pyro, rustworkx, trimesh, matplotlib' \
    || stop "The packages do not load. Delete $work/env and start again."
  : > env/ready
}

install_torch() {
  if [ "$system" = Linux ]; then        # the small build without graphics card
    if quietly log/torch.txt "$uv" pip install --python env/bin/python --no-deps \
        --only-binary :all: --index-url https://download.pytorch.org/whl/cpu "torch==$TORCH" \
        2> /dev/null; then
      return
    fi
    say "  download.pytorch.org does not answer. Taking torch from pypi.org instead: 3 GB more to"
    say "  download, 5 GB more on disk."
    quietly log/torch.txt "$uv" pip install --python env/bin/python \
      --index-url https://pypi.org/simple "torch==$TORCH" \
      || stop "torch could not be installed. See $work/log/torch.txt"
    return
  fi
  quietly log/torch.txt "$uv" pip install --python env/bin/python --no-deps \
    --only-binary :all: --index-url https://pypi.org/simple "torch==$TORCH" \
    || stop "torch could not be installed. See $work/log/torch.txt"
}

# One version of a public repository, only the folders that are needed.
get_code() {
  local folder=$1 url=$2 commit=$3; shift 3
  if [ "$(git -C "$folder" rev-parse -q --verify HEAD 2> /dev/null || true)" = "$commit" ] \
      && git -C "$folder" diff --quiet HEAD 2> /dev/null; then
    return
  fi
  if [ ! -d "$folder/.git" ]; then
    git init -q "$folder"
    git -C "$folder" remote add origin "$url"
  fi
  git -C "$folder" sparse-checkout set "$@"
  git -C "$folder" fetch -q --depth 1 --filter=blob:none origin "$commit"
  git -C "$folder" checkout -q --force "$commit"
}

get_programs() {
  step "2 of 6: the fitter (villa) and the scripts around it (turncount)"
  quietly log/villa.txt get_code villa https://github.com/ScrollPrize/villa "$VILLA" \
    spiral-fitting vc_object_store/include vc_object_store/src \
    || stop "villa could not be fetched from github.com. Check the connection and start again."
  quietly log/turncount.txt get_code turncount https://github.com/YKZidan/turncount "$TURNCOUNT" \
    eval src || stop "turncount could not be fetched from github.com. Check the connection and start again."
  [ "$(git -C villa rev-parse HEAD)" = "$VILLA" ] || stop "villa is not at the wanted version"
  [ "$(git -C turncount rev-parse HEAD)" = "$TURNCOUNT" ] || stop "turncount is not at the wanted version"
}

# villa's own build file for its small compiled package vc_spiral.
build_parts() {
  if [ -e parts/ready ]; then return; fi
  step "3 of 6: building three small parts of the fitter, about a minute"
  quietly log/build.txt env/bin/cmake -S villa/spiral-fitting/cpp -B build \
      -G "Unix Makefiles" -DCMAKE_BUILD_TYPE=Release \
      "-DPython_EXECUTABLE=$work/env/bin/python" \
    && quietly log/build2.txt env/bin/cmake --build build -j "$CMAKE_JOBS" \
    || stop "The build failed. See $work/log/build.txt and $work/log/build2.txt"
  mkdir -p parts/vc_spiral
  cp villa/spiral-fitting/vc_spiral/__init__.py build/vc_spiral/*.so parts/vc_spiral/
  PYTHONPATH=parts env/bin/python -c \
    'import torch, vc_spiral.spiral_sampling, vc_spiral.track_crossings, vc_spiral.track_store' \
    || stop "The built parts do not load. Delete $work/build and $work/parts and start again."
  : > parts/ready
}

get_data() {
  if [ -e inputs-ready ]; then return; fi
  step "4 of 6: the public data, 2 GB. Some parts take minutes without a sign of life"
  local try
  for try in 1 2 3; do
    if env/bin/python turncount/eval/fit/prepare.py --work . --slab 16800 --rays --constraints; then
      : > inputs-ready
      return
    fi
    say "  The download broke off. Trying again in 20 seconds; what is there is kept."
    sleep 20
  done
  stop "The data could not be downloaded. Check the connection and start again."
}

write_stand_ins() {
  mkdir -p stand-ins/vc_object_store stand-ins/wandb
  cat > stand-ins/vc_object_store/__init__.py <<'PY'
"""Stand-in for villa's database package, which this check does not use. See check-150.sh."""


def __getattr__(name):
    raise AttributeError(f"The stand-in for vc_object_store was asked for {name}")
PY
  cat > stand-ins/vc_object_store/selected.py <<'PY'
"""Stand-in. The fitter's code names these two classes when it is loaded. No object is ever made."""


class SelectedObject:
    def __init__(self, *_, **__):
        raise RuntimeError("The stand-in for vc_object_store was used")


class SelectedRecord(SelectedObject):
    pass
PY
  cat > stand-ins/wandb/__init__.py <<'PY'
"""Stand-in for a package that sends progress to a web service. `run` None means: switched off."""
run = None


def __getattr__(name):
    raise AttributeError(f"The stand-in for wandb was asked for {name}")
PY
}

write_package_list() {
  cat > scripts/packages.txt <<'LIST'
certifi==2026.11.20
cmake==4.5.2
contourpy==1.4.0
cycler==0.12.1
donfig==0.8.1.post1
einops==0.8.2
filelock==4.7.0
fonttools==4.69.1
fsspec==2026.9.0
google-crc32c==1.9.1
jinja2==3.1.6
kiwisolver==1.5.1
kornia==0.9.2
kornia-rs==0.2.1
markupsafe==3.0.4
matplotlib==3.11.2
mpmath==1.3.0
msgspec==0.23.0
nanobind==3.1.0
networkx==3.7
numcodecs==0.18.0
numpy==2.5.5
opt-einsum==3.4.0
packaging==26.4
pillow==13.0.0
pyparsing==3.3.4
pyro-api==0.1.2
pyro-ppl==1.9.3
python-dateutil==2.9.0.post0
pyyaml==6.0.5
rustworkx==0.18.1
scipy==1.18.1
setuptools==81.0.0
six==1.17.0
sympy==1.14.0
tqdm==4.70.2
trimesh==5.2.6
typing-extensions==4.16.0
urllib3==2.8.1
zarr==3.5.0
LIST
}

write_scripts() {
  cat > scripts/fits.py <<'PY'
"""Makes the two fits side by side and says every minute how far they are. Called by check-150.sh."""
import re
import subprocess
import sys
import time
from pathlib import Path

work, threads = Path.cwd(), sys.argv[1]
STEPS = 2000
FIRST_LOSS = 4059.5         # of the first step, on the Linux computer where this was tested


def settings_file(weight):
    """turncount's settings of short fits, with one line more: the weight."""
    text = (work / "turncount/eval/fit/settings.toml").read_text()
    path = work / f"settings-{weight}.toml"
    path.write_text(text.replace("[every_fit]\n",
                                 f"[every_fit]\nloss_weight_dense_spacing = {weight}.0\n", 1))
    return path


def fit(weight, out, *more):
    """Starts one fit. What it prints goes into a file."""
    log = open(work / f"log/{out}.txt", "w")
    return subprocess.Popen(
        [sys.executable, "-W", "ignore", work / "turncount/eval/fit/fit.py", "--work", work,
         "--villa", work / "villa", "--slab", "16800", "--store",
         work / "fit/public/winding_inference", "--settings", settings_file(weight),
         "--out", work / out, "--seed", "1", "--threads", threads, *more],
        stdout=log, stderr=subprocess.STDOUT)


def give_up(out):
    print("\n".join((work / f"log/{out}.txt").read_text().splitlines()[-15:]), file=sys.stderr)
    sys.exit(f"\nSTOPPED: a fit ended with an error. See {work}/log/{out}.txt")


def progress(out):
    """About how many steps are done, and minutes left.

    A fit reports only every 100 steps, with its speed. In between, the time since then counts.
    """
    log = work / f"log/{out}.txt"
    reports = re.findall(r"^step (\d+): .* ([\d.]+) s per step", log.read_text(), re.M)
    if not reports:
        return 0, None
    last, seconds = int(reports[-1][0]) + 1, float(reports[-1][1])
    since = time.time() - (work / out / "loss.csv").stat().st_mtime
    done = min(STEPS, last + int(min(99, since / seconds)))
    if len(reports) == 1:       # the first step is slower than the rest
        return done, None
    return done, (STEPS - done) * seconds / 60


def try_out():
    """Five steps, to see whether everything works. This also finds, once, where tracks cross."""
    if (work / "try-ready").exists():
        return
    print("  first five steps, to see whether everything works ...", flush=True)
    (work / "fit/z16800/crossings.npz").unlink(missing_ok=True)     # could be cut off
    if fit(12, "try", "--stop", "5").wait():
        give_up("try")
    loss = float((work / "try/loss.csv").read_text().splitlines()[1].split(",")[1])
    print(f"  it works. Loss of the first step {loss:.1f}; {FIRST_LOSS} where this was tested")
    if abs(loss / FIRST_LOSS - 1) > 0.1:
        print("  NOTE: that is more than 10 % apart. Be careful with the result.")
    (work / "try-ready").touch()


def both():
    fits = {12: "fit-12", 150: "fit-150"}
    todo = {weight: out for weight, out in fits.items() if not (work / out / "model.pt").exists()}
    for out in todo.values():
        (work / out / "loss.csv").unlink(missing_ok=True)           # of a fit that was cut off
    running = {weight: fit(weight, out) for weight, out in todo.items()}
    begin = last = time.time()
    try:
        while any(run.poll() is None for run in running.values()):
            for weight, run in running.items():
                if run.poll():
                    give_up(fits[weight])
            time.sleep(1)
            if time.time() - last < 60:
                continue
            last = time.time()
            words, left = [], []
            for weight, out in fits.items():
                done, minutes = progress(out) if weight in todo else (STEPS, 0)
                words.append(f"weight {weight}: {done} of {STEPS} steps")
                left.append(minutes)
            rest = ("time left is known after 100 steps" if None in left
                    else f"about {max(left):.0f} minutes left")
            print(f"  [{time.strftime('%H:%M')}] {', '.join(words)}, {rest}", flush=True)
        for weight, run in running.items():
            if run.wait() or not (work / fits[weight] / "model.pt").exists():
                give_up(fits[weight])
    finally:
        for run in running.values():
            if run.poll() is None:
                run.terminate()
    if todo:
        print(f"  both are done, after {(time.time() - begin) / 60:.0f} minutes")


try:
    try_out()
    both()
except KeyboardInterrupt:
    sys.exit(130)
PY

  cat > scripts/result.py <<'PY'
"""Scores both fits, and writes result.txt and before-after.png. Called by check-150.sh."""
import contextlib
import json
import platform
import subprocess
import sys
from pathlib import Path

work = Path.cwd()
sys.path.insert(0, str(work / "turncount/eval/fit"))
from slab import Line, Slab, use_villa          # noqa: E402

use_villa(work / "villa", int(sys.argv[1]))
import matplotlib                               # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt                 # noqa: E402
import numpy as np                              # noqa: E402
import score                                    # noqa: E402
import torch                                    # noqa: E402
import urllib3                                  # noqa: E402
from scipy.interpolate import UnivariateSpline  # noqa: E402

BUCKET = "https://vesuvius-challenge-open-data.s3.amazonaws.com/"
SCAN = "PHercParis4/volumes/20260411134726-2.400um-0.2m-78keV-masked.zarr/2"
CHUNK = 128
HALF = 42                   # voxels shown on each side of the row
WEIGHTS = (12, 150)


def scan_values(points):
    """The public scan between its voxels, at positions zyx."""
    low = np.floor(points).astype(int)
    part = points - low
    values = np.zeros(points.shape[:-1])
    chunks = {}
    connection = urllib3.PoolManager(retries=urllib3.Retry(6, backoff_factor=0.5))
    for corner in np.ndindex(2, 2, 2):
        place = low + corner
        share = np.where(corner, part, 1 - part).prod(-1)
        for key in map(tuple, np.unique(place.reshape(-1, 3) // CHUNK, axis=0)):
            if key not in chunks:
                answer = connection.request("GET", f"{BUCKET}{SCAN}/{key[0]}/{key[1]}/{key[2]}")
                if answer.status not in (200, 404):
                    raise OSError(f"The scan cannot be read: HTTP {answer.status}")
                raw = answer.data if answer.status == 200 else bytes(CHUNK**3)
                chunks[key] = np.frombuffer(raw, np.uint8).reshape(CHUNK, CHUNK, CHUNK)
            here = (place // CHUNK == key).all(-1)
            values[here] += share[here] * chunks[key][tuple((place[here] % CHUNK).T)]
    return values


def strip_along(row):
    """A narrow strip of the scan along a row of marked points, and where the points lie in it."""
    step = np.linalg.norm(np.diff(row, axis=0), axis=1)
    along = np.r_[0, np.cumsum(step)]
    ticks = np.arange(0, along[-1] + 1)
    path = np.stack([UnivariateSpline(along, row[:, k], k=3, s=6 * len(row))(ticks)
                     for k in range(3)], 1)
    more = np.arange(1, 31)[:, None]
    path = np.concatenate([path[:1] + (path[:1] - path[5:6]) / 5 * more[::-1], path,
                           path[-1:] + (path[-1:] - path[-6:-5]) / 5 * more])
    way = np.gradient(path, axis=0)
    aside = np.stack([0 * way[:, 0], -way[:, 2], way[:, 1]], 1)
    aside /= np.linalg.norm(aside, axis=1)[:, None]
    grid = path + np.arange(-HALF, HALF + 1)[:, None, None] * aside
    column = ((row[:, None] - path) ** 2).sum(-1).argmin(1)
    return grid, column, ((row - path[column]) * aside[column]).sum(1)


def draw(image, column, height, turn, first, errors, grids):
    ink, pale = "#1f2328", "#59636e"
    colours = {12: "#8b949e", 150: "#2a78d6"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10.5})
    figure, axes = plt.subplots(3, 1, figsize=(13, 5.6), facecolor="white",
                                gridspec_kw={"height_ratios": [1, 1, 1.25], "hspace": 0.5})
    low, high = np.percentile(image, [2, 99.5])
    wide = image.shape[1]
    for axis, weight in zip(axes, WEIGHTS):
        axis.imshow(np.clip((image - low) / (high - low), 0, 1), cmap="gray", aspect="auto",
                    extent=(0, wide, HALF + 0.5, -HALF - 0.5))
        lines = grids[weight] - first[weight]
        axis.contour(np.arange(wide) + 0.5, np.arange(-HALF, HALF + 1), lines,
                     levels=np.arange(np.floor(lines.min()), np.ceil(lines.max()) + 1),
                     colors="#ff9d3b", linewidths=1.1, linestyles="solid")
        right = np.abs(errors[weight]) < 0.5
        axis.scatter(column[right], height[right], s=30, c="#3fb950", edgecolors="white",
                     linewidths=0.8, zorder=5)
        axis.scatter(column[~right], height[~right], s=34, c="#f85149", marker="X",
                     edgecolors="white", linewidths=0.8, zorder=5)
        axis.set(xlim=(0, wide), ylim=(HALF, -HALF), xticks=[], yticks=[])
        axis.spines[:].set_visible(False)
        axis.set_title(f"weight {weight}: {right.sum() - 1} of {len(right) - 1} hand-placed points "
                       "have the right count from the first one", loc="left", color=ink,
                       fontsize=11, pad=6)
    axis, number = axes[2], turn - turn.min() + 1
    axis.axhspan(-0.5, 0.5, color="#dafbe1", lw=0)
    axis.axhline(0, color="#d1d9e0", lw=1)
    for weight in WEIGHTS:
        axis.plot(number, errors[weight], color=colours[weight], lw=2, marker="o", ms=4,
                  label=f"weight {weight}")
    axis.legend(frameon=False, loc="center left", bbox_to_anchor=(1, 0.5), labelcolor=ink)
    axis.set_xlabel("turn, as people counted it from the inside of this row", color=pale)
    axis.set_title("Turns the fit counts too many (above) or too few (below); inside the green band "
                   "the count is right", loc="left", color=ink, fontsize=11, pad=6)
    axis.tick_params(colors=pale, length=0)
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.spines["bottom"].set_color("#d1d9e0")
    axis.grid(axis="y", color="#eaeef2")
    axis.set_axisbelow(True)
    figure.savefig(work / "before-after.png", dpi=130, bbox_inches="tight", facecolor="white")


def verdict(what, old, new, small, unit):
    if new - old >= small:
        return f"  {what}: BETTER with 150, by {new - old:.{unit}f}."
    if old - new >= small:
        return f"  {what}: WORSE with 150, by {old - new:.{unit}f}."
    return f"  {what}: no clear difference ({new - old:+.{unit}f})."


def git(folder, *words):
    return subprocess.run(["git", "-C", folder, *words], capture_output=True, text=True)


def main():
    slab = Slab(work, 16800)
    truth = score.read_truth(slab, None, "relative_windings.json")
    labels = truth["labels"]
    longest = max(range(len(labels)), key=lambda i: len(labels[i].turn))
    order = np.argsort(labels[longest].turn, kind="stable")
    row = labels[longest].position[order].astype(float)
    turn = labels[longest].turn[order]
    grid, column, height = strip_along(row)
    lines = [Line("strip", part.astype(np.float32), np.zeros(len(part))) for part in grid]
    numbers, errors, first, grids, runs = {}, {}, {}, {}, {}
    for weight in WEIGHTS:
        folder = work / f"fit-{weight}"
        runs[weight] = json.loads((folder / "run.json").read_text())
        with contextlib.redirect_stdout(None):
            windings = score.windings_in_fit(folder, truth | {"strip": lines})
        strip = np.stack(windings.pop("strip"))
        measured = score.measure(truth, windings)
        found = windings["labels"][longest][order]
        errors[weight] = found - found[0] - (turn - turn[0])
        first[weight] = found[0]
        # the turns of a strip are known up to whole numbers, so they are laid onto the first point
        strip -= np.round(strip[:, :1] - np.unwrap(strip[:, :1], axis=0, period=1))
        place = int(np.clip(np.rint(height[0]), -HALF, HALF)) + HALF
        grids[weight] = strip - np.round(strip[place, column[0]] - found[0])
        fibers = measured["fibers"]
        numbers[weight] = (100 * measured["group mean"].right.mean(),
                           int((np.abs(errors[weight]) < 0.5).sum()) - 1,
                           100 * fibers.right.sum() / fibers.counted.sum())

    settings = [dict(runs[weight]["settings"]) for weight in WEIGHTS]
    differ = [f"{key}: {settings[0].get(key)} and {settings[1].get(key)}"
              for key in sorted(settings[0].keys() | settings[1].keys())
              if settings[0].get(key) != settings[1].get(key)]
    unchanged = all(git(folder, "diff", "--quiet", "HEAD").returncode == 0
                    for folder in ("villa", "turncount"))
    old, new = numbers[12], numbers[150]
    points = len(turn) - 1
    system = f"macOS {platform.mac_ver()[0]}" if sys.platform == "darwin" else platform.system()
    text = f"""RESULT

One part of a Herculaneum scroll was fitted twice. Only one setting was different.

                                                      weight 12   weight 150
  pairs of turns counted right (average of {len(labels):2d} rows)   {old[0]:7.1f} %    {new[0]:7.1f} %
  longest row: points with the right count          {old[1]:4d} of {points}   {new[1]:4d} of {points}
  the price: fiber points that stay on one turn     {old[2]:7.1f} %    {new[2]:7.1f} %

{verdict("Pairs of turns", old[0], new[0], 3, 1)}
{verdict("Longest row", old[1], new[1], 2, 0)}
{verdict("Fibers", old[2], new[2], 1, 1)}

What the lines mean
  Pairs: people have marked points on neighbouring turns, in rows, and numbered them. For two points
  of a row the fit says how many turns lie between them. Right means less than half a turn off.
  Longest row: of its points after the first, how many have the right number of turns from the first.
  Fibers: a papyrus fiber stays on one turn. This is the share of points of hand-traced fibers less
  than half a turn away from the middle of their fiber.
  None of these marks went into the fits. They are only used here, to check them.

What was run
  fitter     villa, spiral-fitting, commit {runs[150]["villa"]}
  scripts    turncount, eval/fit, commit {git("turncount", "rev-parse", "HEAD").stdout.strip()}
  code       {"both as published, no file changed" if unchanged else "WARNING: a file of one of them was changed"}
  Python     {platform.python_version()}, torch {torch.__version__}, numpy {np.__version__}
  computer   {system} {platform.machine()}, {runs[150]["threads"]} threads per fit
  fits       {runs[150]["steps_done"]} steps each, seed 1, {runs[12]["minutes"]:.0f} and {runs[150]["minutes"]:.0f} minutes, side by side
  different  {"; ".join(differ)}
  stand-ins  vc_object_store and wandb were replaced by empty packages; a fit like this uses neither

Data (public, from {BUCKET})
  scroll     PHercParis4, scan 20260411134726, slices 16800 to 17200 (voxels of 9.6 um)
  dataset    PHercParis4/representations/spiral/20260411134726-spiral-dataset-20261019084150
  into fits  surface tracks, sheet normals, the published winding inference, axis, outer shell
  to check   relative_windings.json ({len(labels)} rows here) and eval_fibers

Keep in mind
  These are short fits of one small part with one seed: 2,000 steps, where villa's full fits have
  30,000. They show what the setting does here, not how well a whole scroll is unrolled.
  There are only {len(labels)} rows of marked points in this part, so one row weighs much in the average.
  Another computer does not give exactly the same numbers. Each step looks at points drawn at random,
  and the drawing differs between macOS and Linux.
  For comparison: the same check on the Linux computer where it was tested gave, for 12 and 150,
  28.1 and 78.9 % of pairs, 2 and 34 of 43 points of the longest row, 82.2 and 82.7 % of fiber points.
"""
    (work / "result.txt").write_text(text)
    print("\n" + text)
    try:
        draw(scan_values(grid), column, height, turn, first, errors, grids)
        print(f"The picture is {work}/before-after.png")
    except (OSError, urllib3.exceptions.HTTPError) as error:
        sys.exit(f"The numbers are complete, but the picture is missing: {error}. Start again for it.")
    print(f"This text is in {work}/result.txt")


main()
PY
}

main() {
  system=$(uname -s)
  machine=$(uname -m)
  uv=""
  check_computer
  count_threads
  mkdir -p "${1:-$HOME/check-150}"
  work=$(cd "${1:-$HOME/check-150}" && pwd)
  introduce
  if [ ! -e "$work/scripts" ]; then
    say ""
    say "It starts in 10 seconds. Ctrl-C stops it."
    sleep 10
  fi
  cd "$work"
  if ! mkdir running 2> /dev/null; then
    if kill -0 "$(cat running/number 2> /dev/null || echo 0)" 2> /dev/null \
        && [ "$(cat running/number 2> /dev/null || echo 0)" != 0 ]; then
      stop "This check is running already in this folder."
    fi
  fi
  echo $$ > running/number
  trap 'rm -f "$work/running/number"' EXIT
  trap 'say ""; say "Stopped by you. Start the same command again to go on."; exit 130' INT
  mkdir -p log scripts
  if [ "$system" = Darwin ]; then       # no sleep while this runs
    caffeinate -i -w $$ &
  fi

  # Everything that the tools would keep elsewhere goes into the folder, too.
  export UV_CACHE_DIR=${UV_CACHE_DIR:-$work/downloads}
  export UV_PYTHON_INSTALL_DIR=${UV_PYTHON_INSTALL_DIR:-$work/python}
  export UV_NO_CONFIG=1 UV_PYTHON_PREFERENCE=only-managed UV_NO_PROGRESS=1
  export MPLCONFIGDIR=$work/env/matplotlib PYTHONNOUSERSITE=1
  export GIT_TERMINAL_PROMPT=0
  unset PYTHONPATH PYTHONHOME VIRTUAL_ENV CC CXX CFLAGS CXXFLAGS CPPFLAGS LDFLAGS || true

  make_environment
  if [ -z "${SSL_CERT_FILE:-}" ]; then
    SSL_CERT_FILE=$(env/bin/python -c 'import certifi; print(certifi.where())')
    export SSL_CERT_FILE
  fi
  get_programs
  build_parts
  write_scripts
  export PYTHONPATH=$work/parts:$work/stand-ins:$work/turncount/src
  export OMP_WAIT_POLICY=${OMP_WAIT_POLICY:-PASSIVE}   # idle threads sleep, which matters on a busy computer
  get_data
  step "5 of 6: the two fits, side by side"
  env/bin/python scripts/fits.py "$threads"
  step "6 of 6: counting"
  env/bin/python -W ignore scripts/result.py "$threads"
  if [ "$system" = Darwin ]; then open before-after.png || true; fi
}

main ${1+"$@"}

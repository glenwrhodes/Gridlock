<div align="center">

# Gridlock

**A traffic intersection sim: tune the lights and watch the queues.**

[![Download for Windows](https://img.shields.io/badge/Download-Windows%2010%2F11%20(64--bit)-2ea44f?style=for-the-badge&logo=windows)](https://github.com/glenwrhodes/Gridlock/releases/latest/download/Gridlock-windows.zip)

[![Build and release](https://github.com/glenwrhodes/Gridlock/actions/workflows/build.yml/badge.svg)](https://github.com/glenwrhodes/Gridlock/actions/workflows/build.yml)
[![Latest release](https://img.shields.io/github/v/release/glenwrhodes/Gridlock?label=release)](https://github.com/glenwrhodes/Gridlock/releases/latest)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Python%203.13%2B-blue)

![Gridlock at rush hour: the north-south green has just been lengthened, and the charts show north-south waits falling while east-west waits rise](docs/screenshot.png)

</div>

Gridlock is a top-down sim of one four-way intersection. Cars arrive at random on all four
approaches, keep a safe distance from the car ahead, brake for red lights and queue at the
stop line. You set the signal timings and the arrival rates, and the side panel measures what
your choices do: throughput and waits per direction, as numbers and as charts over time.

It comes with a rush-hour scenario (the north-south road three times busier than the
east-west one) and a sweep that tries every green split headless to find the one with the
lowest average wait.

## Download

**[Gridlock-windows.zip](https://github.com/glenwrhodes/Gridlock/releases/latest/download/Gridlock-windows.zip)**
(Windows 10 or 11, 64-bit; no Python needed). Unzip it and run `Gridlock.exe` in the
`Gridlock` folder.

The exe isn't code-signed, so Windows SmartScreen may say it "protected your PC". Click
**More info**, then **Run anyway**.

Every push to `main` is tested on a clean Windows machine and published as a new build, so
that link always gets the newest one.

## What you see

- **The intersection:** one lane each way, straight through only, right-hand traffic.
  Brake lights glow while a car is braking or stopped, and a three-lamp signal head stands
  beside each stop line.
- **Signal timing:** north-south green, then yellow and an all-red clearance, then the same
  for east-west. A changed timing starts at the next phase change, never in the middle of one.
- **Measured (last 2 minutes):** cars per minute, average and longest wait, and total cars
  for each approach (NB, SB, EB, WB), for north-south and east-west together, and for all.
- **Charts:** throughput and average wait over time, one line for north-south and one for
  east-west, with a dashed marker wherever a timing change took effect.
- **Debug view** (press **D**): a line from every car to whatever it is reacting to, coloured
  by how hard it is braking, a red "ghost" car where a red light acts as a stopped car at the
  stop line, and the queue on each approach, including cars waiting off screen.

## Controls

| Input | What it does |
| --- | --- |
| Click **-** / **+** | change a setting by one step |
| Mouse wheel over a row | change that setting |
| **Up** / **Down** | pick a setting |
| **Left** / **Right** (or **-** / **+**) | change it; hold **Shift** for 5 steps |
| **D** | debug view on or off |
| **Esc** | quit |

Settings: N-S green and E-W green (5 to 90 s), yellow (2 to 6 s), all red (0 to 5 s), and
arrivals for each approach (0 to 1500 cars per hour). Changed timings show in amber until
the next phase change; arrival rates apply at once.

## Command line

The download takes the same options: `Gridlock.exe --rush-hour`, and so on.

```
python main.py                      open the window
python main.py --rush-hour          north-south 900 cars/h per approach, east-west 300
python main.py --check              start up headless, draw a frame, exit 0 (no window)
python main.py --frames DIR         save frames as PNGs, with no window and no screen capture
    [--seconds N] [--fps F] [--seed S] [--debug]
python main.py --sweep OUT.png      find the best green split, print a table, save a chart
    [--rush-hour] [--seeds 5] [--total-green 80] [--step 2] [--warmup 600] [--measure 1200]
--change T:SETTING=VALUE            change a setting at sim time T (works in every mode)
```

`--change` can be repeated. The settings are `green_ns`, `green_ew`, `yellow`, `all_red`,
`rate_NB`, `rate_SB`, `rate_EB` and `rate_WB`. The same `--seed` always gives the same run, so
a scripted recording comes out identical every time.

### Record a video

The screenshot above is frame 540 of this run: rush hour, starting at 20/20 and switching to
the sweep's best split at 3 minutes.

```
python main.py --frames frames --seconds 600 --fps 1 --rush-hour --change 180:green_ns=58 --change 180:green_ew=22
```

Use `--fps 30` or `--fps 60` for a smooth video. Frames are drawn offscreen and saved
straight to PNG, so you can keep using the PC while it renders.

### Find the best green split

```
python main.py --sweep sweep.png --rush-hour
```

This runs every split of 80 s of green (10/70, 12/68, ... 70/10) on 5 seeds, headless and in
parallel. Each run starts with empty roads, so the first 10 minutes are a warm-up; the score
is the average wait of every car that arrives over the next 20 minutes. Cars still stuck in a
queue at the end count with the wait they have had so far, so a split that never clears its
queue can't look good just because those cars never got through.

![Sweep result: average wait against the green split, lowest at 58 s north-south / 22 s east-west](docs/sweep.png)

At rush hour the answer is **58 s north-south / 22 s east-west**: 22.5 s average wait over all
cars, against 237.6 s with the default 20/20. North-south cars wait about 17 s instead of
over five minutes; east-west cars, with a much shorter share of the cycle, wait about 37 s
instead of 9. Splits within a few seconds of it score nearly as well.

## How it works

- **Car following** uses the Intelligent Driver Model: each driver has their own desired
  speed (12 m/s ± 15%), keeps a 2 m gap when stopped and a 1.2 s time gap when moving,
  accelerates at up to 1.5 m/s² and brakes comfortably at 2 m/s² (9 m/s² at most).
- **A red light** acts as a stopped car just past the stop line, so cars stop and queue
  exactly as they would behind a real car. **On yellow** a driver stops only if they can do so
  with comfortable braking; otherwise they go through, and the all-red phase gives them time
  to clear the crossing.
- **Arrivals** are random (a Poisson process for each approach) from one seeded generator.
  A car that arrives while its lane entrance is blocked waits off screen.
- **Wait** is the time a car spends queued (below 2 m/s short of the stop line) plus any time
  waiting off screen. It is recorded when the car crosses the stop line, which is also when
  it is counted for throughput.
- The sim runs in fixed steps of 1/60 s and never touches pygame; drawing is separate, so
  the window, `--frames`, `--check` and `--sweep` all run exactly the same sim.

## Running from source

Needs Python 3.13 or newer.

```
python -m pip install -r requirements.txt
python main.py
```

Tests (unittest, no extra packages):

```
python -m unittest discover -s tests -t .
```

The window tests post real mouse and key events into a headless run of the window loop.

## Building the Windows download

```
python -m pip install "pyinstaller>=6.16,<7"
pwsh tools/build_windows.ps1        # makes dist/Gridlock-windows.zip
pwsh tools/verify_package.ps1       # unzips it into an empty folder and runs it there
```

[`.github/workflows/build.yml`](.github/workflows/build.yml) does all of this on every push
to `main` on a clean Windows runner: install the requirements, run the tests and `--check`,
build and pack the zip, unzip it into an empty folder and run `--check`, a few `--frames` and
a small `--sweep` from there, then publish the zip as a release.

## Copyright

© 2026 Tiny Moosh Games Inc. All rights reserved.

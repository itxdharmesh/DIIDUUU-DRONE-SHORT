# Diwali Pixel Portrait Greeting

A small Python desktop animation that turns a portrait into glowing points of light, with a rotating light sphere, fireworks, a Diwali greeting, and a gentle cursor glow.

## Requirements

- Windows, macOS, or Linux with Python 3.10 or newer
- A local photo you are allowed to use
- A desktop session that can open a Pygame window

The program uses **Pygame** for the animation window, **Pillow** to load and resize the photo, and **NumPy** to prepare pixel positions and colors.

## Run on Windows

1. Clone or download this GitHub repository.
2. Put your own photo beside `diwali_greeting.py` and name it `did.jpeg` (or use the `--photo` option below).
3. In PowerShell, open this project folder and run:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements.txt
py diwali_greeting.py
```

If PowerShell blocks environment activation, you can skip activation and use the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe diwali_greeting.py
```

## Run on macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python diwali_greeting.py
```

## Choose a photo or adjust the window

Pass a photo path explicitly:

```powershell
py diwali_greeting.py --photo "C:\Users\you\Pictures\portrait.jpg"
```

You can change the size and frame rate too:

```powershell
py diwali_greeting.py --photo "C:\path\portrait.jpg" --width 1600 --height 900 --fps 60
```

Available options: `--photo`, `--width`, `--height`, and `--fps`. The default photo is `did.jpeg` in the project folder. Press **Esc** to close the animation. Move the pointer across the portrait for a soft, temporary glow.

## About the portrait effect

The photo is resized without cropping, then represented by sampled colored points. The animation does not upload or transmit the image. A small brightness pulse in approximate eye areas suggests a blink; it is not face tracking, and the pixels do not deform the face. Results depend on photo lighting and display size.

## Privacy and security

- Keep private photos out of GitHub. Image extensions and `did.jpeg` are ignored by `.gitignore` by default.
- The program reads only the photo path you provide and does not use a network connection, send telemetry, or run shell commands.
- Use a virtual environment so Python packages stay local to this project.
- Install dependencies from the listed packages with `pip`; review package publishers and your organization's rules before installing software.
- No program can promise perfect security. Keep Python and dependencies updated, and only use photos and files you trust.

## GitHub note

GitHub's website does not run desktop Pygame windows. Clone/download this project and run it on a computer with a desktop, or use a remote desktop setup that supports graphical applications.

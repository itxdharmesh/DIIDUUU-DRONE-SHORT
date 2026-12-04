from __future__ import annotations

"""A cinematic Diwali greeting made from glowing photo pixels.

Install:  python -m pip install pygame pillow numpy
Run:      python diwali_greeting.py --photo "C:/Users/rajen/Downloads/did.jpeg"
Controls: move the pointer over the portrait for a passing white glow; Esc exits.
"""

import argparse
import math
import random
from pathlib import Path

try:
    import pygame
    import numpy as np
    from PIL import Image, ImageEnhance
except ImportError as exc:
    print("A required library is missing. Install them with:\n  python -m pip install pygame pillow numpy\n\nDetails: " + str(exc))
    raise SystemExit(1)

# Easy-to-change defaults
WIDTH, HEIGHT = 1280, 720
FPS = 60
DEFAULT_PHOTO = Path(__file__).resolve().with_name("did.jpeg")

NAVY = (5, 7, 24)
GOLD = (255, 194, 104)


def smoothstep(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def make_background(w, h):
    """Soft midnight-blue gradient with subtle atmospheric light."""
    y = np.linspace(0, 1, h)[:, None, None]
    top = np.array([5, 7, 24], dtype=float)[None, None, :]
    bottom = np.array([24, 10, 43], dtype=float)[None, None, :]
    arr = top * (1-y) + bottom * y
    arr = np.repeat(arr, w, axis=1)
    yy, xx = np.mgrid[0:h, 0:w]
    for cx, cy, radius, tint, strength in [
        (w*.78, h*.42, w*.48, (95, 27, 58), .20),
        (w*.2, h*.75, w*.32, (22, 51, 100), .22),
    ]:
        d = np.sqrt((xx-cx)**2 + (yy-cy)**2) / radius
        glow = np.clip(1-d, 0, 1)**2 * strength
        arr += glow[..., None] * np.array(tint)[None, None, :]
    return pygame.surfarray.make_surface(np.uint8(np.clip(arr, 0, 255).transpose(1, 0, 2)))


def load_photo_points(path, bounds, step=4):
    """Return photo-matched points, colors, and the portrait rectangle."""
    if not path.is_file():
        raise FileNotFoundError(f"Photo not found: {path}\nPass its location with --photo PATH.")
    # Treat the selected image as local input; reject unusually huge files before decoding.
    with Image.open(path) as source:
        if source.width * source.height > 40_000_000:
            raise ValueError("The photo is unusually large. Please use an image under 40 megapixels.")
        image = source.convert("RGB")
    # Fit the complete photo in its portrait area without cropping or changing proportions.
    bx, by, bw, bh = bounds
    scale = min(bw / image.width, bh / image.height)
    out_w = max(1, round(image.width * scale))
    out_h = max(1, round(image.height * scale))
    image = image.resize((out_w, out_h), Image.Resampling.LANCZOS)
    # Slight contrast lift keeps facial features readable as luminous pixels.
    image = ImageEnhance.Contrast(image).enhance(1.08)
    pixels = np.asarray(image)
    yy, xx = np.mgrid[0:out_h:step, 0:out_w:step]
    colors = pixels[::step, ::step].reshape(-1, 3).astype(float)
    x = (bx + (bw-out_w)/2 + xx.reshape(-1)).astype(float)
    y = (by + (bh-out_h)/2 + yy.reshape(-1)).astype(float)
    # Preserve dark hair and background detail, but avoid spending dots on near-black pixels.
    luminance = colors @ np.array([.2126, .7152, .0722])
    keep = luminance > 13
    x, y, colors = x[keep], y[keep], colors[keep]
    # Warm, restrained lift; original skin tones and color relationships remain intact.
    colors = np.clip(colors * 1.12 + np.array([8, 4, 0]), 0, 255)
    return x, y, colors, (bx+(bw-out_w)/2, by+(bh-out_h)/2, out_w, out_h)


class Firework:
    def __init__(self, x, y, color, rng, count=88):
        self.x, self.y, self.age, self.life = x, y, 0.0, rng.uniform(1.0, 1.65)
        self.color = color
        angles = np.linspace(0, math.tau, count, endpoint=False) + rng.random()*0.08
        speeds = np.array([rng.uniform(65, 205) for _ in angles])
        self.dx, self.dy = np.cos(angles)*speeds, np.sin(angles)*speeds
        self.phase = rng.random()*math.tau

    def draw(self, surface, dt):
        self.age += dt
        t = self.age / self.life
        if t >= 1:
            return False
        fade = (1-t)**1.25
        for i in range(len(self.dx)):
            drift = self.age
            x = self.x + self.dx[i]*drift
            y = self.y + self.dy[i]*drift + 60*drift*drift
            twinkle = .76 + .24*math.sin(self.phase + i*.31 + self.age*8)
            brightness = fade*twinkle
            rad = 1 if i % 3 else 2
            dim = tuple(int(channel*brightness) for channel in self.color)
            pygame.draw.circle(surface, dim, (int(x), int(y)), rad)
        return True


def glow_dot(surface, x, y, color, radius=2, alpha=255):
    """Draw a tiny luminous point with a restrained halo."""
    if x < -20 or y < -20 or x > surface.get_width()+20 or y > surface.get_height()+20:
        return
    a = max(0, min(255, int(alpha)))
    # Pygame display surfaces may ignore per-draw alpha. Blend the halo colors
    # toward the midnight background so the glow still looks soft on those builds.
    backdrop = (12, 10, 28)
    def mix(factor):
        return tuple(int(backdrop[i] + (color[i]-backdrop[i])*factor*a/255) for i in range(3))
    pygame.draw.circle(surface, mix(.22), (int(x), int(y)), radius*4)
    pygame.draw.circle(surface, mix(.52), (int(x), int(y)), radius*2)
    pygame.draw.circle(surface, mix(1.0), (int(x), int(y)), radius)


def draw_text_glow(surface, font, text, center, color, alpha=255, glow=True):
    layer = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
    rendered = font.render(text, True, color)
    rendered.set_alpha(int(alpha))
    rect = rendered.get_rect(center=center)
    if glow:
        halo = font.render(text, True, color)
        halo.set_alpha(int(alpha*.30))
        soft = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        soft.blit(halo, rect)
        soft = pygame.transform.smoothscale(soft, (max(1, surface.get_width()//5), max(1, surface.get_height()//5)))
        soft = pygame.transform.smoothscale(soft, surface.get_size())
        surface.blit(soft, (0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    layer.blit(rendered, rect)
    surface.blit(layer, (0, 0))


def main():
    parser = argparse.ArgumentParser(description="A glowing-pixel Diwali greeting animation")
    parser.add_argument("--photo", type=Path, default=DEFAULT_PHOTO, help="Portrait photo file")
    parser.add_argument("--width", type=int, default=WIDTH, help="Window width")
    parser.add_argument("--height", type=int, default=HEIGHT, help="Window height")
    parser.add_argument("--fps", type=int, default=FPS, help="Target frame rate")
    args = parser.parse_args()
    if args.width < 640 or args.height < 400 or args.fps < 15:
        parser.error("Use at least 640x400 and 15 FPS for a clear animation.")

    pygame.init()
    pygame.display.set_caption("A Diwali Wish for You")
    screen = pygame.display.set_mode((args.width, args.height), 0, 32)
    background = make_background(args.width, args.height)
    w, h = args.width, args.height
    scale = min(w/1280, h/720)
    portrait_bounds = (w*.40, h*.13, w*.56, h*.75)
    try:
        px, py, pc, photo_rect = load_photo_points(args.photo, portrait_bounds, step=max(2, round(4/scale)))
    except (OSError, ValueError) as exc:
        pygame.quit()
        print(f"Could not load the portrait. {exc}")
        raise SystemExit(1)

    # Static point positions preserve the portrait. Only pixels in the eye area get a tiny
    # periodic brightness pulse to suggest a blink; this is a visual approximation, not face tracking.
    eye_centers = [(photo_rect[0]+photo_rect[2]*.49, photo_rect[1]+photo_rect[3]*.285),
                   (photo_rect[0]+photo_rect[2]*.66, photo_rect[1]+photo_rect[3]*.285)]
    eye_mask = np.zeros(len(px), dtype=bool)
    for ex, ey in eye_centers:
        eye_mask |= ((px-ex)/(photo_rect[2]*.07))**2 + ((py-ey)/(photo_rect[3]*.036))**2 < 1

    rng = random.Random(41)
    sphere_count = 1900
    u = np.linspace(-1, 1, sphere_count)
    theta = np.arange(sphere_count)*2.399963229728653
    sphere_r = 96*scale*np.sqrt(1-u*u)
    sphere_x, sphere_y, sphere_z = sphere_r*np.cos(theta), sphere_r*np.sin(theta), 105*u*scale
    sphere_colors = [(255, rng.randint(150, 222), rng.randint(75, 159)) for _ in range(sphere_count)]
    stars = [(rng.randrange(w), rng.randrange(h), rng.choice([1, 1, 1, 2]), rng.random()*6.28) for _ in range(175)]
    ambient = [(rng.uniform(0,w), rng.uniform(0,h), rng.uniform(0,1), rng.uniform(1,3)) for _ in range(100)]
    title_font = pygame.font.SysFont("georgia", max(24, int(57*scale)), bold=False)
    main_font = pygame.font.SysFont("georgia", max(42, int(92*scale)), bold=True)
    sub_font = pygame.font.SysFont("segoeuisymbol", max(15, int(23*scale)))
    clock = pygame.time.Clock()
    started = pygame.time.get_ticks()/1000
    fireworks = []
    burst_seeded = False
    burst_offsets = None
    burst_colors = None
    running = True
    while running:
        dt = min(clock.tick(args.fps)/1000, .04)
        t = pygame.time.get_ticks()/1000 - started
        mouse = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                running = False

        screen.blit(background, (0,0))
        # Distant stars and slow, floating embers
        for sx, sy, sr, phase in stars:
            tw = .55 + .45*math.sin(t*1.15+phase)
            pygame.draw.circle(screen, (int(85+105*tw), int(73+89*tw), int(145+95*tw)), (sx,sy), sr)
        for ax, ay, phase, radius in ambient:
            yy = (ay - t*11*(.35+phase)) % h
            glow_dot(screen, ax+math.sin(t*.35+phase)*10, yy, (255, 165, 99), 1, 45+int(45*(.5+.5*math.sin(t*2+phase))))

        # Gentle decorative arches add a festival-stage frame around the portrait.
        arch = pygame.Surface((w,h), pygame.SRCALPHA)
        pygame.draw.arc(arch, (255,180,91,38), (w*.355,h*.09,w*.62,h*.84), 3.45, 5.98, max(1,int(2*scale)))
        screen.blit(arch,(0,0))

        # Timed greeting cards
        if 1.0 < t < 4.6:
            a = 255*smoothstep(min((t-1)/.8, (4.6-t)/.65))
            draw_text_glow(screen, title_font, "THIS IS FOR YOU", (w*.5,h*.47), (255,226,177), a)
            if t > 2.5:
                draw_text_glow(screen, sub_font, "A little light, with love", (w*.5,h*.54), (238,176,151), a*.83, False)
        if 4.5 < t < 8.0:
            a = 255*smoothstep(min((t-4.5)/.55, (8.0-t)/.7))
            draw_text_glow(screen, main_font, "DIDII", (w*.5,h*.47), (255,194,112), a)
            draw_text_glow(screen, sub_font, "Wishing you a bright and beautiful Diwali", (w*.5,h*.56), (255,222,182), a*.9, False)

        # Controlled fireworks, with larger bursts during the greeting and final portrait hold.
        if t > 3.2 and (t < 8.2 or t > 14.0) and rng.random() < (.048 if t < 8.2 else .035):
            fx = rng.uniform(w*.12,w*.88); fy = rng.uniform(h*.12,h*.49)
            fireworks.append(Firework(fx,fy,rng.choice([(255,190,95),(255,96,108),(177,125,255),(100,190,255)]),rng,72))
        fireworks = [fw for fw in fireworks if fw.draw(screen,dt)]

        # Sphere builds from light, rotates, then releases an outward moving stream of points.
        sphere_build = smoothstep((t-8.1)/1.0)
        burst = smoothstep((t-10.6)/.75)
        if 8.0 < t < 11.65:
            cx, cy = w*.5, h*.48
            angle = t*.38
            ca, sa = math.cos(angle), math.sin(angle)
            for i in range(0,sphere_count,2):
                xr = sphere_x[i]*ca - sphere_z[i]*sa
                zr = sphere_x[i]*sa + sphere_z[i]*ca
                perspective = 500/(500+zr)
                sx, sy = cx+xr*perspective, cy+sphere_y[i]*perspective
                if t < 9.0 or t > 10.58:
                    alpha = 255 if t < 10.55 else int(255*(1-burst))
                    glow_dot(screen,sx,sy,sphere_colors[i],1,alpha)
            if t > 9.0 and t < 10.65:
                draw_text_glow(screen, sub_font, "A SPARK OF LIGHT", (cx,cy+150*scale), (255,205,137), int(235*(1-smoothstep((t-10.1)/.45))), False)

        # Portrait assembles from the sphere burst. Per-point deterministic offsets avoid flicker.
        if t > 10.45:
            if not burst_seeded:
                brng = np.random.default_rng(312)
                ang = brng.uniform(0, math.tau, len(px))
                rad = brng.uniform(90, 330, len(px))*scale
                burst_offsets = np.column_stack((np.cos(ang)*rad, np.sin(ang)*rad))
                burst_colors = pc.copy()
                burst_seeded = True
            assemble = ease_out((t-10.65)/3.0)
            ox = w*.5 + burst_offsets[:,0]*(1-assemble)
            oy = h*.48 + burst_offsets[:,1]*(1-assemble)
            x = ox*(1-assemble) + px*assemble
            y = oy*(1-assemble) + py*assemble
            # Cursor glow stays tightly local and fades without changing the underlying pixels.
            dist2 = (x-mouse[0])**2 + (y-mouse[1])**2
            cursor_glow = np.exp(-dist2/(2*(34*scale)**2))
            # Small eye highlight drift and occasional soft blink, confined to eye pixels.
            blink_cycle = (t-13.5) % 4.7
            blink = max(0, 1-abs(blink_cycle-0.16)/0.13) if t > 13.5 else 0
            color_arr = burst_colors.copy()
            eye_brightness = 1.0 - .26*blink
            color_arr[eye_mask] *= eye_brightness
            highlight = np.zeros(len(px))
            for ex,ey in eye_centers:
                highlight = np.maximum(highlight,np.exp(-(((x-ex)/max(1,photo_rect[2]*.022))**2+((y-ey)/max(1,photo_rect[3]*.018))**2)*3))
            color_arr = np.clip(color_arr*(1+cursor_glow[:,None]*.78+highlight[:,None]*.045),0,255).astype(np.uint8)
            # A delicate perimeter glow makes the formed photo read as a field of light.
            if assemble > .7:
                edge_alpha = int(16*(assemble-.7)/.3)
                frame = pygame.Surface((w,h),pygame.SRCALPHA)
                pygame.draw.rect(frame,(255,179,105,edge_alpha),pygame.Rect(*map(int,photo_rect)),border_radius=8)
                screen.blit(frame,(0,0))
            for i in range(0,len(x),2):
                c = tuple(map(int,color_arr[i]))
                radius = 1 if scale < .9 else 2
                # White bloom only for dots close to the pointer.
                if cursor_glow[i] > .10:
                    c = tuple(int(v*(1-cursor_glow[i]*.55)+255*cursor_glow[i]*.55) for v in c)
                glow_dot(screen,x[i],y[i],c,radius,int(180+75*assemble))

        # Keep the final greeting on screen long enough to read.
        if t > 14.0:
            fade = min(1,(t-14)/1.1)
            draw_text_glow(screen, title_font, "Happy Diwali, DIDII", (w*.5,h*.91), (255,211,146), 245*fade)
            draw_text_glow(screen, sub_font, "May your year shine with joy and light", (w*.5,h*.957), (249,195,169), 190*fade, False)

        # quiet vignette around edges
        vignette = pygame.Surface((w,h),pygame.SRCALPHA)
        pygame.draw.rect(vignette,(0,0,12,20),vignette.get_rect(),width=max(14,int(60*scale)))
        screen.blit(vignette,(0,0))
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    try:
        main()
    except pygame.error as exc:
        print(f"Could not start the animation window: {exc}")
        raise SystemExit(1)



"""Fixed, orthographic side view of a simulated tennis ball, in image units.

The renderer and its reference coordinates are independent of detection.
"""
import math
import cv2
import numpy as np

WIDTH, HEIGHT = 960, 600
GROUND, RADIUS = 496, 36
CONTACT, FPS, COUNT = 36, 60, 81
RETENTION = .78
IN_SPEED, ACCELERATION = 1200, 1800
BLOCK = (370, 550)


def state(i):
    dt = (i - CONTACT) / FPS
    x = 462.25 + 549 * dt
    v = -IN_SPEED if dt < 0 else RETENTION * IN_SPEED
    height = RADIUS + v * dt - ACCELERATION * dt * dt / 2
    return x, GROUND - height + (3 if i == CONTACT else 0)


def court():
    """Render matte painted wall panels, cast shadows and gritty acrylic court."""
    rng = np.random.default_rng(42)
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH].astype(np.float32)
    def noise(size):
        return cv2.resize(rng.standard_normal((HEIGHT//size, WIDTH//size)).astype('f'),
                          (WIDTH, HEIGHT), interpolation=cv2.INTER_CUBIC)
    def smooth(z):
        v = np.clip(z, 0, 1)
        return v*v*(3-2*v)

    # Fibre texture and broad variations in the sunlit backboard.
    grain = noise(1)
    depth = 1 + .038*grain + .02*noise(2) + .008*noise(7) + .013*noise(76)
    depth *= 1.05 - .0008*y - .00000058*(x-510)**2
    depth *= .69 + .31*smooth((x - .62*y + 58)/32)
    depth *= .78 + .22*smooth((1040-x-.53*y)/38)
    wall = depth[:,:,None] * [29, 88, 101] + [2, 1, 9]
    for edge in [77, 347, 617, 887]:
        wall[:,edge-1:edge+2] *= [.73,.74,.74]
        wall[:,edge+2] *= 1.22
        for y0 in [68,350]:
            for k in [edge-12,edge+12]:
                wall[y0-1:y0+2,k-1:k+2] *= .58
                wall[y0+2,k-1:k+2] *= 1.3
    horizon = 396
    wall[384:horizon] *= .68
    wall[384] *= 1.72
    wall[390:horizon] *= np.linspace(1,.44,6)[:,None,None]

    # Lines are on the floor, well behind and in front of the plane of flight.
    d = y-horizon
    light = (.64 + .39*smooth(d/75) + .14*smooth(d/145)) * (1-.13*(x/WIDTH))
    light *= .70 + .30*smooth((x - 189 + 1.76*d)/22)
    light *= .7 + .3*smooth((829-x+1.55*d)/17)
    light *= 1-.23*smooth((x + 2.4*d - 1305)/14)
    texture = 1 + (.075+.00024*d)*grain + .028*noise(2) + .01*noise(13)
    base = np.array([42,116,159]) * (light*texture)[:,:,None]
    line = np.maximum(1-smooth((abs(d-145)-6)/1.7), (1-smooth(
        (abs(x-669-1.96*d) - (7+.1*d))/2.5)) * (d < 146))
    floor = base + line[:,:,None] * (np.array([163,140,103]) * (light*texture)[:,:,None])
    return np.where((d < 0)[:,:,None], wall, floor).astype(np.float32)


def render(bg, i):
    frame = bg.copy()
    rng = np.random.default_rng(7100 + i)
    x, y = state(i)
    elevation = max(0, GROUND-y-RADIUS)
    # The projected shadow moves away from the ball and softens with height.
    yy, xx = np.mgrid[GROUND-60:HEIGHT, :WIDTH].astype('f')
    cast = ((xx - x - 32 - elevation*.76)/(62+.3*elevation))**2
    cast += ((yy-GROUND-3-.045*elevation)/(10+elevation*.061))**2
    penumbra = .56/(1+elevation/118)*np.exp(-cast**1.6)
    ao = .85*np.exp(-((xx-x)/37)**2 - ((yy-GROUND)/7)**2 - elevation/20)
    frame[GROUND-60:] *= ((1-penumbra)*(1-ao))[:,:,None]

    # Supersample the ball. The seam rotates in local sphere coordinates.
    k, n = 44, 4
    x0, y0 = round(x)-k, round(y)-k
    yy, xx = (np.mgrid[:2*k*n, :2*k*n].astype('f')+.5)/n-.5
    sx = (xx+x0-x)/(RADIUS + (2.4 if i == CONTACT else 0))
    sy = (yy+y0-y)/(RADIUS - (3 if i == CONTACT else 0))
    dist = np.hypot(sx,sy)
    sz = np.sqrt(np.maximum(0,1-sx**2-sy**2))
    theta = -.21 + i*.076
    u = sx*math.cos(theta) + sy*math.sin(theta)
    v = -sx*math.sin(theta) + sy*math.cos(theta)
    w = .89*sz + .456*v
    v = .89*v - .456*sz
    seam = np.abs(v - .66*(u**2 - w**2))
    fuzz = rng.standard_normal(sz.shape)
    fibre = rng.standard_normal(sz.shape)
    albedo = np.where((seam+.012*fuzz < .077)[:,:,None], [255.,255.,231.], [209,239,32])
    albedo *= (1-.22*np.exp(-((seam-.076)/.023)**2))[:,:,None]
    direct = -.52*sx - .71*sy + .46*sz
    shade = .31+.74*np.sqrt(np.maximum(0,.13+.87*direct))
    shade *= 1-.22*np.maximum(0,sy)**4
    rim = np.maximum(0,1-sz)**3
    color = albedo * (shade + .085*fibre + .037*fuzz)[:,:,None]
    color += (rim*.46 + .17*np.maximum(direct,0)**6)[:,:,None]*[223,224,180]
    color += np.maximum(0,sy)[:,:,None]*[2,21,14]
    alpha = (dist + .012*fuzz < 1).astype('f')
    region = frame[y0:y0+2*k, x0:x0+2*k]
    region[:] = (1-cv2.resize(alpha, (2*k,2*k), interpolation=cv2.INTER_AREA)[:,:,None])*region + cv2.resize(
        (color*alpha[:,:,None]).astype('f'), (2*k,2*k), interpolation=cv2.INTER_AREA)
    return cv2.cvtColor(np.uint8(np.clip(frame,0,255)), cv2.COLOR_RGB2BGR)


def obstruct(img):
    """A stationary foreground post, identical for every frame."""
    left, right = BLOCK
    y, x = np.mgrid[:HEIGHT, :right-left].astype('f')
    luma = 10+32*np.exp(-((x-44)/43)**2)+6*np.exp(-((x-159)/10)**2)
    luma += np.random.default_rng(32).normal(0,1.9,x.shape)
    luma += np.clip((y-460)/16,0,1)*7
    post = np.uint8(luma[:,:,None] + [23,16,9])
    result = img.copy()
    result[:,left:right] = post
    return result

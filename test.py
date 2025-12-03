import pygame
import sys
import random
import math
import time

# -------------------
# CONFIG
# -------------------
SCREEN_W = 640
SCREEN_H = 640
TILES = 20
TILE = SCREEN_W // TILES
FPS = 60

PELLET_VALUE = 100
PORTAL_THRESHOLD = 10000  # портал появляется после 10000 очков

BG = (8, 10, 20)
WALL_COL_A = (6, 59, 74)
WALL_COL_B = (11, 91, 115)
PELLET_COL = (255, 210, 127)
PAC_COL = (255, 215, 0)
GHOST_COLS = [(255, 59, 59), (124, 60, 255), (60, 200, 255), (120,255,120)]

pygame.init()

# -------------------
# Helper
# -------------------
def tile_center(tx, ty):
    return (tx*TILE + TILE//2, ty*TILE + TILE//2)

def base_empty_map():
    g = [[0]*TILES for _ in range(TILES)]
    for y in range(TILES):
        for x in range(TILES):
            if x==0 or y==0 or x==TILES-1 or y==TILES-1:
                g[y][x] = 1
    return g

def add_random_walls(grid, count, max_len=6):
    for _ in range(count):
        x = random.randint(1, TILES-2)
        y = random.randint(1, TILES-2)
        horiz = random.random() < 0.5
        length = random.randint(2, max_len)
        for k in range(length):
            nx = min(TILES-2, max(1, x + (k if horiz else 0)))
            ny = min(TILES-2, max(1, y + (0 if horiz else k)))
            grid[ny][nx] = 1

def make_level_map(level_index):
    grid = base_empty_map()
    wall_count = 10 + level_index * 4
    add_random_walls(grid, wall_count, max_len=6)
    grid[1][1] = grid[1][2] = grid[2][1] = 0
    for y in range(1, TILES-1):
        for x in range(1, TILES-1):
            if grid[y][x]==0:
                grid[y][x]=2
    return grid

LEVEL_MAPS = [make_level_map(i) for i in range(9)]
grid_10 = base_empty_map()
for x in range(1, TILES-1):
    grid_10[5][x] = 1
    grid_10[14][x] = 1
for y in range(6, 14):
    grid_10[y][3] = 1
    grid_10[y][16] = 1
for y in range(1, TILES-1):
    for x in range(1, TILES-1):
        if grid_10[y][x] == 0:
            grid_10[y][x] = 2
LEVEL_MAPS.append(grid_10)

def grid_at(grid, x, y):
    if 0 <= y < TILES and 0 <= x < TILES:
        return grid[y][x]
    return 1

def is_wall(grid, fx, fy):
    return grid_at(grid, int(fx), int(fy)) == 1

# -------------------
# Entities
# -------------------
class Player:
    def __init__(self):
        self.reset()

    def reset(self):
        self.x = 1.5
        self.y = 1.5
        self.speed = 3.2
        self.dirx = 0
        self.diry = 0
        self.radius = TILE*0.42
        self.alive = True
        self.mouth_phase = 0.0

    def update(self, dt, grid, level_score):
        speed_factor = 1.0 + (level_score/10000.0)
        sp = self.speed * speed_factor
        nx = self.x + self.dirx*sp*dt
        ny = self.y + self.diry*sp*dt
        if not is_wall(grid, nx, self.y):
            self.x = nx
        if not is_wall(grid, self.x, ny):
            self.y = ny
        self.mouth_phase += dt*8
        if self.mouth_phase > 2*math.pi:
            self.mouth_phase -= 2*math.pi

    def draw(self, surf):
        cx = int(self.x*TILE)
        cy = int(self.y*TILE)
        mouth = 0.25 + 0.25*abs(math.sin(self.mouth_phase))
        start_ang = mouth*math.pi
        end_ang = (2-mouth)*math.pi
        points = []
        steps = 20
        radius=self.radius
        for i in range(steps+1):
            ang = start_ang + (end_ang-start_ang)*(i/steps)
            points.append((cx + math.cos(ang)*radius, cy + math.sin(ang)*radius))
        points.append((cx,cy))
        pygame.draw.polygon(surf, PAC_COL, points)
        ex = cx + int(radius*0.18)
        ey = cy - int(radius*0.35)
        pygame.draw.circle(surf, (0,0,0), (ex,ey), max(2,TILE//12))

class Ghost:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.speed = 1.2
        self.radius = TILE*0.40
        self.bob = random.random()*2*math.pi

    def update(self, dt, grid, player):
        self.bob += dt*6
        dx=player.x-self.x
        dy=player.y-self.y
        dist=math.hypot(dx,dy) or 1.0
        chase_prob=0.9
        SPEED_MULTIPLIER = 1.25
        if random.random()<chase_prob:
            ndx=dx/dist; ndy=dy/dist
            nx=self.x+ndx*self.speed*dt*SPEED_MULTIPLIER
            ny=self.y+ndy*self.speed*dt*SPEED_MULTIPLIER
        else:
            nx=self.x+(random.random()-0.5)*self.speed*dt*2
            ny=self.y+(random.random()-0.5)*self.speed*dt*2
        if not is_wall(grid, nx, self.y): self.x=nx
        if not is_wall(grid, self.x, ny): self.y=ny

    def draw(self, surf, elapsed):
        cx=int(self.x*TILE)
        cy=int(self.y*TILE)
        bob_offset=math.sin(self.bob+elapsed*6)*2
        body_rect = pygame.Rect(0,0,int(TILE*0.56),int(TILE*0.56))
        body_rect.center=(cx,cy-4+bob_offset)
        pygame.draw.ellipse(surf, self.color, body_rect)
        bottom_y=body_rect.bottom
        scallips=4
        for i in range(scallips):
            sx=body_rect.left + i*(body_rect.width/scallips) + (body_rect.width/(scallips*2))
            sy=bottom_y-2
            pygame.draw.circle(surf,self.color,(int(sx),int(sy)),int(body_rect.width/(scallips*2)))
        eye_w=max(3,TILE//14)
        eye_h=max(4,TILE//10)
        left_eye=(cx-TILE//8,cy-TILE//7+bob_offset)
        right_eye=(cx+TILE//8,cy-TILE//7+bob_offset)
        pygame.draw.ellipse(surf,(255,255,255),(left_eye[0]-eye_w//2,left_eye[1]-eye_h//2,eye_w,eye_h))
        pygame.draw.ellipse(surf,(255,255,255),(right_eye[0]-eye_w//2,right_eye[1]-eye_h//2,eye_w,eye_h))
        pygame.draw.ellipse(surf,(0,0,0),(left_eye[0]-2,left_eye[1]-1,3,4))
        pygame.draw.ellipse(surf,(0,0,0),(right_eye[0]-1,right_eye[1]-1,3,4))

# -------------------
# Game
# -------------------
class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
        pygame.display.set_caption("Pac-Man")
        self.clock = pygame.time.Clock()
        self.font_small=pygame.font.SysFont("Arial",16)
        self.font_med=pygame.font.SysFont("Arial",20,bold=True)
        self.font_big=pygame.font.SysFont("Arial",28,bold=True)
        self.state="menu"
        self.level=1; self.max_level=10
        self.score=0; self.level_score=0; self.elapsed=0.0
        self.portal=None
        self.player=Player()
        self.ghosts=[]
        self.grid=None
        self.level_maps=LEVEL_MAPS
        self.btn_start=None
        self.btn_levels=None
        self.btn_quit=None

    def start_level(self, level):
        self.level = max(1, min(self.max_level, level))
        self.grid = [row[:] for row in self.level_maps[self.level-1]]
        self.level_score = 0            # очки уровня обнуляются
        self.elapsed = 0.0              # таймер уровня обнуляется
        self.portal = None
        self.player.reset()
        self.ghosts = []
        self.spawn_ghosts_for_level(self.level)
        self.state = "playing"

    def spawn_ghosts_for_level(self, level):
        n=2*(level-1)
        self.ghosts=[]
        for i in range(n):
            gx=TILES-2-i
            gy=TILES-2-i
            color=GHOST_COLS[i%len(GHOST_COLS)]
            g=Ghost(gx,gy,color)
            g.speed=1.1+level*0.03+i*0.04
            self.ghosts.append(g)

    def handle_input(self):
        keys=pygame.key.get_pressed()
        dx=dy=0
        if keys[pygame.K_UP] or keys[pygame.K_w]: dy=-1
        elif keys[pygame.K_DOWN] or keys[pygame.K_s]: dy=1
        if keys[pygame.K_LEFT] or keys[pygame.K_a]: dx=-1
        elif keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx=1
        if dx!=0 and dy!=0:
            norm=1/math.sqrt(2)
            dx*=norm; dy*=norm
        self.player.dirx=dx; self.player.diry=dy

    def update(self, dt):
        if self.state!="playing": return
        self.elapsed+=dt
        self.handle_input()
        self.player.update(dt,self.grid,self.level_score)

        px=int(self.player.x); py=int(self.player.y)
        if 0<=py<TILES and 0<=px<TILES:
            if self.grid[py][px]==2:
                self.grid[py][px]=0
                self.level_score+=PELLET_VALUE
                self.score+=PELLET_VALUE

        if self.portal is None and self.level_score>=PORTAL_THRESHOLD:
            attempts=0
            while attempts<500:
                rx=random.randint(1,TILES-2)
                ry=random.randint(1,TILES-2)
                if self.grid[ry][rx]==0 and abs(rx-self.player.x)>2 and abs(ry-self.player.y)>2:
                    self.portal=(rx,ry)
                    break
                attempts+=1

        if self.portal:
            if int(self.player.x)==self.portal[0] and int(self.player.y)==self.portal[1]:
                if self.level<self.max_level:
                    self.start_level(self.level+1)
                    return
                else:
                    self.state="menu"
                    return

        for g in self.ghosts:
            g.update(dt,self.grid,self.player)
            if math.hypot(g.x-self.player.x,g.y-self.player.y)<0.6:
                self.state="lost"
                return

    def draw_grid(self, surf):
        for y in range(TILES):
            for x in range(TILES):
                v=self.grid[y][x]; px=x*TILE; py=y*TILE
                if v==1:
                    r=pygame.Rect(px+2,py+2,TILE-4,TILE-4)
                    pygame.draw.rect(surf,WALL_COL_A,r)
                    inner=r.inflate(-6,-6)
                    pygame.draw.rect(surf,WALL_COL_B,inner)
                elif v==2:
                    cx=px+TILE//2; cy=py+TILE//2
                    pygame.draw.circle(surf,PELLET_COL,(cx,cy),max(3,TILE//8))

    def draw_ui(self):
        title_s = self.font_med.render(f"Уровень: {self.level}", True, (240,240,240))
        self.screen.blit(title_s, (8,8))
        score_s = self.font_med.render(f"Очки: {self.score}", True, (240,240,240))
        self.screen.blit(score_s, (8,32))
        time_s = self.font_med.render(f"Время: {int(self.elapsed)} сек", True, (240,240,240))
        self.screen.blit(time_s, (8,56))

    # -------------------
    # Menu
    # -------------------
    def draw_menu_buttons(self):
        self.screen.fill(BG)
        title=self.font_big.render("Pac-Man — 10 уровней", True,(255,255,255))
        self.screen.blit(title,(SCREEN_W//2-title.get_width()//2,80))
        self.btn_start=pygame.Rect(SCREEN_W//2-110,200,220,44)
        self.btn_levels=pygame.Rect(SCREEN_W//2-110,256,220,44)
        self.btn_quit=pygame.Rect(SCREEN_W//2-110,312,220,44)
        mouse=pygame.mouse.get_pos()
        pygame.draw.rect(self.screen,(10,132,255) if self.btn_start.collidepoint(mouse) else (20,100,200),self.btn_start,border_radius=8)
        pygame.draw.rect(self.screen,(40,40,40) if not self.btn_levels.collidepoint(mouse) else (70,70,70),self.btn_levels,border_radius=8)
        pygame.draw.rect(self.screen,(60,60,60) if not self.btn_quit.collidepoint(mouse) else (100,40,40),self.btn_quit,border_radius=8)
        self.screen.blit(self.font_med.render("Старт (1 уровень)", True,(255,255,255)), (self.btn_start.x+12,self.btn_start.y+8))
        self.screen.blit(self.font_med.render("Выбор уровня", True,(240,240,240)), (self.btn_levels.x+12,self.btn_levels.y+8))
        self.screen.blit(self.font_med.render("Выход", True,(240,240,240)), (self.btn_quit.x+12,self.btn_quit.y+8))

    def level_select_menu(self):
        choosing=True
        while choosing:
            self.screen.fill(BG)
            title=self.font_big.render("Выберите уровень", True,(255,255,255))
            self.screen.blit(title,(SCREEN_W//2-title.get_width()//2,40))
            cols=5; rows=2; margin=8; bw=84; bh=44
            start_x=SCREEN_W//2-(cols*bw+(cols-1)*margin)//2; start_y=120
            mouse=pygame.mouse.get_pos()
            for r in range(rows):
                for c in range(cols):
                    idx=r*cols+c+1
                    if idx>self.max_level: continue
                    bx=start_x+c*(bw+margin); by=start_y+r*(bh+margin)
                    rect=pygame.Rect(bx,by,bw,bh)
                    col=(20,120,200) if rect.collidepoint(mouse) else (40,40,40)
                    pygame.draw.rect(self.screen,col,rect,border_radius=6)
                    txt=self.font_med.render(str(idx), True,(255,255,255))
                    self.screen.blit(txt,(rect.x+rect.w//2-txt.get_width()//2,rect.y+8))
            instr=self.font_small.render("Click level to start | Esc to return", True,(220,220,220))
            self.screen.blit(instr,(SCREEN_W//2-instr.get_width()//2,SCREEN_H-40))
            pygame.display.flip()
            for event in pygame.event.get():
                if event.type==pygame.QUIT: pygame.quit(); sys.exit()
                elif event.type==pygame.KEYDOWN and event.key==pygame.K_ESCAPE:
                    choosing=False
                elif event.type==pygame.MOUSEBUTTONDOWN and event.button==1:
                    mx,my=event.pos
                    for r in range(rows):
                        for c in range(cols):
                            idx=r*cols+c+1
                            if idx>self.max_level: continue
                            bx=start_x+c*(bw+margin); by=start_y+r*(bh+margin)
                            rect=pygame.Rect(bx,by,bw,bh)
                            if rect.collidepoint((mx,my)):
                                self.start_level(idx)
                                choosing=False
                                break
                        if not choosing: break

    def draw(self):
        if self.state=="menu":
            self.draw_menu_buttons()
        elif self.state=="playing":
            self.screen.fill(BG)
            self.draw_grid(self.screen)
            if self.portal:
                rx,ry=self.portal
                cx,cy=tile_center(rx,ry)
                pygame.draw.circle(self.screen,(120,255,200),(cx,cy),8,2)
            self.player.draw(self.screen)
            for g in self.ghosts: g.draw(self.screen,self.elapsed)
            self.draw_ui()
        elif self.state=="lost":
            self.screen.fill(BG)
            self.draw_grid(self.screen)
            self.player.draw(self.screen)
            for g in self.ghosts: g.draw(self.screen,self.elapsed)
            s=self.font_big.render("Вы проиграли!", True,(255,80,80))
            self.screen.blit(s,(SCREEN_W//2-s.get_width()//2,SCREEN_H//2-40))
            s2=self.font_small.render("Esc - меню | R - начать снова", True,(220,220,220))
            self.screen.blit(s2,(SCREEN_W//2-s2.get_width()//2,SCREEN_H//2+4))
        pygame.display.flip()

    def run(self):
        while True:
            dt=self.clock.tick(FPS)/1000.0
            for event in pygame.event.get():
                if event.type==pygame.QUIT: pygame.quit(); sys.exit()
                if event.type==pygame.KEYDOWN:
                    if event.key==pygame.K_ESCAPE:
                        if self.state=="playing" or self.state=="lost": self.state="menu"
                    if event.key==pygame.K_r and self.state=="lost": self.start_level(self.level)
                if event.type==pygame.MOUSEBUTTONDOWN and event.button==1 and self.state=="menu":
                    if self.btn_start.collidepoint(event.pos): self.start_level(1)
                    elif self.btn_levels.collidepoint(event.pos): self.level_select_menu()
                    elif self.btn_quit.collidepoint(event.pos): pygame.quit(); sys.exit()

            if self.state=="playing": self.update(dt)
            self.draw()

if __name__=="__main__":
    g=Game()
    g.run()

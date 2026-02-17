"""
Shadow Keep FP - Windows Version
Enhanced dungeon crawler with roguelike card upgrade system
Cross-platform (Windows, Mac, Linux)
"""

from ursina import *
from ursina.prefabs.first_person_controller import FirstPersonController
import random

app = Ursina()

GRID_SIZE, TILE_SIZE, PLAYER_SPEED = 32, 2, 9

cards = [
    {'id':1,'name':'BROADSWORD','desc':'+35% Damage','dmg_mult':1.35,'spd_mult':0.85},
    {'id':2,'name':'TWIN DAGGERS','desc':'+40% Atk Speed','dmg_mult':0.85,'spd_mult':1.4},
    {'id':3,'name':'IRON HIDE','desc':'+40 Max HP','hp_bonus':40},
    {'id':4,'name':'KEEN EDGE','desc':'+20% Damage','dmg_mult':1.2},
    {'id':5,'name':'VAMPIRIC','desc':'8% Lifesteal','lifesteal':0.08}
]

class GameState:
    def __init__(self):
        self.floor,self.hp,self.max_hp,self.base_dmg,self.dmg_mult,self.spd_mult=1,100,100,20,1.0,1.0
        self.lifesteal,self.kills,self.attack_timer,self.dash_timer,self.dashing,self.dash_time=0,0,0,0,False,0
        self.cards_owned=[]

game_state=GameState()

def generate_dungeon():
    grid=[[0]*GRID_SIZE for _ in range(GRID_SIZE)]
    rooms=[]
    for _ in range(50):
        if len(rooms)>=9: break
        w,h=random.randint(5,9),random.randint(5,9)
        x,y=random.randint(2,GRID_SIZE-w-2),random.randint(2,GRID_SIZE-h-2)
        if not any(not (x+w+2<r['x'] or x>r['x']+r['w']+2 or y+h+2<r['y'] or y>r['y']+r['h']+2) for r in rooms):
            for ry in range(y,y+h):
                for rx in range(x,x+w):
                    grid[ry][rx]=1
            rooms.append({'x':x,'y':y,'w':w,'h':h})
    for i in range(len(rooms)-1):
        r1,r2=rooms[i],rooms[i+1]
        cx,cy,tx,ty=r1['x']+r1['w']//2,r1['y']+r1['h']//2,r2['x']+r2['w']//2,r2['y']+r2['h']//2
        while cx!=tx: grid[cy][cx]=1; cx+=1 if cx<tx else -1
        while cy!=ty: grid[cy][cx]=1; cy+=1 if cy<ty else -1
    return grid,rooms

def build_dungeon(grid):
    root=Entity()
    for y in range(GRID_SIZE):
        for x in range(GRID_SIZE):
            if grid[y][x]:
                Entity(model='cube',color=color.rgb(40+((x+y)%2)*5,35,30),position=(x*TILE_SIZE,0,y*TILE_SIZE),scale=(TILE_SIZE,0.1,TILE_SIZE),collider='box',parent=root)
                for dx,dz in [(-1,0),(1,0),(0,-1),(0,1)]:
                    if 0<=x+dx<GRID_SIZE and 0<=y+dz<GRID_SIZE and not grid[y+dz][x+dx]:
                        Entity(model='cube',color=color.rgb(60,50,45),position=(x*TILE_SIZE+dx*TILE_SIZE/2,2,y*TILE_SIZE+dz*TILE_SIZE/2),scale=(TILE_SIZE if dx==0 else 0.2,4,TILE_SIZE if dz==0 else 0.2),collider='box',parent=root)
    return root

class Enemy(Entity):
    def __init__(self,pos,etype=0):
        hp,dmg,spd,col=[(25,10,3,color.rgb(190,180,170)),(40,16,2.5,color.rgb(90,120,80)),(30,20,3.5,color.rgb(110,80,140))][etype]
        super().__init__(model='cube',color=col,position=pos,scale=(0.8,1.8,0.8),collider='box')
        self.max_hp,self.hp,self.damage,self.speed,self.attack_timer=hp,hp,dmg,spd,0
        enemies.append(self)

    def update(self):
        if game_state.dashing or not hasattr(player,'position'): return
        dir=player.position-self.position; dir.y=0
        if dir.length()>1.6: self.position+=dir.normalized()*self.speed*time.dt
        else:
            self.attack_timer-=time.dt
            if self.attack_timer<=0: game_state.hp-=self.damage; update_ui(); self.attack_timer=1

grid,rooms=generate_dungeon()
dungeon=build_dungeon(grid)
enemies=[]

start=rooms[0]
player=FirstPersonController(position=Vec3((start['x']+start['w']//2)*TILE_SIZE,1,(start['y']+start['h']//2)*TILE_SIZE),speed=PLAYER_SPEED)
player.cursor.visible,player.gravity=False,0

for room in rooms[2:]:
    for _ in range(random.randint(2,3)):
        ex,ez=(room['x']+random.randint(1,room['w']-1))*TILE_SIZE,(room['y']+random.randint(1,room['h']-1))*TILE_SIZE
        Enemy(Vec3(ex,1,ez),random.randint(0,2))

hp_text=Text(text=f'HP: {game_state.hp}/{game_state.max_hp}',position=(-0.85,0.45),scale=2,color=color.red)
floor_text=Text(text=f'Floor: {game_state.floor}',position=(-0.85,0.40),scale=2)
kills_text=Text(text=f'Kills: {game_state.kills}',position=(-0.85,0.35),scale=2,color=color.yellow)
cards_text=Text(text=f'Cards: {len(game_state.cards_owned)}',position=(-0.85,0.30),scale=2,color=color.cyan)

card_display=None

def update_ui():
    hp_text.text,kills_text.text,cards_text.text=f'HP: {max(0,game_state.hp)}/{game_state.max_hp}',f'Kills: {game_state.kills}',f'Cards: {len(game_state.cards_owned)}'
    if game_state.hp<=0:
        Text(text=f'DEFEATED\\nFloor: {game_state.floor} | Kills: {game_state.kills}',origin=(0,0),scale=3,color=color.red)
        application.pause()
    if game_state.kills>0 and game_state.kills%5==0 and not game_state.cards_owned:
        offer_card()

def offer_card():
    global card_display
    card=random.choice(cards)
    card_display=Text(text=f'CARD FOUND!\\n{card["name"]}\\n{card["desc"]}\\nPress E to take',origin=(0,0),scale=2,color=color.cyan)

def apply_card(card):
    game_state.cards_owned.append(card['id'])
    if 'dmg_mult' in card: game_state.dmg_mult*=card['dmg_mult']
    if 'spd_mult' in card: game_state.spd_mult*=card['spd_mult']
    if 'hp_bonus' in card: game_state.max_hp+=card['hp_bonus']; game_state.hp+=card['hp_bonus']
    if 'lifesteal' in card: game_state.lifesteal+=card['lifesteal']
    update_ui()

def update():
    game_state.attack_timer-=time.dt
    game_state.dash_timer-=time.dt
    if game_state.dashing:
        game_state.dash_time-=time.dt
        if game_state.dash_time<=0: game_state.dashing,player.speed=False,PLAYER_SPEED
    if mouse.left and game_state.attack_timer<=0 and not game_state.dashing:
        game_state.attack_timer=0.35*game_state.spd_mult
        for enemy in enemies[:]:
            if distance(enemy.position,player.position)<2.8:
                forward=Vec3(0,0,1).rotated((0,player.rotation_y,0))
                if forward.dot((enemy.position-player.position).normalized())>0.3:
                    dmg=int(game_state.base_dmg*game_state.dmg_mult)
                    enemy.hp-=dmg
                    if game_state.lifesteal: game_state.hp=min(game_state.max_hp,game_state.hp+int(dmg*game_state.lifesteal))
                    if enemy.hp<=0: game_state.kills+=1; update_ui(); enemies.remove(enemy); destroy(enemy)
    if held_keys['space'] and game_state.dash_timer<=0 and not game_state.dashing:
        game_state.dashing,game_state.dash_time,game_state.dash_timer,player.speed=True,0.18,0.55,28

def input(key):
    global card_display
    if key=='e' and card_display:
        card=random.choice(cards)
        apply_card(card)
        destroy(card_display)
        card_display=None

DirectionalLight(y=2,z=3); AmbientLight(color=color.rgb(20,20,25)); Sky(color=color.rgb(8,8,12))
Text(text='WASD: Move | Mouse: Look | LMB: Attack | Space: Dash | E: Take Card',position=(0,-0.45),origin=(0,0),scale=1.3)
app.run()

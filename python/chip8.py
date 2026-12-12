from pathlib import Path
import sys
import pygame
import random
import time


main = Path(__file__).parent.parent


mem=[0] * 4096 # total memory bytes

display_x=64 #display width
display_y=32 #display height
screen=[0] * 2048
deLay=0 #timer value
S_deLay=0 #sound timer value
start_time = time.time() # init timer


counter = 0x200
i = 0x00 #pointer

stack = [0] * 16
istack = 0 #pointer for the stack
reg = [0] * 16

rdADD= 0x200 # read start adress
fsADD= 0x050 # fonts start address
fonts = [
    0xF0, 0x90, 0x90, 0x90, 0xF0, # 0
    0x20, 0x60, 0x20, 0x20, 0x70, # 1
    0xF0, 0x10, 0xF0, 0x80, 0xF0, # 2
    0xF0, 0x10, 0xF0, 0x10, 0xF0, # 3
    0x90, 0x90, 0xF0, 0x10, 0x10, # 4
    0xF0, 0x80, 0xF0, 0x10, 0xF0, # 5
    0xF0, 0x80, 0xF0, 0x90, 0xF0, # 6
    0xF0, 0x10, 0x20, 0x40, 0x40, # 7
    0xF0, 0x90, 0xF0, 0x90, 0xF0, # 8
    0xF0, 0x90, 0xF0, 0x10, 0xF0, # 9
    0xF0, 0x90, 0xF0, 0x90, 0x90, # A
    0xE0, 0x90, 0xE0, 0x90, 0xE0, # B
    0xF0, 0x80, 0x80, 0x80, 0xF0, # C
    0xE0, 0x90, 0x90, 0x90, 0xE0, # D
    0xF0, 0x80, 0xF0, 0x80, 0xF0, # E
    0xF0, 0x80, 0xF0, 0x80, 0x80  # F 
]

# 123C 456D 789E A0BF -> 1234 QWER ASDF ZXCV 
kbkeys = [
    pygame.K_x, pygame.K_1, pygame.K_2, pygame.K_3,
    pygame.K_q, pygame.K_w, pygame.K_e, pygame.K_a,
    pygame.K_s, pygame.K_d, pygame.K_z, pygame.K_c,
    pygame.K_4, pygame.K_r, pygame.K_f, pygame.K_v
] # 0-F | x-v
oc_starts = False
held_key = None
kb_stats = [0] * 16
last_kp = 0


def apply_fonts():
    for idx, val in enumerate(fonts, start=fsADD): # font indexer in memory
        mem[idx] = val

def opcode(instr): # Opcode identifier
    instr >>= 12
    instr &= 0xF
    return instr

def regX(rgs): # register value location depends on the opcode
    rgs >>= 8
    rgs &= 0xF
    return rgs

def regY(rgs): # register value location depends on the opcode
    rgs >>= 4
    rgs &= 0xF    
    return rgs

def N(data): # mask last nibble
    data &= 0xF
    return data

def NN(data): # mask last 2 nibbles
    data &= 0xFF
    return data

def NNN(data): # mask last 3 nibbles
    data &= 0xFFF
    return data

def loc_calc_in_1D(x,y): 
    return x + display_x*y

def six_eyes(value_in_hex):
    r1 = opcode(value_in_hex)
    r2 = regX(value_in_hex)
    r3 = regY(value_in_hex)
    r4 = N(value_in_hex)
    r5 = NN(value_in_hex)
    r6 = NNN(value_in_hex)

    return r1,r2,r3,r4,r5,r6

def read():
    global f_path, sound_found
    while True:
        rom_found = False
        tput = input("ROM name: ")
        file_path = main / "ROM" / (tput + ".ch8")
        if file_path.is_file():
            rom_found = True
        sput = input("sound file (wav or ogg or mp3 preferebly): ")
        sound_found = False
        for i in ["wav","ogg","mp3"]:
            f_path = main / "sound" / (sput + "." + i)
            if f_path.is_file():
                sound_found = True
                break
        if sound_found and rom_found:
            break
        elif sound_found and not rom_found:
            print("Rom not found check the name again")
        elif not sound_found and rom_found:
            a = input("your rom is loaded but mute, wanna continue? (y/n) :")
            if a.lower() == "y":
                break
            elif a.lower() == "n":
                print("write carefully")
        else:
            print("Need a new keyboard?")
        
    size = file_path.stat().st_size
    if size > 3584:
        sys.exit("Error 67 ROM too large")
    else:
        data = file_path.read_bytes()
        for idx, val in enumerate(data, start=rdADD):
            mem[idx] = val
        print("reading done")

def fetch(n):
    cnt = mem[n]
    cnt = cnt << 8
    cnt = cnt | mem[n+1]
    return cnt

def decode(value):

    global screen, counter, i ,reg, istack, stack, kbkeys, last_kp, deLay, S_deLay, fsADD, mem, oc_starts, held_key

    if value == 0x00e0:
        screen = [0] * 2048
    elif value == 0x00EE:
        istack -= 1
        counter = stack[istack]
        stack[istack] = 0
    else:
        match six_eyes(value)[0]:

            case 1: # moves the counter to the NNN location of memory
                counter = six_eyes(value)[5]
            
            case 6: # writes in the register X the value NN
                reg[six_eyes(value)[1]] = six_eyes(value)[4]
            
            case 7: # adds to the register X the value NN
                reg[six_eyes(value)[1]] += six_eyes(value)[4]
                reg[six_eyes(value)[1]] %= 256
            
            case 0xA: # moves i to the NNN location in memory
                i = six_eyes(value)[5]
            
            case 0xD: # specifies location in registers X, Y with the height of N to draw i  
                reg[0xF]=0
                start_x = reg[six_eyes(value)[1]] % display_x # defining the start on the horizontal vector
                start_y = reg[six_eyes(value)[2]] % display_y # defining the start on the vertical vector
                OFx = max(0, start_x + 8 - display_x)
                OFy = max(0, start_y + six_eyes(value)[3] - display_y)
                for y in range(six_eyes(value)[3] - OFy):
                    for x in range(8 - OFx):
                        current_pixel = screen[loc_calc_in_1D((start_x+x),(start_y+y))]   # for the if statement
                        screen[loc_calc_in_1D((start_x+x),(start_y+y))] ^= (mem[i+y] >> 7-x) & 0x1     # XOR with the shifted byte isnide i location in memory by x which is the turn of columns it reached that moment      
                        if (current_pixel == 1) and (((mem[i+y] >> 7-x) & 0x1) == 1):
                            reg[0xF] = 1 # tells collision flag that it happened (the collision)

            case 0x2: # handeling the stack 16 bytes only
                if istack <= 15:
                    stack[istack] = counter
                    istack += 1
                    counter = six_eyes(value)[5]
                else:
                    print("error of stack memory")
                  
            case 0x3: # skips if the value in vx == NN
                if reg[six_eyes(value)[1]] == six_eyes(value)[4]:
                    counter +=2
           
            case 0x4: # skips if the value in vx != NN
                if reg[six_eyes(value)[1]] != six_eyes(value)[4]:
                    counter +=2
            
            case 0x5: # skips if vx == vy
                if reg[six_eyes(value)[1]] == reg[six_eyes(value)[2]]:
                    counter +=2
            
            case 0x9: # skips if vx != vy
                if reg[six_eyes(value)[1]] != reg[six_eyes(value)[2]]:
                    counter +=2
            
            case 0x8: # arithmitic and logical operations... VY must remain unharmed
                flag = 0
                match six_eyes(value)[3]:
                    case 0 : #puts the value of vy inside vx
                        reg[six_eyes(value)[1]] = reg[six_eyes(value)[2]]
                    
                    case 1 : # bitwise OR between vx and vy and puts the value in vx
                        reg[six_eyes(value)[1]] |= reg[six_eyes(value)[2]]
                    
                    case 2 : # bitwise AND between vx and vy and puts the value in vx
                        reg[six_eyes(value)[1]] &= reg[six_eyes(value)[2]]
                    
                    case 3 : # bitwise XOR between vx and vy and puts the value in vx
                        reg[six_eyes(value)[1]] ^= reg[six_eyes(value)[2]]
                    
                    case 4 : # adds to vx the value vy and flags vf when overflowed
                        reg[six_eyes(value)[1]] += reg[six_eyes(value)[2]]
                        if reg[six_eyes(value)[1]] > 255:
                            flag = 1
                        else: flag = 0
                        reg[six_eyes(value)[1]] %= 256
                        reg[0xF] = flag
                    
                    case 5 : # subtracts vy from vx, value stored in vx , vf is flagged if vx is bigger
                        if reg[six_eyes(value)[1]] >= reg[six_eyes(value)[2]]:
                            flag = 1
                        else: flag = 0
                        reg[six_eyes(value)[1]] = (reg[six_eyes(value)[1]] - reg[six_eyes(value)[2]])%256
                        reg[0xF] = flag
                    
                    case 7 : # subtracts vx from vy, value stored in vx , vf is flagged if vx is bigger
                        if reg[six_eyes(value)[2]] >= reg[six_eyes(value)[1]]:
                            flag = 1
                        else: flag = 0
                        reg[six_eyes(value)[1]] = (reg[six_eyes(value)[2]] - reg[six_eyes(value)[1]])%256
                        reg[0xF] = flag

                    case 6 : # shifts vx to the right , last bit value sent to vf
                        flag = reg[six_eyes(value)[1]] & 0x1
                        reg[six_eyes(value)[1]] >>= 1
                        reg[0xF] = flag                 

                    case 0xE: # shifts vx to the left, last bit value sent to vf
                        flag = (reg[six_eyes(value)[1]] & 0x80) >> 7
                        reg[six_eyes(value)[1]] <<= 1
                        reg[six_eyes(value)[1]] &= 0xFF
                        reg[0xF] = flag

            case 0xB: # jumps with extra steps from V0
                counter = six_eyes(value)[5] + reg[0x0]

            case 0xC: # randomizer
                reg[six_eyes(value)[1]] = random.getrandbits(8) & six_eyes(value)[4]
            
            case 0xE: # Skip with key condition
                match six_eyes(value)[4]:
                    case 0x9E:
                        if pygame.key.get_pressed()[kbkeys[reg[six_eyes(value)[1]]]]:
                            counter += 2
                        else: pass
                    
                    case 0xA1:
                        if not pygame.key.get_pressed()[kbkeys[reg[six_eyes(value)[1]]]]:
                            counter += 2
                        else: pass

            case 0xF:

                match six_eyes(value)[4]:
                    
                    case 0x07:
                        reg[six_eyes(value)[1]] = deLay
                    
                    case 0x15:
                        deLay = reg[six_eyes(value)[1]]
                    
                    case 0x18:
                        S_deLay = reg[six_eyes(value)[1]]
                    
                    case 0x1E:
                        i += reg[six_eyes(value)[1]]
                        if i > 0x0FFF:
                            reg[0xF] = 1
                        else: reg[0xF] = 0
                        i %= 0x1000

                    case 0x0A:
                        if not oc_starts:
                            oc_starts = True
                            last_kp = None
                            counter -= 2
                        elif held_key is None:
                            if last_kp is not None:
                                held_key = last_kp
                                last_kp = None
                            counter -= 2
                        elif kb_stats[held_key] == 1:
                            counter -= 2
                        else:
                            reg[six_eyes(value)[1]] = held_key
                            held_key = None
                            oc_starts = False

                    case 0x29:
                        i = fsADD + ((reg[six_eyes(value)[1]] & 0xF) * 5)

                    case 0x33:
                        power = 100
                        for n in range(3):
                            mem[i + n] = (reg[six_eyes(value)[1]] // power) % 10
                            power //= 10

                    case 0x55:
                        for x in range(six_eyes(value)[1] + 1):
                            mem[i + x] = reg[x]
                    
                    case 0x65:
                        for x in range(six_eyes(value)[1] + 1):
                            reg[x] = mem[i+x]

            case _:
                print("Achivement unlocked : opcode not found! ")

running = False

def wakey():
    global window, running, counter, last_kp, _SCALE, deLay, S_deLay, instime_counter, time_counter,sound, sound_channel
    
    pygame.mixer.pre_init()
    pygame.mixer.init()

    apply_fonts()
    read()
    if sound_found:
        sound = pygame.mixer.Sound(f_path)
        sound_channel = None
    else:
        sound = None

    """
    screen and window setup

    """
    pygame.init()
    window = pygame.display.set_mode((640,320))
    pygame.display.set_caption("CHIP-8 Emulator")
    _SCALE = 10
    running = True

    deLay=0
    S_deLay=0 
    instime_counter = 0
    time_counter = 0

    counter = rdADD
    last_kp = None

wakey()

while running :

    current_t = time.time()
    elapsed_t = current_t - start_time
    elapsed_t = min(elapsed_t, 0.1)
    start_time = current_t

    time_counter += elapsed_t
    instime_counter += elapsed_t

    while time_counter >= 1/60:
        time_counter -= 1/60

        if deLay > 0:
            deLay -= 1
        if S_deLay > 0:
            if sound is not None:
                if sound_channel is None or not sound_channel.get_busy():
                    sound_channel = sound.play(loops=-1)
            S_deLay -= 1
        else:
            if sound is not None:
                if sound_channel is not None:
                    sound_channel.stop()
                    sound_channel = None

    while instime_counter >= 1/700: # Fetch and execute one CHIP-8 instruction
        instime_counter -= 1/700


        instruction = fetch(counter)
        counter +=2
        decode(instruction)
        
    
    # proccess
    for events in pygame.event.get():
        if events.type == pygame.QUIT :
            running = False
        # handels keyboard stats
        elif events.type == pygame.KEYDOWN:
            if events.key in kbkeys:
                kb_stats[kbkeys.index(events.key)] = 1
                last_kp = kbkeys.index(events.key) # location of the last key was pressed
        elif events.type == pygame.KEYUP:
            if events.key in kbkeys:
                kb_stats[kbkeys.index(events.key)] = 0


    # render
    window.fill((0, 0, 0))

    for y in range(display_y):
        for x in range(display_x):
            if screen[y * display_x + x] == 1:
                pygame.draw.rect(window, (255, 255, 255), (x*_SCALE, y*_SCALE, _SCALE, _SCALE))

    # present
    pygame.display.flip()
    
pygame.quit()

from pathlib import Path
import sys
import pygame
import random


main = Path(__file__).parent.parent / "ROM"


mem=[0] * 4096 # total memory bytes

display_x=64 #display width
display_y=32 #display height
screen=[0] * 2048
deLay=0 #timer value
S_deLay=0 #sound timer value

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
kb_stats = [0] * 16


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
    while True:
        tput = input("ROM name: ")
        file_path = main / (tput + ".ch8")
        if file_path.is_file():
            break
        print("Error 404 file not found")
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

    global screen, counter, i ,reg, istack, stack, kbkeys, deLay, S_deLay, events, fsADD, mem

    if value == 0x00e0:
        screen = [0] * 2048
    elif value == 0x00EE:
        counter = stack[istack]
        stack[istack] = 0
        istack -= 1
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
                stack[istack] = counter
                istack += 1
                counter = six_eyes(value)[5]
            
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
            
            case 0x8: # arithmitic and logical operations
                match six_eyes(value)[3]:
                    case 0 :
                        reg[six_eyes(value)[1]] = reg[six_eyes(value)[2]]
                    
                    case 1 :
                        reg[six_eyes(value)[1]] |= reg[six_eyes(value)[2]]
                    
                    case 2:
                        reg[six_eyes(value)[1]] &= reg[six_eyes(value)[2]]
                    
                    case 3:
                        reg[six_eyes(value)[1]] ^= reg[six_eyes(value)[2]]
                    
                    case 4:
                        reg[six_eyes(value)[1]] += reg[six_eyes(value)[2]]
                        if reg[six_eyes(value)[1]] > 255:
                            reg[0xF] = 1
                        else: reg[0xF] = 0
                        reg[six_eyes(value)[1]] %= 256
                    
                    case 5:
                        if reg[six_eyes(value)[1]] >= reg[six_eyes(value)[2]]:
                            reg[0xF] = 1
                        else: reg[0xF] = 0

                        reg[six_eyes(value)[1]] -= reg[six_eyes(value)[2]]
                        reg[six_eyes(value)[1]] = abs(reg[six_eyes(value)[1]])
                    
                    case 7:
                        if reg[six_eyes(value)[2]] >= reg[six_eyes(value)[1]]:
                            reg[0xF] = 1
                        else: reg[0xF] = 0
                        reg[six_eyes(value)[1]] = reg[six_eyes(value)[2]] - reg[six_eyes(value)[1]]
                        reg[six_eyes(value)[1]] = abs(reg[six_eyes(value)[1]])

                    case 6:
                        reg[six_eyes(value)[1]] = reg[six_eyes(value)[2]]
                        reg[0xF] = reg[six_eyes(value)[1]] & 0x1
                        reg[six_eyes(value)[1]] >>= 1

                    case 0xE:
                        reg[six_eyes(value)[1]] = reg[six_eyes(value)[2]]
                        reg[0xF] = (reg[six_eyes(value)[1]] & 0x80) >> 7
                        reg[six_eyes(value)[1]] <<= 1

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
                        iskey_ped = False
                        for kstate in kb_stats:
                            if  kstate == 1:
                                iskey_ped = True
                                break
                        if not iskey_ped:
                            counter -= 2

                    case 0x29:
                        i = fsADD + (reg[six_eyes(value)[1]] * 5)

                    case 0x33:
                        power = 100
                        for n in range(3):
                            mem[i + n] = reg[six_eyes(value)[4]] // int(power)
                            power /= 10
            case _:
                print("Error no command found") 


apply_fonts()
read()

"""
screen and window setup

"""
pygame.init()
window = pygame.display.set_mode((640,320))
pygame.display.set_caption("CHIP-8 Emulator")
_SCALE = 10
running = True

counter = rdADD

while running :
    # proccess
    for events in pygame.event.get():
        if events.type == pygame.QUIT :
            running = False


        # handels keyboard stats
        elif events.type == pygame.KEYDOWN:
            if events.key in kbkeys:
                kb_stats[kbkeys.index(events.key)] = 1

        elif events.type == pygame.KEYUP:
            if events.key in kbkeys:
                kb_stats[kbkeys.index(events.key)] = 0
    
    

    # update
    instruction = fetch(counter)
    counter +=2
    decode(instruction)

    # render
    window.fill((0, 0, 0))

    for y in range(display_y):
        for x in range(display_x):
            if screen[y * display_x + x] == 1:
                pygame.draw.rect(window, (255, 255, 255), (x*_SCALE, y*_SCALE, _SCALE, _SCALE))

    # present
    pygame.display.flip()
    

pygame.quit()

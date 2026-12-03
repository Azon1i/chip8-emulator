from pathlib import Path
import sys
import pygame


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

keyboard_codespace = [45,2,3,4,16,17,18,30,31,32,44,46,5,19,33,47] #the codespace for keys which are 123C 456D 789E A0BF -> 1234 QWER ASDF ZXCV 

def apply_fonts():
    for idx, val in enumerate(fonts, start=fsADD): # font indexer in memory
        mem[idx] = val

def frstn(instr): # first nibble instruction
    instr >>= 12
    instr &= 0xF
    return instr

def scndn(rgs): # second nibble register
    rgs >>= 8
    rgs &= 0xF
    return rgs

def thrdn(rgs): # third nibble register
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
    r1 = frstn(value_in_hex)
    r2 = scndn(value_in_hex)
    r3 = thrdn(value_in_hex)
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

    global screen, counter, i ,reg

    if value == 0x00e0:
        screen = [0] * 2048
    else:
        match six_eyes(value)[0]:

            case 1: # moves the counter to the NNN location of memory
                counter = six_eyes(value)[5]
            
            case 6: # writes in the register X the value NN
                reg[six_eyes(value)[1]] = six_eyes(value)[4]
            
            case 7: # adds to the register X the value NN
                reg[six_eyes(value)[1]] += six_eyes(value)[4]
                reg[six_eyes(value)[1]] %= 256
            
            case 0xa: # moves i to the NNN location of ..... i don't know fr 
                i = six_eyes(value)[5]
            
            case 0xd: # specifies location in registers X, Y with the height of N to draw i  
                reg[0xF]=0  
                for y in range(six_eyes(value)[3]):
                    for x in range(8):
                        current_pixel = screen[loc_calc_in_1D(reg[six_eyes(value)[1]]+x,reg[six_eyes(value)[2]]+y)]   # for the if statement
                        screen[loc_calc_in_1D(reg[six_eyes(value)[1]]+x,reg[six_eyes(value)[2]]+y)] ^= (mem[i+y] >> 7-x) & 0x1     # XOR with the shifted byte isnide i box on memory with by x which is the turn of columns it reached that moment      
                        if (current_pixel == 1) and (((mem[i+y] >> 7-x) & 0x1) == 1):
                            reg[0xF] = 1 # tells collision flag that it happened (the collision)

            case _:
                print("Error no command found")

# def repeat(value1):
#     f = fetch(value1)
#     value1 +=2
#     decode(f)
#     return value1
# lost = [0x00e0, 0x1234, 0x6A2F, 0x7001, 0xA123, 0xD123, 0x8FA9]

# for i in lost:
#    decode(i)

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
    
    

    # update

    # render
    window.fill((0, 0, 0))

    for y in range(display_y):
        for x in range(display_x):
            if screen[y * 64 + x] == 1:
                pygame.draw.rect(window, (255, 255, 255), (x* 10, y*10, 10, 10))

    # present
    pygame.display.flip()
    f = fetch(counter)
    counter +=2
    decode(f)

pygame.quit()

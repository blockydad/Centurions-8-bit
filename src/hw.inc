; Atari 800XL hardware and OS locations used by the engine.

; --- OS vectors in RAM ---
VDSLST   = $0200    ; display list interrupt vector

; --- OS shadow registers (copied to hardware by the OS vertical blank) ---
RTCLOK2  = $14      ; frame counter, low byte
SDMCTL   = $022F    ; DMA control shadow
SDLSTL   = $0230    ; display list pointer shadow (2 bytes)
GPRIOR   = $026F    ; priority shadow
STICK0   = $0278    ; joystick 0 directions (active low: 1=up 2=down 4=left 8=right)
STRIG0   = $0284    ; joystick 0 trigger (0 = pressed)
PCOLR0   = $02C0    ; player colors 0-3
PCOLR1   = $02C1
PCOLR2   = $02C2
PCOLR3   = $02C3
COLOR0   = $02C4    ; playfield 0-3, background
COLOR1   = $02C5
COLOR2   = $02C6
COLOR3   = $02C7
COLOR4   = $02C8
CHBAS    = $02F4    ; character set page shadow
CH       = $02FC    ; last key pressed (keyboard code; $FF = none)

; --- GTIA ---
HPOSP0   = $D000
HPOSP1   = $D001
HPOSP2   = $D002
HPOSP3   = $D003
HPOSM0   = $D004
HPOSM1   = $D005
HPOSM2   = $D006
HPOSM3   = $D007
SIZEP0   = $D008
SIZEP1   = $D009
SIZEP2   = $D00A
SIZEP3   = $D00B
SIZEM    = $D00C
COLPM0   = $D012
COLPM1   = $D013
COLPM2   = $D014
COLPM3   = $D015
COLPF0   = $D016
COLPF1   = $D017    ; (mode 2 text: its luminance)
COLPF2   = $D018    ; (mode 2 text: its background)
COLPF3   = $D019
COLBK    = $D01A
PRIOR    = $D01B
GRACTL   = $D01D

; --- ANTIC ---
PMBASE   = $D407
DMACTL   = $D400    ; (the OS copies SDMCTL here each vertical blank)
DLISTL   = $D402
DLISTH   = $D403
CHBASE   = $D409
WSYNC    = $D40A
CONSOL   = $D01F    ; (write) bit 3: the console speaker (the key click)
VCOUNT   = $D40B    ; scanline / 2
NMIEN    = $D40E

; --- POKEY ---
AUDF1    = $D200
AUDC1    = $D201    ; bit 4 set: volume only (bits 0-3 go straight out: samples)
AUDCTL   = $D208
RANDOM   = $D20A    ; (read) POKEY's random number generator
SKCTL    = $D20F    ; serial port / keyboard control (3: normal keyboard, no two-tone)
SSKCTL   = $0232    ; ...the OS's copy

; --- OS vectors ---
SETVBV   = $E45C    ; A=7 deferred VBI, X=hi, Y=lo
XITVBV   = $E462    ; end of deferred VBI

; SEKTOR 07 / BLACKOUT. Four-screen MMC3, NTSC.
.segment "HEADER"
.byte "NES",$1a,16,2,$48,0
.segment "STREAM"
.incbin "data/stream.bin"
.segment "LEVELS"
.incbin "data/world.bin"
.segment "MID"
.incbin "data/mid.bin"
.segment "PAGES"
.incbin "data/pages.bin"
.segment "CHR"
.incbin "data/art.chr"

; R6 switches strips ($8000), R7 keeps the current level mapped ($A000).
LEVEL_BANK=23
MID_BANK=26
PAGE_BANK=29
refs=$a000
routes=$b000
los=$b200
spawn=$b800
num=$b801
nmed=$b802
nexits=$b803
positions=$b810
armour=$b820
healing=$b830
exits=$b840
mapX=$b850
mapY=$b890
mapPage=$bc00
CELLS=64
ptr = $00
cell = $02
angle = $03                 ; left edge in px, north = 0
quadrant = $04
front = $05                 ; bit 1 of PPUCTRL
shownX = $06
shownCtrl = $07
pad = $08
tick = $09
ready = $0a                 ; 0 idle, 1 single strip, 2 pair, 3 scroll only
publish = $0b
target = $0c
strip = $0d
count = $0e
slot = $0f
stepDir = $10
cooldown = $11
oldpad = $12
addrHi = $13
addrLo = $14
countStrip = $15
data = $0300
adr = $03d0                 ; two sets of 10 high/low pairs

mode=$16                  ; title / briefing / combat / map / defeat / win
level=$17
hard=$18
hp=$19
emp=$1a
remain=$1b
held=$1c
fire=$1d
ouch=$1e
burst=$1f
blastX=$20
enemy=$21
ex=$22
esize=$23
best=$24
clock=$25
damage=$26
cool=$27
mask=$28
oam=$29
sx=$2a
sy=$2b
first=$2c
tint=$2d
width=$2e
height=$2f
idx=$30
dx=$31
lo=$32
hi=$33
fireType=$34
phase=$35
wave=$36
noise=$37
sfx=$38
timer=$39
seconds=$3a
minutes=$3b
note=$3c
beat=$3d
rhythm=$3e
bonus=$3f
hit=$40
lift=$41
bob=$42
warning=$43
lastEnemy=$44
lit=$45
gunY=$46
blink=$47
pending=$48
died=$49
facing=$4a
alert=$4b
win=$4c
levelTimer=$4d
temp=$4e
turnAge=$51
steer=$52
goingTo=$53
nextMid=$54
onMid=$55
sharedStart=$56
mapRequest=$57
edgesPhase=$58
midRefs=$0600
midSight=$0640
.exportzp onMid, nextMid, steer, turnAge, shownCtrl, shownX, ready, front
attacks=$0500
hearts=$0510
kits=$0520
line=$0540
.exportzp mode, level, hard, hp, emp, remain, cell, angle, quadrant, fire, burst, enemy, ex, best, damage, seconds, minutes, alert

.segment "TABLES"
hud: .incbin "data/hud.bin"
colors: .incbin "data/pal.bin"
reflo:
.repeat CELLS,i
    .byte <(refs+64*i)
.endrepeat
refhi:
.repeat CELLS,i
    .byte >(refs+64*i)
.endrepeat
offsetlo:
.repeat 80,i
    .byte <($8000+102*i)
.endrepeat
offsethi:
.repeat 80,i
    .byte >($8000+102*i)
.endrepeat
.segment "CODE"
reset:
    sei
    cld
    ldx #$ff
    txs
    inx
    stx $2000
    stx $2001
    stx $4010
    stx $4015
    stx $e000
    lda #$40
    sta $4017
    bit $2002
:   bit $2002
    bpl :-
    txa
:   sta $00,x
    inx
    bne :-
:   bit $2002
    bpl :-
    lda #$0f
    sta $4015
    lda #8
    sta $4001
    sta $4005
    lda #$30
    sta $4000
    sta $4004
    sta $400c
    jsr hide
    jmp title

; Enter a screen with the PPU off. The mapper IRQ is rearmed only in combat.
blank:
    sei
    lda #0
    sta $e000
    sta $2000
    sta $2001
    sta ready
    sta steer
    sta turnAge
    sta onMid
    sta nextMid
    sta mapRequest
    sta shownX
    sta front
    sta oam
    sta mask
    ldx #7
:   stx $8000
    lda initBanks,x
    sta $8001
    dex
    bpl :-
    lda #7
    sta $8000
    lda level
    clc
    adc #LEVEL_BANK
    sta $8001
    lda #6
    sta $8000
    jsr hide
    bit $2002
    lda #$3f
    sta $2006
    lda #0
    sta $2006
    lda mode
    cmp #2
    bne :+
    lda level
    .repeat 5
      asl
    .endrepeat
    tax
    jmp loadPal
:   ldx #0
loadPal:
    ldy #32
:   lda colors,x
    sta $2007
    inx
    dey
    bne :-
    rts
show:
    bit $2002
:   bit $2002
    bpl :-
    jsr dma
    jsr scroll
    cli
    jmp idle

title:
    lda #0
    sta level
    sta mode
    sta sfx
    jsr blank
    lda #0
    sta $8000
    lda #8
    sta $8001
    lda #1
    sta $8000
    lda #10
    sta $8001
    lda #6
    sta $8000
    lda #$88
    sta shownCtrl
    lda #0
    jsr page
    jsr cursor
    jmp show
page:
    asl
    asl
    ora #$80
    sta ptr+1
    lda #PAGE_BANK
    sta $8001
    jmp upload
upload:
    lda #$20
    sta $2006
    lda #0
    sta $2006
    sta ptr
    tay
    ldx #4
:   lda (ptr),y
    sta $2007
    iny
    bne :-
    inc ptr+1
    dex
    bne :-
    rts
cursor:
    ldx hard
    lda cursorX,x
    sta $0203
    lda #203
    sta $0200
    lda #111
    sta $0201
    lda #1
    sta $0202
    rts
cursorX: .byte 68,141

brief:
    lda #1
    sta mode
    jsr blank
    lda #$98
    sta shownCtrl
    lda level
    clc
    adc #3
    jsr page
    jmp show
pause:
    lda #3
    sta mode
    jsr blank
    lda #$98
    sta shownCtrl
    lda #$bc
    sta ptr+1
    jsr upload
    ldx cell
    lda #2
    sta tint
    lda angle
    clc
    adc #64
    lda quadrant
    adc #0
    asl
    ldy angle
    cpy #64
    bcc :+
    cpy #192
    bcs :+
    ora #1
:   and #7
    ora #224
    jsr marker
    ldy #0
:   lda hearts,y
    beq :+
    ldx positions,y
    lda #1
    sta tint
    lda #112
    jsr marker
:   iny
    cpy num
    bcc :--
    ldy #0
:   lda kits,y
    bne :+
    ldx healing,y
    lda #3
    sta tint
    lda #114
    jsr marker
:   iny
    cpy nmed
    bcc :--
    jmp show
marker:
    sta first
    stx idx
    sty temp
    lda mapX,x
    sta sx
    lda mapY,x
    sta sy
    lda #1
    jsr square
    ldy temp
    ldx idx
    rts
result:
    jsr blank
    lda #$98
    sta shownCtrl
    lda mode
    sec
    sbc #3
    jsr page
    lda #$22
    sta $2006
    lda #$f1
    sta $2006
    lda minutes
    jsr digits
    lda #186
    sta $2007
    lda seconds
    jsr digits
    jmp show
digits:
    ldx #176
:   cmp #10
    bcc :+
    sbc #10
    inx
    bne :-
:   stx $2007
    ora #176
    sta $2007
    rts

startLevel:
    lda spawn
    sta cell
    lda num
    sta remain
    lda #9
    sta hp
    lda #2
    sta emp
    lda #0
    sta angle
    sta quadrant
    sta fire
    sta ouch
    sta burst
    sta damage
    sta bonus
    sta alert
    sta hit
    sta lift
    sta blink
    sta cooldown
    sta died
    ldx #7
:   lda armour,x
    sta hearts,x
    lda #0
    sta kits,x
    dex
    bpl :-
    lda #$ff
    sta lastEnemy
resume:
    lda #2
    sta mode
    jsr blank
    .repeat 2,ring
        lda #($23+8*ring)
        sta $2006
        ldx #0
        stx $2006
:       lda hud,x
        sta $2007
        inx
        cpx #192
        bne :-
        lda #($23+8*ring)
        sta $2006
        lda #$f0
        sta $2006
:       lda hud,x
        sta $2007
        inx
        cpx #208
        bne :-
        lda #($27+8*ring)
        sta $2006
        ldx #0
        stx $2006
        txa
:       sta $2007
        inx
        cpx #32
        bne :-
    .endrepeat
    lda #0
    sta slot
    sta target
    lda #4
    sta $2000
    jsr firstStrip
    sta strip
    lda #9
    sta count
:   jsr stage
    jsr writeFirst
    jsr advance
    dec count
    bne :-
    lda quadrant
    and #1
    ora #$88
    sta shownCtrl
    lda angle
    sta shownX
    jsr targeting
    jsr status
    jsr paint
    jmp show

readPad:
    lda pad
    sta oldpad
    lda #1
    sta $4016
    sta pad
    lsr
    sta $4016
:   lda $4016
    lsr
    rol pad
    bcc :-
    lda oldpad
    eor #255
    and pad
    sta held
    rts
idle:
    lda tick
:   cmp tick
    beq :-
pollNow:
    jsr readPad
    lda mode
    cmp #2
    beq playing
    cmp #3
    bne :+
    lda tick
    and #$10
    beq :+
    lda #3
    sta $0202
    bne menu
:   lda #2
    ldx mode
    cpx #3
    bne :+
    sta $0202
:   cpx #0
    bne menu
    lda held
    and #$20
    beq menu
    lda hard
    eor #1
    sta hard
    jsr cursor
    lda #3
    jsr sound
menu:
    lda held
    and #$90
    beq idle
    lda #3
    jsr sound
    lda mode
    bne :+
    sta seconds
    sta minutes
    sta timer
    jmp brief
:   cmp #1
    bne :+
    jmp startLevel
:   cmp #3
    bne :+
    jmp resume
:   cmp #4
    bne :+
    jmp startLevel
:   jmp title

playing:
    lda died
    beq pauseCheck
    dec died
    beq :+
    jmp idle
:
    lda #4
    sta mode
    jmp result
pauseCheck:
    lda held
    ora mapRequest
    and #$10
    beq :+
    jmp pause
:   jsr steerInput
    jsr combat
    jsr paint
    jsr status
    lda remain
    ora burst
    bne notClear
    ldx nexits
:   dex
    bmi notClear
    lda exits,x
    cmp cell
    bne :-
    lda #3
    jsr sound
    inc level
    lda level
    cmp #3
    bcs :+
    jmp brief
:   dec level
    lda #5
    sta mode
    jmp result
notClear:
    lda died
    bne waitLoop
    lda pad
    and #$20
    beq normal
    lda pad
    and #3
    beq normal
    lda pad
    and #1
    beq :+
    lda #$80
    bne strafe
:   lda #$40
strafe:
    sta facing
    lda oldpad
    cmp pad
    bne doStep
    dec cooldown
    bpl waitLoop
    jmp doStep
normal:
    lda pad
    and #$0c
    beq turnJump
    sta facing
    eor oldpad
    and #$0c
    bne doStep
    dec cooldown
    bpl turnJump
    jmp doStep
waitLoop:
    jmp idle
turnJump:
    jmp turn
doStep:
    ; Ten transfer frames + two cooldown frames preserve the walking pace.
    lda #2
    sta cooldown
    ; Quantize only the direction of travel, to the nearest 45 degrees.
    lda angle
    clc
    adc #64
    lda quadrant
    adc #0
    asl
    ldx angle
    cpx #64
    bcc :+
    cpx #192
    bcs :+
    ora #1
:   sta stepDir
    lda facing
    and #8
    bne forward
    lda facing
    and #4
    beq :+
    lda #4
    bne relative
:   lda facing
    and #$40
    beq :+
    lda #6
    bne relative
:   lda #2
relative:
    clc
    adc stepDir
    sta stepDir
forward:
    lda stepDir
    and #7
    sta stepDir
    lda cell
    and #31
    asl
    asl
    asl
    ora stepDir
    tax
    lda cell
    cmp #32
    bcs :+
    lda routes,x
    jmp checkCell
:   lda routes+256,x
checkCell:
    cmp cell
    beq turn
    ldx num
:   dex
    bmi :+
    cmp positions,x
    bne :-
    ldy hearts,x
    bne turn
    jmp changeCell
:   jmp changeCell
turn:
    lda steer
    bne :+
    jmp idle
:   lda #1
    sta publish
    lda front
    sta target
    lda steer
    bpl :+
    eor #255
    clc
    adc #1
    sta stepDir
    jmp left
:   sta stepDir
    ; Advance right edge. Column at offset 256 becomes visible on
    ; moving from scroll 0 to 1, then 32 to 33, and so on.
    lda angle
    and #31
    sta count
    lda angle
    clc
    adc stepDir
    sta angle
    bcc :+
    inc quadrant
:   lda count
    beq rightEdge
    clc
    adc stepDir
    cmp #33
    bcc fine
rightEdge:
    jsr firstStrip
    clc
    adc #8
    and #31
    jmp edge
left:
    lda angle
    and #31
    sta count
    lda angle
    sec
    sbc stepDir
    sta angle
    bcs :+
    dec quadrant
:   lda count
    cmp stepDir
    bcs fine
    jsr firstStrip
edge:
    sta strip
    lda #0
    sta slot
    jsr stage
    lda #1
    bne queue
fine:
    lda #3
queue:
    pha
    lda #0
    sta steer
    jsr refreshActors
    pla
    sta ready
    jmp idle

.include "motion.s"
advance:
    inc strip
    lda strip
    and #31
    sta strip
    rts
firstStrip:
    lda quadrant
    and #3
    sta quadrant
    sta countStrip
    lda angle
    .repeat 3
        asl
        rol countStrip
    .endrepeat
    lda countStrip
    rts

; Stage four vertical columns plus six attribute bytes.
stage:
    lda nextMid
    beq :+
    lda #<midRefs
    sta ptr
    lda #>midRefs
    sta ptr+1
    jmp fetchStrip
:   ldx cell
    lda onMid
    beq :+
    ldx goingTo
:   lda reflo,x
    sta ptr
    lda refhi,x
    sta ptr+1
fetchStrip:
    lda strip
    asl
    tay
    lda (ptr),y
    tax
    iny
    lda (ptr),y
    sta $8001
    lda offsetlo,x
    sta ptr
    lda offsethi,x
    sta ptr+1
    ldx slot
    lda dataOffsets,x
    tax
    ldy #0
:   lda (ptr),y
    sta data,x
    inx
    iny
    cpy #102
    bne :-
    lda target
    asl
    asl
    ora #$20
    sta addrHi
    lda strip
    and #8
    lsr
    ora addrHi
    sta addrHi
    lda strip
    and #7
    asl
    asl
    sta addrLo
    ldx slot
    lda addrOffsets,x
    tax
    ldy #4
:   lda addrHi
    sta adr,x
    lda addrLo
    sta adr+1,x
    inc addrLo
    inx
    inx
    dey
    bne :-
    lda addrHi
    ora #3
    sta addrHi
    lda strip
    and #7
    ora #$c0
    ldy #6
:   sta adr+1,x
    clc
    adc #8
    pha
    lda addrHi
    sta adr,x
    pla
    inx
    inx
    dey
    bne :-
    rts
dataOffsets: .byte 0,102
addrOffsets: .byte 0,20
initBanks: .byte 0,2,4,5,6,7,0,LEVEL_BANK

.macro stream block
    .repeat 10,j
        lda adr+block*20+2*j
        sta $2006
        lda adr+block*20+2*j+1
        sta $2006
        .if j < 4
            .repeat 24,k
                lda data+block*102+j*24+k
                sta $2007
            .endrepeat
        .else
            lda data+block*102+96+j-4
            sta $2007
        .endif
    .endrepeat
.endmacro
writeFirst:
    stream 0
    rts
writeSecond:
    stream 1
    rts
.include "combat.s"
.include "audio.s"
.include "video.s"
.segment "VECTORS"
.word nmi,reset,irq

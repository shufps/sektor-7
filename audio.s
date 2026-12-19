; Original 16-step sequencer. Pulse 1 = lead, triangle = bass.
; Pulse 2 and noise are shared by effects and the drum machine.
.segment "TABLES"
; A minor, upper voice. Periods for A3 C4 D4 E4 G4 A4 C5 D5.
leadLo: .byte 0,251,170,124,82,28,253,213,189
leadHi: .byte 0,1,1,1,1,1,0,0,0
bassLo: .byte 251,251,90,90,124,124,82,170
bassHi: .byte 1,1,2,2,1,1,1,1
melody:
.byte 1,0,4,0, 0,6,0,5, 0,3,4,0, 0,2,0,0
.byte 1,0,0,4, 0,3,0,6, 0,0,7,0, 5,0,4,0
.byte 3,0,6,0, 7,0,8,7, 0,6,0,4, 0,3,0,0
.byte 4,0,0,5, 0,4,0,3, 0,2,3,0, 4,0,2,0
kick: .byte 13,0,3,0, 8,0,3,12, 0,12,3,0, 9,0,3,3
speed: .byte 9,11,8,13,16,7
duration: .byte 0,9,23,15,4,9,24,17
effectPeriod: .byte 0,32,220,75,0,85,36,208
effectNoise: .byte 0,8,14,1,5,0,10,12
volume: .byte 0,12,15,5,4,6,13,13
.segment "CODE"
saveX=$50
sound:
    stx saveX
    tax
    lda duration,x
    sta noise
    stx sfx
    ldx saveX
    rts
music:
    dec rhythm
    bpl @synth
    ldx mode
    lda speed,x
    sec
    sbc #1
    cpx #2
    bne :+
    sbc level
:   sta rhythm
    inc beat
    lda beat
    and #63
    tay
    lda melody,y
    tax
    beq @rest
    lda leadLo,x
    sta $4002
    lda leadHi,x
    ora #$08
    sta $4003
    lda #6
    sta note
@rest:
    tya
    and #3
    bne @drum
    tya
    lsr
    lsr
    lsr
    tax
    lda #$a0
    sta $4008
    lda bassLo,x
    sta $400a
    lda bassHi,x
    ora #$08
    sta $400b
@drum:
    lda noise
    bne @synth
    tya
    and #15
    tax
    lda kick,x
    beq @synth
    sta $400e
    lda #$14
    sta $400c
    lda #$08
    sta $400f
@synth:
    lda note
    ora #$b0
    sta $4000
    lda note
    beq :+
    dec note
:   lda noise
    beq @mute
    dec noise
    ldx sfx
    lda effectNoise,x
    sta $400e
    lda noise
    lsr
    clc
    adc #1
    cmp volume,x
    bcc :+
    lda volume,x
:   ora #$30
    sta $400c
    lda #$08
    sta $400f
    lda effectPeriod,x
    beq @mute
    cpx #3
    beq @pickup
    cpx #5
    beq @pitch
    lda duration,x
    sec
    sbc noise
    asl
    asl
    asl
    clc
    adc effectPeriod,x
    jmp @pitch
@pickup:
    lda noise
    asl
    asl
    adc #46
@pitch:
    sta $4006
    lda #$08
    sta $4007
    lda noise
    lsr
    ora #$70
    sta $4004
    rts
@mute:
    lda #$30
    sta $4004
    rts

dma:
    lda #0
    sta $2003
    lda #2
    sta $4014
    rts
nmi:
    pha
    txa
    pha
    tya
    pha
    bit $2002
    lda mode
    cmp #2
    beq :+
    jsr dma
    jmp finish
:   lda ready
    cmp #2
    beq uploadPair
    jsr dma
    lda ready
    cmp #1
    beq uploadOne
    lda #$88
    sta $2000
    lda front
    asl
    asl
    ora #$23
    sta $2006
    lda #$60
    sta $2006
    ldx #0
:   lda line,x
    sta $2007
    inx
    cpx #32
    bne :-
    lda ready
    beq finish
    bne commit
uploadPair:
    lda #$8c
    sta $2000
    jsr writeSecond
uploadOne:
    lda #$8c
    sta $2000
    jsr writeFirst
commit:
    lda publish
    beq finish
    lda target
    sta front
    lda angle
    sta shownX
    lda quadrant
    and #1
    ora front
    ora #$88
    sta shownCtrl
finish:
    jsr scroll
    lda #0
    sta ready
    inc tick
    lda mode
    cmp #2
    bne :+
    inc timer
    lda timer
    cmp #60
    bcc :+
    lda #0
    sta timer
    inc seconds
    lda seconds
    cmp #60
    bcc :+
    lda #0
    sta seconds
    inc minutes
:   jsr music
    pla
    tay
    pla
    tax
    pla
    rti
scroll:
    lda shownCtrl
    sta $2000
    lda shownX
    sta $2005
    lda #0
    sta $2005
    lda mask
    ora #$1e
    sta $2001
    lda mode
    cmp #2
    bne :+
    lda #193
    sta $c000
    sta $c001
    sta $e001
:   rts
irq:
    pha
    sta $e000
    lda #$98
    sta $2000
    lda #0
    sta $2005
    sta $2005
    pla
    rti

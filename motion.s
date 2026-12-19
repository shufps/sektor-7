; Turn in fine steps for taps, then cruise. 3 + 5 + 8 + 24*10 = 256 px.
; Positive is clockwise. Accumulate while the PPU fills the offscreen ring.
turnRate: .byte 3,5,8,10
steerInput:
    lda pad
    and #$23
    cmp #1
    beq @move
    cmp #2
    beq @move
    lda #0
    sta turnAge
    rts
@move:
    eor oldpad
    and #$23
    beq :+
    lda #0
    sta turnAge
:   ldx turnAge
    cpx #3
    beq :+
    inc turnAge
:   lda pad
    and #1
    beq @left
    lda steer
    clc
    adc turnRate,x
    sta steer
    rts
@left:
    lda steer
    sec
    sbc turnRate,x
    sta steer
    rts

refreshActors:
    lda burst
    bne :+
    jsr targeting
:   jmp paint

; Fetch a shared half-cell panorama from R6 using (cell*8 + stepDir).
; Cache the references before R6 is used for individual strips again.
cacheMid:
    lda level
    clc
    adc #MID_BANK
    sta $8001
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
    lda $8000,x
    jmp @read
:   lda $8100,x
@read:
    tax
    lda midLo,x
    sta ptr
    lda midHi,x
    sta ptr+1
    ldy #63
:   lda (ptr),y
    sta midRefs,y
    dey
    bpl :-
    lda midLosLo,x
    sta ptr
    lda midLosHi,x
    sta ptr+1
    ldy #23
:   lda (ptr),y
    sta midSight,y
    dey
    bpl :-
    rts

; New camera every five frames. The first four strips (base+2..base+5)
; belong to every possible nine-strip window within +/-50px of this angle.
; This lets us keep sampling the pad and choose the final edge strips late.
changeCell:
    sta goingTo
    jsr cacheMid
    lda #1
    sta nextMid
    jsr walkView
    jsr walkTick
    lda #0
    sta nextMid
    jsr walkView
    jmp pollNow

walkTick:
    jsr readPad
    jsr steerInput
    lda held
    and #$10
    ora mapRequest
    sta mapRequest
    lda died
    bne :+
    jsr combat
:   rts

walkView:
    lda front
    eor #2
    sta target
    lda #0
    sta publish
    jsr firstStrip
    clc
    adc #2
    and #31
    ldx #0
    stx edgesPhase
    sta sharedStart
    sta strip
    lda #2
    sta count
@center:
    jsr pair
    dec count
    bne @center
    ; After two transfers, apply all turns sampled since the last decision.
    lda steer
    bpl :+
    dec quadrant
:   clc
    adc angle
    sta angle
    bcc :+
    inc quadrant
:   lda #0
    sta steer
    jsr firstStrip
    sta strip
    ; Commands for the remaining five strips omit the four already sent.
    inc edgesPhase
    lda #2
    sta count
@edges:
    jsr pair
    dec count
    bne @edges
    jsr skipShared
    lda #0
    sta slot
    jsr stage
    ; Only one strip in VBlank 5, so sprites can update on the same frame.
    lda nextMid
    sta onMid
    bne :+
    lda goingTo
    sta cell
    lda died
    bne :+
    jsr entered
:   jsr refreshActors
    jsr status
    lda #1
    sta publish
    sta ready
:   lda ready
    bne :-
    rts

pair:
    lda #0
    sta slot
    lda edgesPhase
    beq :+
    jsr skipShared
:   jsr stage
    jsr advance
    inc slot
    lda edgesPhase
    beq :+
    jsr skipShared
:   jsr stage
    jsr advance
    lda #2
    sta ready
:   lda ready
    bne :-
    jmp walkTick

skipShared:
    lda strip
    cmp sharedStart
    bne :+
    clc
    adc #4
    and #31
    sta strip
:   rts

.segment "TABLES"
midLo:
.repeat 85,i
.byte <($8200+64*i)
.endrepeat
midHi:
.repeat 85,i
.byte >($8200+64*i)
.endrepeat
midLosLo:
.repeat 85,i
.byte <($9800+24*i)
.endrepeat
midLosHi:
.repeat 85,i
.byte >($9800+24*i)
.endrepeat
.segment "CODE"

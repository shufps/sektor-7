; One active sentry per view. Re-evaluate the closest angular target every
; frame. The 10-bit difference wraps at north before testing the 90 deg FOV.
.segment "TABLES"
sightLo:
.repeat 64,i
.byte <(los+i*24)
.endrepeat
sightHi:
.repeat 64,i
.byte >(los+i*24)
.endrepeat
wobble: .byte 0,1,2,3,4,5,6,6,6,6,6,5,4,3,2,1,0,-1&255,-2&255,-3&255,-4&255,-5&255,-6&255,-6&255,-6&255,-6&255,-6&255,-5&255,-4&255,-3&255,-2&255,-1&255
radii: .byte 0,12,16,20,26
reloadTime: .byte 0,112,96,79,66
.segment "CODE"
entered:
    lda #4
    jsr sound
    lda #6
    sta lift
    ldx nmed
@med:
    dex
    bmi @done
    lda cell
    cmp healing,x
    bne @med
    lda kits,x
    bne @done
    lda hp
    cmp #9
    bcs @done
    adc #4
    cmp #10
    bcc :+
    lda #9
:   sta hp
    inc kits,x
    lda #14
    sta bonus
    lda #3
    jsr sound
@done:
    rts

targeting:
    lda onMid
    beq :+
    lda #<midSight
    sta ptr
    lda #>midSight
    sta ptr+1
    jmp scan
:   ldx cell
    lda sightLo,x
    sta ptr
    lda sightHi,x
    sta ptr+1
scan:
    lda #$ff
    sta best
    sta enemy
    ldx #0
    ldy #0
@next:
    lda hearts,x
    beq @skip
    cpx #7
    bne :+
    lda remain
    cmp #1
    bne @skip
:   lda (ptr),y
    sec
    sbc angle
    sta lo
    iny
    lda (ptr),y
    sbc quadrant
    and #3
    sta hi
    iny
    lda (ptr),y
    sta dx
    dey
    dey
    lda dx
    beq @skip
    ; Only allow a full sprite inside the image. No wrapping at x=255.
    lda lo
    clc
    adc #128
    sta lo
    lda hi
    adc #0
    and #3
    bne @skip
    lda lo
    sec
    sbc #128
    bcs :+
    eor #255
    clc
    adc #1
:   cmp #98
    bcs @skip
    cmp best
    bcs @skip
    sta best
    stx enemy
    lda lo
    sta ex
    lda dx
    sta esize
@skip:
    iny
    iny
    iny
    inx
    cpx num
    bcc @next
    ldx enemy
    cpx #$ff
    beq @none
    lda armour,x
    cmp #10
    bcc :+
    lda #4
    sta esize
:   lda tick
    lsr
    lsr
    and #31
    tay
    lda wobble,y
    clc
    adc ex
    sta ex
    sec
    sbc #128
    bcs :+
    eor #255
    clc
    adc #1
:   sta best
@none:
    rts

combat:
    lda fire
    beq :+
    dec fire
:
    lda burst
    beq :+
    dec burst
:
    lda ouch
    beq :+
    dec ouch
:
    lda hit
    beq :+
    dec hit
:
    lda bonus
    beq :+
    dec bonus
:
    lda lift
    beq :+
    dec lift
:
    lda #0
    sta mask
    sta warning
    jsr targeting
    lda enemy
    cmp lastEnemy
    beq :+
    sta lastEnemy
    lda #0
    sta hit
    sta alert
:   lda burst
    beq :+
    lda #$ff
    sta enemy
    jmp lighting
:   lda held
    and #$40
    beq standard
    lda emp
    beq standard
    dec emp
    lda #0
    sta alert
    lda #18
    sta fire
    lda #1
    sta fireType
    lda #6
    jsr sound
    ldx enemy
    cpx #$ff
    beq incoming
    lda #8
    bne hurt
standard:
    lda fire
    bne incoming
    lda pad
    and #$80
    beq incoming
    lda #11
    sta fire
    lda #0
    sta fireType
    lda #1
    jsr sound
    ldx enemy
    cpx #$ff
    beq incoming
    ldy esize
    lda best
    cmp radii,y
    bcs incoming
    lda #1
hurt:
    sta damage
    lda #5
    sta hit
    lda hearts,x
    sec
    sbc damage
    beq kill
    bcc kill
    sta hearts,x
    jmp incoming
kill:
    lda #0
    sta hearts,x
    sta alert
    dec remain
    lda level
    cmp #2
    bne :+
    lda remain
    cmp #1
    bne :+
    ; The last escort powers a final repair and reload before the core.
    lda #9
    sta hp
    lda #2
    sta emp
    lda #18
    sta bonus
:   lda ex
    sta blastX
    lda #15
    sta burst
    lda #$ff
    sta enemy
    lda #2
    jsr sound
    jmp lighting
incoming:
    ldx enemy
    cpx #$ff
    beq lighting
    ldy esize
    inc alert
    lda reloadTime,y
    cpy #4
    bne :+
    ldx enemy
    ldy hearts,x
    cpy #13
    bcs :+
    sec
    sbc #10
:   ldx hard
    beq :+
    sec
    sbc #20
:   sec
    sbc alert
    beq @take
    cmp #22
    bcs lighting
    sta warning
    cmp #21
    bne lighting
    lda #5
    jsr sound
    jmp lighting
@take:
    lda #0
    sta alert
    lda #12
    sta ouch
    lda #7
    jsr sound
    lda hard
    clc
    adc #1
    sta damage
    lda hp
    sec
    sbc damage
    bcc @die
    beq @die
    sta hp
    bne lighting
@die:
    lda #0
    sta hp
    lda #22
    sta died
lighting:
    lda ouch
    beq :+
    lda #$20
    bne @store
:   lda bonus
    beq :+
    lda #$40
    bne @store
:   lda fire
    cmp #15
    bcs @emp
    cmp #10
    bne :+
    lda #$80
    bne @store
:   lda burst
    cmp #13
    bcc @done
@emp:
    lda #1
@store:
    sta mask
@done:
    rts

; Draw a rectangle of consecutive tiles. Caller ensures 64 sprites total.
hide:
    lda #$ff
    ldx #0
:   sta $0200,x
    inx
    inx
    inx
    inx
    bne :-
    stx oam
    rts
square:
    sta width
rect:
    sta height
    ldx oam
@row:
    lda sx
    sta dx
    ldy width
@pixel:
    lda sy
    sta $0200,x
    lda first
    sta $0201,x
    inc first
    lda tint
    sta $0202,x
    lda dx
    sta $0203,x
    clc
    adc #8
    sta dx
    inx
    inx
    inx
    inx
    dey
    bne @pixel
    clc
    lda sy
    adc #8
    sta sy
    dec height
    bne @row
    stx oam
    rts
.segment "TABLES"
sizes: .byte 0,2,3,4,6
halves: .byte 0,8,12,16,24
pictures: .byte 0,50,41,25,54
.segment "CODE"
paint:
    jsr hide
    ; Reticle changes colour at lock-on. Its halves cost two scanline slots.
    lda #2
    sta tint
    ldx enemy
    cpx #$ff
    beq :+
    ldy esize
    lda best
    cmp radii,y
    bcs :+
    lda #1
    sta tint
:   lda #110
    sta first
    lda #111
    sta sx
    lda #91
    sta sy
    lda #1
    jsr square
    lda #137
    sta sx
    lda #91
    sta sy
    lda #1
    jsr square
    lda burst
    beq drawEnemy
    lda #1
    sta tint
    lda burst
    cmp #5
    bcs @big
    lda #100
    sta first
    lda blastX
    sec
    sbc #8
    sta sx
    lda #87
    sta sy
    lda #2
    jsr square
    jmp drawGun
@big:
    lda #84
    sta first
    lda blastX
    sec
    sbc #16
    sta sx
    lda #79
    sta sy
    lda #4
    jsr square
    jmp drawGun
drawEnemy:
    ldx enemy
    cpx #$ff
    bne :+
    jsr pickup
    jmp drawGun
:   lda #1
    sta tint
    lda armour,x
    cmp #5
    bcc :+
    inc tint
:   lda warning
    beq :+
    lda tick
    and #4
    beq :+
    lda #3
    sta tint
:   lda hit
    beq :+
    lda #0
    sta tint
:   lda tick
    lsr
    and #31
    tax
    lda wobble,x
    clc
    adc #95
    sta sy
    ldy esize
    lda pictures,y
    sta first
    lda ex
    sec
    sbc halves,y
    sta sx
    lda sy
    sec
    sbc halves,y
    sta sy
    lda sizes,y
    sta width
    cmp #6
    bne :+
    lda #5
:   jsr rect
drawGun:
    lda #159
    sta gunY
    lda lift
    beq :+
    lda #155
    sta gunY
:   lda fire
    cmp #9
    bcc @weapon
    lda #153
    sta gunY
    lda #104
    sta first
    lda #116
    sta sx
    lda #129
    sta sy
    lda #3
    sta width
    sta tint
    lda fireType
    beq :+
    dec tint
:   lda #2
    jsr rect
@weapon:
    lda #0
    sta tint
    lda #152
    sta first
    lda #120
    sta sx
    lda gunY
    sec
    sbc #8
    sta sy
    lda #2
    sta width
    lda #1
    jsr rect
    lda gunY
    sta sy
    lda #104
    sta sx
    lda #0
    sta tint
    lda #1
    sta first
    lda #6
    sta width
    lda #4
    jmp rect

; Only draw the nearest visible repair icon when the combat layer is free.
.segment "TABLES"
medLo:
.repeat 64,i
.byte <($b900+i*9)
.endrepeat
medHi:
.repeat 64,i
.byte >($b900+i*9)
.endrepeat
.segment "CODE"
pickup:
    ldx cell
    lda medLo,x
    sta ptr
    lda medHi,x
    sta ptr+1
    ldx #0
    ldy #0
@next:
    lda kits,x
    bne @skip
    lda (ptr),y
    sec
    sbc angle
    sta sx
    iny
    lda (ptr),y
    sbc quadrant
    and #3
    sta hi
    iny
    lda (ptr),y
    sta lo
    dey
    dey
    lda lo
    beq @skip
    lda sx
    clc
    adc #128
    sta sx
    lda hi
    adc #0
    and #3
    bne @skip
    lda sx
    cmp #9
    bcc @skip
    cmp #247
    bcs @skip
    sbc #7
    sta sx
    lda #148
    sta first
    lda #2
    sta tint
    lda lo
    asl
    asl
    asl
    adc #101
    sta sy
    lda #2
    jmp square
@skip:
    iny
    iny
    iny
    inx
    cpx nmed
    bcc @next
    rts

status:
    ldx #31
:   lda hud+96,x
    sta line,x
    dex
    bpl :-
    lda #0
    sta temp
    ldx #0
:   lda #158
    cpx hp
    bcs :+
    lda #147
:   sta line+1,x
    inx
    cpx #9
    bcc :--
    lda emp
    ora #176
    sta line+11
    lda remain
    bne @targets
    lda tick
    and #$10
    beq :+
    lda #190
    sta line+18
    lda #188
    sta line+23
:   lda #197
    sta line+19
    lda #216
    sta line+20
    lda #201
    sta line+21
    lda #212
    sta line+22
    bne @deck
@targets:   ora #176
    sta line+21
    lda esize
    cmp #4
    bne @deck
    ldx enemy
    cpx #$ff
    beq @deck
    lda hearts,x
    ldy #176
:   cmp #10
    bcc :+
    sbc #10
    iny
    bne :-
:   sty line+20
    ora #176
    sta line+21
    lda #200
    sta line+22
    lda #208
    sta line+23
@deck:
    lda level
    clc
    adc #177
    sta line+27
    rts

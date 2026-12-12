; way.s - the way through the Dominion (v68, step 4; design.md "forward
; only", "death in a room"). Doors one way: each room's back door is shut
; ('D' cells in the map, solid; tools/citadel/rooms.py) - a hero coming
; through it sees it slam shut behind him (ShutOpen, ShutStep: the look and
; the sound only). Each room names its challenge (rm_chal: 1 drone, 2
; sentry, 3 crate, 4 jammer; 0 none) and keeps a done flag (rdone): a
; hero dying in a room whose challenge isn't done gets it back as he found
; it - its enemies back, its cracked plates whole, its crate where it
; started, a jammer's shield up (RoomReset); done, it stays done.
; tools/citadel/physics_model.py mirrors the rules (_chal_done, the reset).

.segment "RAMCODE"

CH_DRONE = 1                    ; (rm_chal's codes: rooms.py CHALLENGES)
CH_SENTRY = 2
CH_CRATE = 3
CH_JAMMER = 4
SHUT_FR = 10                    ; frames the back door shows open on arriving

; ChalDone: A = what was just done (CH_...): if that's the room's
; challenge, the room is done. (X kept.)
ChalDone:
        ldy room
        cmp rm_chal,y
        bne @x
        lda #1
        sta rdone,y
@x:     rts

; CrateDone (the crate pushed): under the window (rm_bsol) - a crate
; room is done
CrateDone:
        ldx room
        lda bcol
        cmp rm_bsol,x
        bne @x
        lda #CH_CRATE
        jmp ChalDone
@x:     rts

; RoomReset (DeathStep, respawned): the room's challenge not done - the
; room as he found it (its flags cleared, then set up and drawn afresh as
; on entering: Enter); he's back where he came in
RoomReset:
        ldx room
        lda rm_chal,x
        beq @x
        lda rdone,x
        bne @x
        lda #0
        sta rsolved,x
        sta rbroke,x
        sta rcoff,x
        sta rjd,x
        sta shut_t
        jmp Enter
@x:     rts

; ShutOpen (Transfer, the room drawn): he came through the back door - it
; shows open a moment (ShutStep slams it)
ShutOpen:
        lda shut_t
        beq @x
        lda #0
        jmp ShutDraw
@x:     rts

; ShutStep (each frame, Barrier): the back door slamming shut - drawn and
; heard SHUT_FR frames after he came through
ShutStep:
        lda shut_t
        beq @x
        lda xfer
        bne @x
        dec shut_t
        bne @x
        SFX "SHUT"
        lda #SHUT
        jmp ShutDraw
@x:     rts

; ShutDraw: the back door's cells on the screen as A (none: shut_t off)
ShutDraw:
        sta tmp
        ldx room
        lda rm_bdc,x
        bmi @none
        sta dst                         ; (the column)
        lda rm_bdr,x
        sta kk                          ; (the row)
        lda rm_bdn,x
        sta jj
@r:     ldy kk
        lda rowlo,y
        sta ptr
        lda rowhi,y
        sta ptr+1
        ldy dst
        lda tmp
        sta (ptr),y
        inc kk
        dec jj
        bne @r
        rts
@none:  lda #0
        sta shut_t
        rts

.ps2
.create "english.bin", 0x01986000
; Two hooks in the text renderer 2032D0. Both addresses are in tools/english.py.

; Called at 2045D8. f1 = advance of the current one-byte character.
; The caller reloads a2, v0 and v1.
advance:
    lw v0,-0x7478(gp)
    lui a2,hi(advances)
    lbu v0,0(v0)
    sll v0,v0,2
    addu a2,a2,v0
    jr ra
    lwc1 f1,lo(advances)(a2)

; Called at 204098 in place of the loop that copies the source up to '#' or NUL into the
; line buffer. Byte 01 and two characters '0'..'o' (64 values each) name a long string:
; fixed records of the database hold only 15 or 63 bytes.
.align 16
copy:
    lw v0,-0x7458(gp)
    lw v1,-0x7478(gp)
    li a3,0x23
    li t1,1
next:
    lbu a2,0(v0)
    beqz a2,end
    nop
    beq a2,a3,end
    nop
    beq a2,t1,long
    nop
    sb a2,0(v1)
    addiu v0,v0,1
    b next
    addiu v1,v1,1
long:
    lbu a2,1(v0)
    lbu t0,2(v0)
    addiu v0,v0,3
    addiu a2,a2,-0x30
    addiu t0,t0,-0x30
    sll a2,a2,6
    addu a2,a2,t0
    sll a2,a2,2
    lui t0,hi(strings)
    addu t0,t0,a2
    lw t0,lo(strings)(t0)
    nop
letter:
    lbu a2,0(t0)
    beqz a2,next
    addiu t0,t0,1
    sb a2,0(v1)
    b letter
    addiu v1,v1,1
end:
    sw v0,-0x7458(gp)
    jr ra
    sw v1,-0x7478(gp)

; Text over the movies. The movie player 18AE00 jumps here in place of its `jr ra` (18B8DC), every frame.
; Its work area: +0 flags, +8 state (1E = playing), +38 "DATA\MOVIE\0000\0003.SFD", +5504 picture, +5524 frame.
; tools/movies.py builds the lists: 20-byte items, first word 7FFF ends one.
;   s16 first (bit 15: the item scrolls with the staff roll), last frame, x, y, w, h; u8 r, g, b, a; u32 letters
; letters: pairs of cell, advance up to FF, each drawn w * h; none = a solid rectangle of w * h.
.definelabel PLAYER,0x01068F00
.definelabel FIND_TEXTURE,0x001B7FD0
.definelabel SOLID,0x77                 ; cell of the font drawn solid by tools/vwf.py
.align 16
movie:
    li a0,PLAYER
    lui a3,hi(movie_frame)
    lw a1,0(a0)
    beqz a1,movie_stop
    li a2,0x1E
    lw a1,8(a0)
    bne a1,a2,movie_stop
    nop
    lw a1,0x5504(a0)                    ; no picture: the last one is shown again
    beqz a1,movie_same
    lw a1,0x5524(a0)
    sw a1,lo(movie_frame)(a3)
movie_same:
    lbu a1,0x4B(a0)
    addiu a1,a1,-0x30
    sltiu a2,a1,6
    beqz a2,movie_quit
    sll a1,a1,2
    lui a2,hi(movies)
    addu a2,a2,a1
    lw a1,lo(movies)(a2)
    bnez a1,movie_draw
    nop
movie_quit:
    jr ra
    nop
movie_stop:
    li a1,-1
    jr ra
    sw a1,lo(movie_frame)(a3)
movie_frame:
    .word -1
movie_draw:
    addiu sp,sp,-0xA0
    sq ra,0x00(sp)
    sq s0,0x10(sp)
    sq s1,0x20(sp)
    sq s2,0x30(sp)
    sq s3,0x40(sp)
    sq s4,0x50(sp)
    sq s5,0x60(sp)
    sq s6,0x70(sp)
    sq v0,0x80(sp)
    move s0,a1
    lw s1,lo(movie_frame)(a3)
    li a1,14                            ; the roll moves 14/9 pixels per frame
    mult s2,s1,a1
    li a1,9
    div s2,a1
    mflo s2
    lui a0,0x39
    addiu a0,a0,-0x2A0                  ; "HalfFont"
    jal FIND_TEXTURE
    li a1,0x270F
    bltz v0,movie_done
    move s3,v0
movie_item:
    lhu a0,0(s0)
    li a1,0x7FFF
    beq a0,a1,movie_done
    lh a2,2(s0)
    and a1,a0,a1
    slt a1,s1,a1
    bnez a1,movie_next
    slt a2,a2,s1
    bnez a2,movie_next
    lh s4,4(s0)
    andi a0,a0,0x8000
    beqz a0,movie_still
    lh s5,6(s0)
    subu s5,s5,s2
movie_still:
    lw s6,16(s0)
    bnez s6,movie_letter
    nop
    jal movie_quad
    li a0,SOLID
movie_next:
    b movie_item
    addiu s0,s0,20
movie_letter:
    lbu a0,0(s6)
    li a1,0xFF
    beq a0,a1,movie_next
    nop
    jal movie_quad
    nop
    lbu a0,1(s6)
    addiu s6,s6,2
    b movie_letter
    addu s4,s4,a0
movie_done:
    lq ra,0x00(sp)
    lq s0,0x10(sp)
    lq s1,0x20(sp)
    lq s2,0x30(sp)
    lq s3,0x40(sp)
    lq s4,0x50(sp)
    lq s5,0x60(sp)
    lq s6,0x70(sp)
    lq v0,0x80(sp)
    jr ra
    addiu sp,sp,0xA0

; Font cell a0 at s4, s5 in the size and colour of item s0.
movie_quad:
    addiu sp,sp,-0x20
    sq ra,0x00(sp)
    sw a0,0x10(sp)
    move a0,s3
    li a1,1
    jal 0x001AB560                      ; texture
    li a2,1
    jal 0x001AB8B0                      ; normal blending
    nop
    move a0,s4
    move a1,s5
    li a2,0x1FE                         ; the movie's own layer: added later, so on top
    lh a3,8(s0)
    jal 0x001ABD70                      ; position
    lh t0,10(s0)
    lw a1,0x10(sp)
    andi a0,a1,15
    sll a0,a0,4
    srl a1,a1,4
    li a2,28
    mult a1,a1,a2
    li a3,28
    lw t0,16(s0)
    bnez t0,movie_cell
    li a2,16
    addiu a0,a0,6                       ; inside of the solid cell, clear of its filtered edge
    addiu a1,a1,8
    li a2,4
    li a3,8
movie_cell:
    jal 0x001AC640
    nop
    lbu a0,12(s0)
    lbu a1,13(s0)
    lbu a2,14(s0)
    jal 0x001ABAC0                      ; colour
    lbu a3,15(s0)
    jal 0x001AC730                      ; done
    nop
    lq ra,0x00(sp)
    jr ra
    addiu sp,sp,0x20

.align 16
advances:
    .fill 1024
; Pointers follow, filled in by tools/english.py.
movies:
    .fill 24
strings:
.close

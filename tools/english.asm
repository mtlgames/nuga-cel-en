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

; Called at 1C9A94 in place of strlen. a0 = name on the gold plate of the speaker. The original starts it 12 pixels
; further to the left for every two bytes, right for full-width letters. Returns that distance: half the width of the
; name at the plate's scale 0.77, and 9 pixels because the plate's middle is that far from the point it counts from.
.align 16
plate:
    lui a2,hi(advances)
    addiu a2,a2,lo(advances)
    mtc1 zero,f1
plate_next:
    lbu v0,0(a0)
    beqz v0,plate_end
    addiu a0,a0,1
    sll v0,v0,2
    addu v0,v0,a2
    lwc1 f2,0(v0)
    b plate_next
    add.s f1,f1,f2
plate_end:
    li v0,0x3EC51EB8                    ; 0.385
    mtc1 v0,f2
    nop
    mul.s f1,f1,f2
    cvt.w.s f1,f1
    mfc1 v0,f1
    nop
    jr ra
    addiu v0,v0,9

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

; Name entry, tools/keypad.py. 1983F78 chosen character, 1983F7C page (0 kana, 1 variants of a kana cell,
; 2 letters, 3 digits), 1983F80 cell and 1983F84 first row on pages 1 to 3.
.definelabel SPRINTF,0x00122258
.definelabel SOUND,0x00221190
.definelabel KEY_DRAW,0x002244E0
.definelabel KEY_CODE,0x00224BE0
.definelabel KEY_COUNT,5                ; rows of script/keyboard.tsv
; Called in place of sprintf(buffer, "%s#Pos[%d,%d]%s", buffer, a3 = x, t0 = y, t1 = cell).
; Cell 01 '0'+n is label n: text, s16 x, s16 y.
key_label:
    lbu v0,0(t1)
    li v1,1
    bne v0,v1,key_plain
    nop
    lbu v0,1(t1)
    lui t1,hi(key_labels - 0x180)       ; '0' * 8
    sll v0,v0,3
    addu v0,v0,t1
    lw t1,lo(key_labels - 0x180)(v0)
    lh v1,lo(key_labels - 0x180 + 4)(v0)
    addu a3,a3,v1
    lh v1,lo(key_labels - 0x180 + 6)(v0)
    addu t0,t0,v1
key_plain:
    j SPRINTF
    nop

; From 223ACC, Circle on pages 1 to 3. s2 = page. The caller has saved all s registers.
; 223B10 returns 2 (a character was chosen), 223B80 returns 0.
key_pick:
    lui s1,0x198
    jal KEY_CODE
    lh a0,0x3F80(s1)
    li v1,0x8140
    beq v0,v1,key_none                  ; an empty cell
    srl v1,v0,8
    li a0,1
    beq v1,a0,key_page
    nop
    sw v0,0x3F78(s1)
    bne s2,a0,key_typed                 ; letters and digits stay open
    sh zero,0x3F84(s1)
    sh zero,0x3F7C(s1)
key_typed:
    jal SOUND
    li a0,0x270F
    jal KEY_DRAW
    nop
    j 0x223B10
    nop
key_page:
    andi v0,v0,0xFF
    lui a0,hi(key_targets - 0x30)
    addu a0,a0,v0
    lbu a0,lo(key_targets - 0x30)(a0)
    li v0,0x270F
key_open:                               ; page a0, sound v0
    sh a0,0x3F7C(s1)
    sh zero,0x3F80(s1)
    sh zero,0x3F84(s1)
    jal SOUND
    move a0,v0
    jal KEY_DRAW
    nop
key_none:
    j 0x223B80
    nop

; From 223B28, Cross. The letters are the first page: from there it leaves the name entry.
key_cancel:
    lui s1,0x198
    li a0,2
    beq s2,a0,key_leave
    li v1,1
    bne s2,v1,key_open
    li v0,0x2710
    b key_open                          ; from the variants back to the kana
    li a0,0
key_leave:
    j 0x223B30
    nop

; The typed name, tools/keypad.py. The original keeps one two-byte character per place, three to a half, though the
; save record and the random names hold six one-byte letters. Here 1983F50 holds one byte per unit: 6 + 6 units, or
; 10 when 1983F44 bit 0 asks for a single name. A letter takes one unit, a two-byte character two; a unit is half a
; place on screen. Empty units hold a space. 1983F48 is the cursor, always the first unit of a character.
; These take the place of 2220C0, 222530, 2223C0, 2224C0, 223260 and 222F00.
.definelabel DRAW_TEXT,0x002032D0
.definelabel CURSOR_BAR,0x0021F9D0
.definelabel NAME_WINDOW,0x00390D40
.definelabel NAME_START,0x00390D80      ; "#Speed[0]#Scale[1.0]"
.definelabel NAME_PLACE,0x00390DA0      ; "%s#Pos[%d,%d]%c%c"

; t0 = units in all, t1 = units in a half. Changes t0, t1.
.align 16
name_size:
    lui t0,0x198
    lw t0,0x3F44(t0)
    li t1,6
    andi t0,t0,1
    beqz t0,name_two
    li t0,12
    li t0,10
    li t1,10
name_two:
    jr ra
    nop

; v0 = bytes of the character at unit a0. Changes t2.
name_len:
    lui t2,0x198
    addu t2,t2,a0
    lbu t2,0x3F50(t2)
    sltiu t2,t2,0x81
    li v0,2
    jr ra
    subu v0,v0,t2

; a1 = first unit of the half holding unit a0, a2 = the unit after that half. Changes t0, t1.
name_half:
    move t9,ra
    jal name_size
    nop
    sltu a1,a0,t1
    bnez a1,name_first_half
    move a2,t1
    move a1,t1
    jr t9
    addu a2,t1,t1
name_first_half:
    jr t9
    li a1,0

; v1 = first unit of the character that covers unit a0. Changes a1, a2, v0, t0-t2.
name_find:
    move t8,ra
    jal name_half
    move t7,a0
    move a0,a1
name_find_next:
    jal name_len
    nop
    addu t3,a0,v0
    sltu t2,t7,t3
    bnez t2,name_found
    nop
    b name_find_next
    move a0,t3
name_found:
    move v1,a0
    jr t8
    move a0,t7

; 223260: the cursor moves past its character. v0 = 1 when it moved.
name_next:
    addiu sp,sp,-0x10
    sd ra,0(sp)
    lui t3,0x198
    jal name_len
    lh a0,0x3F48(t3)
    jal name_size
    nop
    addu a0,a0,v0
    sltu v0,a0,t0
    beqz v0,name_next_end
    nop
    sh a0,0x3F48(t3)
name_next_end:
    ld ra,0(sp)
    jr ra
    addiu sp,sp,0x10

; L1 and after an erased character: the cursor moves to the character before. Keeps ra in t6.
name_back:
    move t6,ra
    lui t3,0x198
    lh a0,0x3F48(t3)
    blez a0,name_back_end
    nop
    jal name_find
    addiu a0,a0,-1
    lui t3,0x198
    sh v1,0x3F48(t3)
name_back_end:
    jr t6
    nop

; Blank every character that shares a unit with [a0, a0 + a3).
name_blank:
    addiu sp,sp,-0x10
    sd ra,0(sp)
    jal name_half
    move t4,a0
    addu t5,t4,a3
    move a0,a1
name_blank_next:
    jal name_len
    nop
    addu t3,a0,v0
    sltu t0,a0,t5
    beqz t0,name_blank_skip
    sltu t0,t4,t3
    beqz t0,name_blank_skip
    li t1,0x20
    lui t0,0x198
    addu t0,t0,a0
    sb t1,0x3F50(t0)
    li t2,2
    bne v0,t2,name_blank_skip
    nop
    sb t1,0x3F51(t0)
name_blank_skip:
    move a0,t3
    sltu t0,a0,a2
    bnez t0,name_blank_next
    nop
    move a0,t4
    ld ra,0(sp)
    jr ra
    addiu sp,sp,0x10

; 2220C0(a0 = code of the chosen character, 0x8140 to erase). Letters, digits and ASCII signs lose a byte.
name_put:
    addiu sp,sp,-0x30
    sd ra,0(sp)
    sd s0,8(sp)
    sd s1,0x10(sp)
    lui t3,0x198
    li v0,0x8140
    bne a0,v0,name_char
    move s0,a0
    jal name_len
    lh a0,0x3F48(t3)
    jal name_blank
    move a3,v0
    jal name_back
    nop
    b name_put_end
    nop
name_char:
    li v1,0x824F                        ; digits
    subu v0,a0,v1
    sltiu v1,v0,10
    bnez v1,name_ascii
    addiu s0,v0,0x30
    li v1,0x8260                        ; capitals
    subu v0,a0,v1
    sltiu v1,v0,26
    bnez v1,name_ascii
    addiu s0,v0,0x41
    li v1,0x8281                        ; small letters
    subu v0,a0,v1
    sltiu v1,v0,26
    bnez v1,name_ascii
    addiu s0,v0,0x61
    li v0,0x8149
    beq a0,v0,name_ascii
    li s0,0x21
    li v0,0x8148
    beq a0,v0,name_ascii
    li s0,0x3F
    li v0,0x817C
    beq a0,v0,name_ascii
    li s0,0x2D
    li v0,0x8144
    beq a0,v0,name_ascii
    li s0,0x2E
    li v0,0x8166
    beq a0,v0,name_ascii
    li s0,0x27
    move s0,a0
    lui t3,0x198
    jal name_half
    lh a0,0x3F48(t3)
    addiu v0,a2,-1
    bne a0,v0,name_room
    li a3,2
    addiu a0,a0,-1                      ; no room behind the last unit: one to the left
name_room:
    b name_write
    nop
name_ascii:
    lui t3,0x198
    lh a0,0x3F48(t3)
    li a3,1
name_write:
    jal name_blank
    move s1,a0
    lui t3,0x198
    addu t0,t3,s1
    sltiu v0,s0,0x100
    beqz v0,name_wide
    srl v1,s0,8
    b name_written
    sb s0,0x3F50(t0)
name_wide:
    sb v1,0x3F50(t0)
    sb s0,0x3F51(t0)
name_written:
    jal name_next
    sh s1,0x3F48(t3)
name_put_end:
    jal name_draw
    nop
    ld ra,0(sp)
    ld s0,8(sp)
    ld s1,0x10(sp)
    jr ra
    addiu sp,sp,0x30

; a2 = first unit and a3 = size of name a0 (0 surname, 1 given name). Changes t0, t1.
name_field:
    move t9,ra
    jal name_size
    andi a0,a0,0xFF
    move a3,t1
    beqz a0,name_field_first
    li a2,0
    move a2,t1
name_field_first:
    jr t9
    nop

; 222530(a0 = name, a1 = string)
name_load:
    move t8,ra
    jal name_field
    nop
    lui t0,0x198
    addu t0,t0,a2                       ; t0 = place, a3 = units left
name_load_next:
    lbu v0,0(a1)
    beqz v0,name_pad
    sltiu v1,v0,0x81
    bnez v1,name_load_one
    sltiu v1,a3,2
    bnez v1,name_pad
    nop
    sb v0,0x3F50(t0)
    lbu v0,1(a1)
    addiu a1,a1,1
    addiu t0,t0,1
    addiu a3,a3,-1
name_load_one:
    sb v0,0x3F50(t0)
    addiu a1,a1,1
    addiu a3,a3,-1
    bgtz a3,name_load_next
    addiu t0,t0,1
    jr t8
    nop
name_pad:
    li v0,0x20
    sb v0,0x3F50(t0)
    addiu a3,a3,-1
    bgtz a3,name_pad
    addiu t0,t0,1
    jr t8
    nop

; 2223C0(a0 = name, a1 = destination): the name without its trailing blanks.
name_get:
    addiu sp,sp,-0x10
    sd ra,0(sp)
    jal name_field
    move t5,a1
    move a0,a2                          ; a0 = unit, t4 = end of the last character that shows
    addu t6,a2,a3
    move t4,a2
    move t7,a2
name_get_next:
    jal name_len
    nop
    addu t3,a0,v0
    lui t0,0x198
    addu t0,t0,a0
    lbu t1,0x3F50(t0)
    li t2,0x20
    beq t1,t2,name_get_blank
    li t2,0x81
    bne t1,t2,name_get_shows
    nop
    lbu t1,0x3F51(t0)
    li t2,0x40
    beq t1,t2,name_get_blank
    nop
name_get_shows:
    move t4,t3
name_get_blank:
    sltu t0,t3,t6
    bnez t0,name_get_next
    move a0,t3
name_get_copy:
    beq t7,t4,name_get_end
    lui t0,0x198
    addu t0,t0,t7
    lbu t1,0x3F50(t0)
    addiu t7,t7,1
    sb t1,0(t5)
    b name_get_copy
    addiu t5,t5,1
name_get_end:
    sb zero,0(t5)
    ld ra,0(sp)
    jr ra
    addiu sp,sp,0x10

; 2224C0
name_clear:
    lui t0,0x198
    li t1,0x20202020
    sw t1,0x3F50(t0)
    sw t1,0x3F54(t0)
    sw t1,0x3F58(t0)
    sw t1,0x3F5C(t0)
    jr ra
    sh zero,0x3F48(t0)

; v0 = x of unit a0 in the name window. Changes t0, t1.
name_x:
    move t9,ra
    jal name_size
    nop
    li v0,0x67
    li t0,10
    beq t1,t0,name_x_add
    move t0,a0
    sltu v0,a0,t1
    bnez v0,name_x_add
    li v0,0x49
    li v0,0xF8
    subu t0,a0,t1
name_x_add:
    li t1,45
    mult t0,t0,t1
    srl t0,t0,1
    jr t9
    addu v0,v0,t0

; 222F00
name_draw:
    addiu sp,sp,-0x130
    sq ra,0x00(sp)
    sq s0,0x10(sp)
    sq s1,0x20(sp)
    addiu a0,sp,0x30
    li a1,NAME_START
    jal SPRINTF
    nop
    li s0,0                             ; unit
name_draw_next:
    jal name_len
    move a0,s0
    move s1,v0
    lui t0,0x198
    addu t0,t0,s0
    lbu t1,0x3F50(t0)
    li v0,0x20
    beq t1,v0,name_draw_skip
    li t2,0
    li v0,2
    bne s1,v0,name_draw_x
    nop
    lbu t2,0x3F51(t0)
name_draw_x:
    move t3,t1
    jal name_x
    move a0,s0
    li v1,2
    beq s1,v1,name_draw_at
    nop
    addiu v0,v0,4                       ; a letter, centred in its half place
name_draw_at:
    addiu a0,sp,0x30
    li a1,NAME_PLACE
    addiu a2,sp,0x30
    move a3,v0
    li t0,0x33
    jal SPRINTF
    move t1,t3
name_draw_skip:
    jal name_size
    addu s0,s0,s1
    sltu t0,s0,t0
    bnez t0,name_draw_next
    nop
    li a0,NAME_WINDOW
    jal DRAW_TEXT
    addiu a1,sp,0x30
    lq ra,0x00(sp)
    lq s0,0x10(sp)
    lq s1,0x20(sp)
    jr ra
    addiu sp,sp,0x130

; From 222DC0, inside the cursor's drawing. s0 = texture. The bar is 32 pixels wide plus t0.
name_cursor:
    lui t3,0x198
    jal name_len
    lh a0,0x3F48(t3)
    move s1,v0
    jal name_x
    nop
    addiu a1,v0,0x72 + 11
    li t0,0
    li v1,2
    bne s1,v1,name_cursor_bar
    nop
    addiu a1,a1,-1
    li t0,10
name_cursor_bar:
    move a0,s0
    li a2,0x43
    li a3,0x195
    jal CURSOR_BAR
    li t1,0x1E
    j 0x222E9C
    nop

.align 16
advances:
    .fill 1024
key_labels:
    .fill KEY_COUNT * 8
key_targets:
    .fill KEY_COUNT
.align 4
; Pointers follow, filled in by tools/english.py.
movies:
    .fill 24
strings:
.close

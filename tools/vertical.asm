.ps2
.create "vertical.bin", 0x01985000
; a0 = destination, a1 = name, sometimes preceded by #Speed[...] etc.
; Original 1D09A0 appends #n only after double-byte characters.
; Keep its SJIS punctuation handling if the string contains any SJIS.
    move t0,a1
scan:
    lb t1,0(t0)
    bltz t1,legacy
    addiu t0,t0,1
    bnez t1,scan
    nop
    ; The bar holds five lines. Pair half-width letters on longer names.
    move t3,zero
next:
    lbu t1,0(a1)
    beqz t1,done
    li t2,0x23
    bne t1,t2,letter
    nop
command:
    lbu t1,0(a1)
    beqz t1,done
    li t2,0x5D
    sb t1,0(a0)
    addiu a1,a1,1
    bne t1,t2,command
    addiu a0,a0,1
    b next
    nop
letter:
    bnez t3,put
    nop
    subu t3,t0,a1
    sltiu t3,t3,7
    xori t3,t3,1
    addiu t3,t3,1
put:
    sb t1,0(a0)
    addiu a1,a1,1
    li t4,1
    beq t3,t4,newline
    nop
    lbu t4,0(a1)
    beqz t4,newline
    nop
    addiu a0,a0,1
    sb t4,0(a0)
    addiu a1,a1,1
newline:
    sb t2,1(a0)
    li t1,0x6E
    sb t1,2(a0)
    b next
    addiu a0,a0,3
done:
    jr ra
    sb zero,0(a0)
legacy:
    j 0x001D09A0
    nop
.close

#float8 dosyasi
#1 isaret biti 3 us biti 4 mantis = sign/exponent/mantissa

import math

class FloatOverflow(Exception):                  #tasma durumu icin
    pass


def decode(b):                                   #sayiyi parcalar, b=bayt
    sign = (b >> 7) & 1
    exp = (b >> 4) & 7
    mant = b & 15
    return sign, exp, mant

def encode(sign, exp, mant):                     #sayiyi birlestir
    return (sign << 7) | (exp << 4) | mant

def to_float(b):                                #sadece f komutunda x=3 yazdirmak icin
    sign, exp, mant = decode(b)
    value =  math.ldexp(mant, exp - 8)
    if sign == 1 and value != 0:
        value = -value
    return value

def fadd(x,y):                                #8 bitlik kayan nokta baytlari   
    sign_x, exp_x, mant_x = decode(x)         # isaret, saklanan us (0-7), mantis (0-15)
    sign_y, exp_y, mant_y = decode(y)
    exp_min = min(exp_x, exp_y)
    aligned_x = mant_x << (exp_x - exp_min)         #mantisi hizala
    aligned_y = mant_y << (exp_y - exp_min)
    if sign_x:
        aligned_x = -aligned_x
    if sign_y:
        aligned_y = -aligned_y
    total = aligned_x + aligned_y
    if total == 0:
        return 0
    sign = 1 if total < 0 else 0
    mag = abs(total)                              # mag = magnitude= mutlak deger
        # Normalleştir: en anlamlı bit mantisin 1. biti olsun, kes (yuvarlama yok)
    length = mag.bit_length()
    if length > 4:
        mant = mag >> (length - 4)
    else:
        mant = mag << (4 - length)
    exp = exp_min + (length - 4)
    if exp > 7:                           #sınır kontrolü
         raise FloatOverflow()
    if exp < 0:
        return 0
    return encode(sign, exp, mant)  

def float8_to_str(b):
    return str(to_float(b))   
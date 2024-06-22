import math
import os

# UTIL functions

def Ton_To_Mega(T):
  mega =  T /  0.446; 
  return mega 

def Mega_To_Ton(M):
  ton = M * 0.446; 
  return ton; 


def loc(k, l):
    return int(((k * (k + 1)) / 2 )+ l - 1)


"""
 Name: SetLen7
 Desc: Take a 6 char string and put a single blank space on the end.
       I use this for the Mortality species which a mostly 6 chars but
       some are 7, so when I display them I need to make them all the same.
  In: cr...string
"""


# def set_len7(cr):
#     if len(cr) == 6:
#         cr += " "


"""       
Name: Basal_Area
Desc: Get the Basal Area of a number of trees
   In: f_DBH.....diam breast height
       f_Cnt.....number of trees to times by
  Ret: total basal area - square inches
def basal_area(f_DBH, f_Cnt):
    r = f_DBH / 2
    f = 3.14159 * (r * r)
    return f * f_Cnt
"""


def calc_scorch(f_flame):
    f = f_flame / 0.45
    g = math.pow(f, 2.174)
    h = math.pow(g, 0.667)
    return h


"""
 Name: Calc_Flame
 Desc: Calculate the flame length from the scorch height
  Orig FORTRAN statement  'SCORCH_TO_FLAME = 0.45 * (flame**1.5)**0.46'
   In: f_XFI......scorch height
  Ret: flame length
"""


def calc_flame(f_XFI):
    g = math.pow(f_XFI, 1.5)
    f = 0.45 * math.pow(g, 0.46)
    return f


"""
 Name: Blk_End_Line
 Desc: Go thru a string looking for a carriage ret or other char that
         specifies the end of a line (line of text from a file)
         from that point fill the reset of the string with blank chars
         and null term the string
   In: cr_Line......String
       i_Len........Length
  Out: cr_Line......String with end blanked out
"""


# def blk_end_line(cr_Line, i_Len):
#     j = 0
#     for i in range(i_Len):
#         if ord(cr_Line[i]) < 25:
#             j = 1
#         if j == 1:
#             cr_Line = cr_Line[:i] + " " + cr_Line[i + 1 :]
#     return cr_Line


"""
 Name: ToInt
 Desc: Get an integer from specified cols of a buffer, and convert it to an
       integer.
   In: cr_RB.....rec buffer
       iA_Col....starting Col  NOTE first col is 1
       iB_Col....ending Col
  Out: ai........convert integer
"""


# def to_int(cr_RB, iA_Col, iB_Col):
#     return int(cr_RB[iA_Col - 1 : iB_Col])


"""
 Name: ToStr
 Desc: Get a string from specified cols of a buffer, move and Null term it
   In: cr_Int....rec buffer
       iA_Col....starting Col  NOTE first col is 1
       iB_Col....ending Col
  Out: cr_Out....moved and Null terminated string
"""


# def to_str(cr_RB, iA_Col, iB_Col):
#     return cr_RB[iA_Col - 1 : iB_Col]


"""
Name: ToFlo
 Desc: Get a float  from specified cols of a buffer, and convert it to a
       float.
 NOTE: If missing set it to 0
   In: cr_RB.....rec buffer
       iA_Col....starting Col  NOTE first col is 1
       iB_Col....ending Col
  Out: af........convert float
"""


# def to_flo(cr_RB, iA_Col, iB_Col):
#     return float(cr_RB[iA_Col - 1 : iB_Col])


"""
Name: isBlank
 Desc: See if a line contains only blanks or is empty.
   In: cr......string
  Ret: 1....Blank Line
       0....not Empty
"""


# def is_blank(cr):
#     return not cr.strip()


# """
# Name: isBlank_Tab
#  Desc: See if a line contains only blanks, is empty
#  NOTE: This also checks for tab charaters in the line, tabs will also
#        make the line appear to be empty.
#    In: cr......string
#   Ret: 1....Blank Line
#        0....not Empty
# """


# def is_blank_tab(cr):
#     return not cr.strip() or "\t" in cr


# """
#  Name: isBlankCR
#  Desc: See if a line contains only blanks and or car ret, line feed
#    In: cr......string
#   Ret: 1....Blank Line
#        0....not Empty
# """


# def is_blank_cr(cr):
#     return not cr.strip() or "\n" in cr or "\r" in cr


"""
 Name: Trim_LT
 Desc: Remove Leading & Trailing blanks from a string.
 NOTE: This will leave any embedded blanks intact.
       see the Rem_LT_Blanks function
   In: cr.......String
"""


def trim_lt(cr):
    return cr.strip()


"""
Name: Left_Just
 Desc: Left Justify a null terminated string
"""


def left_just(cr):
    return cr.lstrip()


"""
 Name: StrRepChr
 Desc: Replace all the characters in a string with another character
       String must be NULL terminated
   In: c_This....find this char in string
       c_That....new char to be put into string
 In/Out:  cr.....null term string
"""


def str_rep_chr(cr, c_This, c_That):
    return cr.replace(c_This, c_That)


"""
  Name: Rem_Path
  Desc: Remove the path from a file name string. This can be
    In: cr_Arg......In string
   Out: cr_New......Extracted file name
"""


# def rem_path(cr_Arg):
#     iX = cr_Arg.rfind("\\")
#     if iX != -1:
#         return cr_Arg[iX + 1 :]
#     return cr_Arg


"""
 Name: Remove_FN
 Desc: Remove the File name from a Path File Name string
   In: cr......Path File Name
  Out: cr......Path with File Name removed
"""


# def remove_fn(cr):
#     iX = cr.rfind("\\")
#     if iX != -1:
#         return cr[: iX + 1]
#     return cr


"""* Name: EndNull
* Desc: Take the blank chars off the end of a string by replacing the first
*       blank with a null char.
* In/Out: cr.....string
"""


# def end_null(cr):
#     i = 0
#     for c in cr:
#         if c == " ":
#             cr = cr[:i] + "0" + cr[i + 1 :]
#             break
#         i += 1
#     return cr


"""
Name: isFile
 Desc: See if a path - file name is there,
   In: cr_PathFN...Path and file name
  Ret: 1  file is there,
       0  No File exists
"""


# def is_file(cr_PathFN):
#     try:
#         with open(cr_PathFN, "r"):
#             return True
#     except FileNotFoundError:
#         return False


"""
 length unit conversions
"""


# def inch_meter(f_Inch):  # inch to meter
#     f_InchinMeter = 39.37
#     return f_Inch / f_InchinMeter


# def inch_to_cent(f_Inch):  # inch to centimeter
#     return f_Inch * 2.54


# def cent_to_inch(f_Cent):  # centimeter to inch
#     return f_Cent * 0.393701


# def mm_to_inch(mm):  # mm to inch
#     return mm * 0.0393700787


"""
Name: TPA_To_KiSq
Desc: Convert Tons Per Acre to Kilograms per square meter
  Ret: answer
"""


def tpa_to_kisq(tpa:float):
    g = 4.46
    return tpa/g
  
  
"""
Name: kisq_to_tpa
Desc: Convert Kilograms per square meter to Tons Per Acre
  Ret: answer
"""


def kisq_to_tpa(kisq:float):
    g = 4.46
    return kisq * g


"""
 Name: KgSq_To_TPA
 Desc: Convert Killgrams Squared to Tons Per Acre
  Ret: answer
"""


def kgsq_to_tpa(kgsq):
    f = 1 / tpa_to_kisq(1)
    return kgsq * f


"""
Name: KgSq_To_Pnd
Desc: Kilograms Square meter to pounds per acre
"""


def kgsq_to_pnd(kgsq):
    g = kgsq_to_tpa(kgsq)
    return g * 2000.0


"""
Name: PndAcre_To_GramSqMt
Desc: Conver Pounds per ace to Grams per square meter
  searched and found this on Google
  1 pounds per acre = 0.112085116 grams per (square meter)"""


# def pndacre_to_gramsqmt(pnd):
#     return pnd * 0.112085116
"""
Name: GramSqMt_To_Pounds
Desc: Convert Grams per Square Meter to Pounds Per Acre
  In: f_Gram......grams per square meter
  Ret: pounds per acre
"""
def GramSqMt_To_Pounds(f_Gram):
    f = f_Gram * 4046.86
    f_Pounds = f / 453.592
    return f_Pounds
"""
 Name: HrMinSec
Desc: Covert a number of seconds to 'Hr:Mn:Se' as a string
       Example: 4984 will get you  '01:23:04'
   In: i_Seconds....total number of seconds
  Out: cr_Out.......out string, see above comments
"""


# def hr_min_sec(seconds):
#     i_sec = seconds % 60
#     i = seconds // 60
#     i_min = i % 60
#     i = i // 60
#     i_hr = i % 60
#     return f"{i_hr:02d}:{i_min:02d}:{i_sec:02d}"


"""
 Name: _GetLine
 Desc: Get a single line of data from a larger string, the larger string
        is the text from an Window Edit Text Box on the screen, like the
        Species window.
 NOTE:  Lines are serparated with carrige return and line feeds, that's
        how text edit boxes end lines.
   In:  cr_Bur....larger string, to get line from
        i_Row.....row to extract, starting at 0
  Out:  cr_Line...line of text
  Ret:  1 ok,  0 no more lines...
"""


# def get_line(bur, row):
#     lines = bur.split("\n")
#     if row < len(lines):
#         return lines[row].strip()
#     else:
#         return None


"""
Name: TPA_To_MTPH
 Desc: Convert Tons Per Acre to Metric Tons Per Hectare
 A metric ton = a megagram (Mg)
   In: tons per acre
  Ret: metric tons per hectare
"""


def tpa_to_mtph(tpa):
    return 0.907184 * tpa


"""
Name: MTPH_To_TPA
 Desc: Convert Metric Tons Per Hectare to Tons Per Acre
       A metric ton = a megagram (Mg)
   In: metric tons per hactare
  Ret: tons per acre
"""


def mtph_to_tpa(mtph):
     return mtph / 2.242


"""
Name _stristr 
 Desc: My case insensitve find sub-string function
 Is the B string in the A string
"""

#  Name: InchToMilMeter
# Convert Inches to Millimeters
def InchToMilMeter(f_Inch):  
    return f_Inch * 2.54

# Name: MilMeterToInch
# Desc: Convert Millimeters to Inches
def MilMeterToInch(f):  
    return f * 0.0393700787

def stristr(a, b):
    return a.lower().find(b.lower())


"""
Name: LEM_Put
 Desc: Log logic error message
       This function was basically put in place while developing to catch
       any logic errors in the code. Chance are it will never to get 
       called now, so I have it doing nothing. But the output could get
       directed the console or a file. 
"""

""""
 Name: Get_NumTyp
* Desc: See if a char string is an Integer or Float or Invalid
*   In: cr_Data....String to be checked
*  Ret: F,I, or X
"""

def get_num_type(cr_data):
    cr = cr_data.strip()[:30]  # Make a copy and remove leading/trailing blanks
    i_cnt_dig = 0
    i_cnt_dec = 0
    
    if not cr:  # String is empty
        return 'X'

    j = 0
    if cr[j] in {'+', '-'}:
        j += 1

    if cr[j] == '.':
        i_cnt_dec += 1
        j += 1

    for char in cr[j:]:
        if char.isdigit():
            i_cnt_dig += 1
        elif char == '.':
            i_cnt_dec += 1
        else:
            return 'X'  # Bad character in string

    if i_cnt_dig == 0:
        return 'X'  # Need at least one digit

    if i_cnt_dec > 1:
        return 'X'  # Can only have one decimal

    if i_cnt_dec == 1:
        return 'F'  # Was a floating-point number
    else:
        return 'I'  # Was an integer

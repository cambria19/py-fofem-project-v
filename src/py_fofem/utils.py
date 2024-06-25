import math

def Ton_To_Mega(T):
  # convert tons per acre to megagrams per hectare
  mega =  T /  0.446; 
  return mega 

def Mega_To_Ton(M):
  # convert megagrams per hectare to tons per acre
  ton = M * 0.446; 
  return ton; 

def calc_scorch(f_flame):
  # calc scorch height
    f = f_flame / 0.45
    g = math.pow(f, 2.174)
    h = math.pow(g, 0.667)
    return h

def calc_flame(f_XFI):
  # calc flame length
    g = math.pow(f_XFI, 1.5)
    f = 0.45 * math.pow(g, 0.46)
    return f

def tpa_to_kisq(tpa:float):
  # convert tons per acre to kg m-2
    g = 4.46
    return tpa/g

def kgsq_to_tpa(kgsq:float):
  # convert kg m-2 to ton acre-1
    g = 4.46
    return kgsq * g


def kgsq_to_pnd(kgsq):
  # convert kg m-2 to lbs acre-1
    g = kgsq_to_tpa(kgsq)
    return g * 2000.0

def GramSqMt_To_Pounds(f_Gram):
  # Convert Grams per Square Meter to Pounds Per Acre
    f = f_Gram * 4046.86
    f_Pounds = f / 453.592
    return f_Pounds

def tpa_to_mtph(tpa):
  # Convert Tons Per Acre to Metric Tons Per Hectare
    return 0.907184 * tpa

def mtph_to_tpa(mtph):
  # Convert Metric Tons Per Hectare to Tons Per Acre, A metric ton = a megagram (Mg)
     return mtph / 2.242

def InchToMilMeter(f_Inch):  
  # Convert Inches to Millimeters
    return f_Inch * 2.54

def MilMeterToInch(f):  
  # Convert Millimeters to Inches
    return f * 0.0393700787

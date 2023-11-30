from fofem_datatypes import *
from fofem_globdefines import *
from fofem_utils import *
import csv

#import fuelbed data
FCCS_FILE = "/Users/jessica/Documents/SJSU/Work/fofem_python/fof_fccs.csv"
fof_fccs = pd.read_csv(FCCS_FILE)

with open(FCCS_FILE, newline = '') as csvfile:
    fuelload_reader = csv.reader(csvfile, delimiter = ',')
    for row in fuelload_reader:
        print()
        
def row_to_object(row:list) -> FuelloadInput:
    input = FuelloadInput()
    input.set_f_lit(row[6])
    #do for all
    

#Num-Name,F,Litter,Duff,Depth,Shrub,Herb,1Hr,10Hr,100Hr,3-9S,9-20S,20+S,3-9R,9-20R,20+R,Foli,Bran,CTG, Flame EF,Duff EF, Smolder 1K EF

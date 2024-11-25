import csv
import sys
import matplotlib.pyplot as plt
import numpy as np
import logging

kl_print_depth = 25
k_print_depth = 20

if(len(sys.argv) > 1):
    kl_print_depth = int(sys.argv[1])


def format_burnup_dat(file_path):

    with open(file_path, newline='') as csvfile:
        burnup_data = csv.reader(csvfile)

        final_dict = {}
        header_row = next(burnup_data)
        fields = header_row[1:] #element 0 should be time
        for row in burnup_data:
            time = row[0]
            array_dict = {}
            for f, v in zip(fields, row[1:]):
                array_dict[f] = [float(x) for x in v.split(" ")]
            #print(time)
            #print(fire_int)
            #for k, v in array_dict.items():
            #print(k, v)
            #print()
            #print()
            final_dict[time] = {**array_dict}
        return final_dict, fields
    
path_to_c_interactions = '/Users/jessica/Documents/fofem/fofem_python/brn_out_c.csv'
path_to_py_interactions = '/Users/jessica/Documents/fofem/fofem_python/brn_out_py.csv'
path_to_c_components = '/Users/jessica/Documents/fofem/fofem_python/brn_comp_c.csv'
path_to_py_components = '/Users/jessica/Documents/fofem/fofem_python/brn_comp_py.csv'
final_dict_c, field_list_interactions = format_burnup_dat(path_to_c_interactions)
final_dict_py, field_list_interactions = format_burnup_dat(path_to_py_interactions)
comp_dict_c, field_list_components = format_burnup_dat(path_to_c_components)
comp_dict_py, field_list_components = format_burnup_dat(path_to_py_components)

dump_interactions = dict(final_dict_c)
dump_components = dict(comp_dict_c)
zero_approx = 1e-30
exit_now = 0

for time in dump_interactions:
    if exit_now:
        break
    for field in dump_interactions[time]:
        if exit_now:    
            break
        for index in range(len(dump_interactions[time][field])):
            if not time in final_dict_py:
                logging.debug(f"Error: {time} not in final_dict_py")
                exit_now = 1
                break
            if final_dict_c[time][field][index] !=0:
                delta_per = abs(final_dict_py[time][field][index] - final_dict_c[time][field][index])/abs(final_dict_c[time][field][index])*100
            else:
                delat_per = abs(final_dict_py[time][field][index] - final_dict_c[time][field][index])/zero_approx*100
            dump_interactions[time][field][index] = (final_dict_py[time][field][index], final_dict_c[time][field][index], delta_per) #python, c, delta

exit_now = 0
for time in dump_components:
    if exit_now:
        break
    for field in dump_components[time]:
        if exit_now:
            break
        for index in range(len(dump_components[time][field])):
            if not time in comp_dict_py:
                logging.debug(f"Error: {time} not in comp_dict_py")
                exit_now = 1
                break
            if comp_dict_c[time][field][index] !=0:
                delta_per =  abs(comp_dict_py[time][field][index] - comp_dict_c[time][field][index])/comp_dict_c[time][field][index] #python, c, delta
            else:
                delta_per = abs(comp_dict_py[time][field][index] - comp_dict_c[time][field][index])/zero_approx
            dump_components[time][field][index] = (comp_dict_py[time][field][index], comp_dict_c[time][field][index], delta_per) #python, c, delta
        
        
def print_dump_interactions(time:int, field:int, depth:int=kl_print_depth):
    time_string = f'{time:04d}'
    print(f'         |   Python  |     C      |  Delta\n         |           |            |')
    
    k_val = 0
    l_val = 0
    
    for index in range(depth):
        if(l_val == k_val):
            indent = f'k = {k_val:2d}: '
            k_val += 1
            l_val = 0
        else:
            l_val += 1
            indent = "        "
            
        py_val, c_val, delta_per = dump_interactions[time_string][field][index]
        print(f'{indent} | {py_val:.10f}  |  {c_val:.10f}  |  {delta_per:.10f}')
     

done = 0

for time_string in dump_interactions:
    if done:
        break
    for field in field_list_interactions:
        if done:
            break
        for index in range(kl_print_depth):
            py_val, c_val, delta_per = dump_interactions[time_string][field][index]
            if abs(delta_per) > 0.001:
                logging.debug(f"\nInteractions Failed at {time_string}, {field}, {index}: py = {py_val}, c = {c_val}\n")
                
                print_dump_interactions(int(time_string), field)
                    
                done = 1
                break
            
def print_dump_components(time:int, field:int, depth:int=k_print_depth):
    time_string = f'{time:04d}'
    print(f'         |   Python  |     C      |  Delta_per\n         |           |            |')
    
    k_val = 0
    l_val = 0
    
    for index in range(depth):
        if(l_val == k_val):
            indent = f'k = {k_val:02d}: ' 
            k_val += 1
            l_val = 0
        else:
            l_val += 1
            indent = "        "
            
        py_val, c_val, delta = dump_components[time_string][field][index]
        print(f'{indent} | {py_val:08f}  |  {c_val:08f}  |  {delta:08f}')

done = 0

for time_string in dump_components:
    if done:
        break
    for field in field_list_components:
        if done:
            break
        for index in range(k_print_depth):
            py_val, c_val, delta = dump_components[time_string][field][index]
            if abs(delta) > 0.001:
                print(f"\nComponents Failed at {time_string}, {field}, {index}: py = {py_val}, c = {c_val}\n")
                
                print_dump_components(int(time_string), field)
                    
                done = 1
                break
            
''''           
#plot error
lastcon = 1500
index_list = np.arange(1,64)
fig, ax = plt.subplots(figsize = (10, 10)) 
for index in index_list:
    delta_list = []
    cval_list = []
    pyval_list = []
    time_list = []
    for time_string in dump_interactions:
        if not time_string in dump_interactions:
                print(f"Error: {time_string} not in dump interactions")
                done = 1
                break
        py_val, c_val, delta = dump_interactions[time_string]["WOO"][index]
        delta_list.append(abs(delta))
        cval_list.append(c_val)
        pyval_list.append(py_val)
        time_list.append(time_string)
 
    
    plt.scatter(time_list, delta_list, label = f"index = {index}")
   
plt.xlabel('Time', fontsize=18)
#plt.xticks(np.arange(0, int(last_time), 4))
plt.ylabel('% Error in (WOO)', fontsize=18)
plt.legend(fontsize=12)
#plt.show()
'''
def check_initial_conditions(depth:int=2):
    time_string = f'0000'
    
    for field in dump_components[time_string]:
        k_val = 0
        l_val = 0
    
        print(f'\n{field: <8} |   Python  |     C      |  Delta_per\n         |           |            |')
        for index in range(depth):
            if(l_val == k_val):
                indent = f'k = {k_val:02d}: ' 
                k_val += 1
                l_val = 0
            else:
                l_val += 1
                indent = "        "
                
            py_val, c_val, delta = dump_components[time_string][field][index]
            print(f'{indent} | {py_val:08f}  |  {c_val:08f}  |  {delta:08f}')


import csv
import sys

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

for time in dump_interactions:
    for field in dump_interactions[time]:
        for index in range(len(dump_interactions[time][field])):
            dump_interactions[time][field][index] = (final_dict_py[time][field][index], final_dict_c[time][field][index], final_dict_py[time][field][index] - final_dict_c[time][field][index]) #python, c, delta
            
for time in dump_components:
    for field in dump_components[time]:
        for index in range(len(dump_components[time][field])):
            dump_components[time][field][index] = (comp_dict_py[time][field][index], comp_dict_c[time][field][index], comp_dict_py[time][field][index] - comp_dict_c[time][field][index]) #python, c, delta
        
        
def print_dump_interactions(time:int, field:int, depth:int=kl_print_depth):
    time_string = f'{time:04d}'
    print(f'         |   Python  |     C      |  Delta\n         |           |            |')
    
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
            
        py_val, c_val, delta = dump_interactions[time_string][field][index]
        print(f'{indent} | {py_val:08f}  |  {c_val:08f}  |  {delta:08f}')

done = 0

for time_string in dump_interactions:
    if done:
        break
    for field in field_list_interactions:
        if done:
            break
        for index in range(kl_print_depth):
            py_val, c_val, delta = dump_interactions[time_string][field][index]
            if abs(delta) > 0.001 and int(time_string) == 90:
                print(f"\nInteractions Failed at {time_string}, {field}\n")
                break

            if abs(delta) > 0.001:
                print(f"\nInteractions Failed at {time_string}, {field}, {index}: py = {py_val}, c = {c_val}\n")
                
                print_dump_interactions(int(time_string), field)
                    
                done = 1
                break
            
def print_dump_components(time:int, field:int, depth:int=k_print_depth):
    time_string = f'{time:04d}'
    print(f'         |   Python  |     C      |  Delta\n         |           |            |')
    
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
            #if py_val != c_val:
            #    print(f"\nComponents Failed at {time_string}, {field}, {index}: py = {py_val}, c = {c_val}\n")
            #    break
            if abs(delta) > 0.001:
                print(f"\nComponents Failed at {time_string}, {field}, {index}: py = {py_val}, c = {c_val}\n")
                
                print_dump_components(int(time_string), field)
                    
                done = 1
                break
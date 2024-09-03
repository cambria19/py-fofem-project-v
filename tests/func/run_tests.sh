NUM_TESTCASES=11
NUM_FUELBEDS=454

#455

rm -f cpp_outfiles/*

for i in `seq 0 $NUM_TESTCASES`
do
    for j in `seq 0 $NUM_FUELBEDS`
    do
        echo "running fuelbed $j for testcase $i"
        python test_fofem_fccs_runcpp.py $j $i
    done
done
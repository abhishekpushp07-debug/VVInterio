#!/bin/bash
# HOME H6 REQ-3159: focused release regression, one suite per area, run separately (fixtures don't collide)
cd /app/backend/e1_tests
OUT=/tmp/h6reg; mkdir -p $OUT; : > $OUT/summary.txt
set -a; . /app/backend/.env; set +a  # meas1_tv reads MONGO_URL at import
# one pytest process per FILE: in-process motor tests (conf3 dry run) can't share a process with an earlier event loop
run() { name=$1; shift; for f in "$@"; do timeout 900 python3 -m pytest -q -n 0 -p no:cacheprovider "$f" > $OUT/$name.${f%.py}.log 2>&1; echo "$name $f: $(grep -E '[0-9]+ (passed|failed|error)' $OUT/$name.${f%.py}.log | tail -1)" >> $OUT/summary.txt; done; }
run present test_tscheck_pres1.py test_tscheck_pres2.py test_tscheck_pres3.py test_tscheck_pres4.py test_tscheck_app4_present_flat.py
run heart test_tscheck_hrt1.py test_tscheck_hrt1_gaps.py test_tscheck_card1.py
run summary_confirm test_tscheck_conf2.py test_tscheck_conf3.py test_tscheck_sel1.py
run pdf test_tscheck_book1.py test_tscheck_book2.py test_tscheck_book3.py test_tscheck_pdfx.py test_tscheck_rel2_health.py
run tv test_tscheck_p5_tv_fixes.py test_tscheck_meas1_tv.py
run copy test_tscheck_copy1.py test_tscheck_copy1x.py
run edit1 test_tscheck_edit1.py test_tscheck_edit1_qa.py
run ind4 test_tscheck_ind4.py
run home test_tscheck_home1.py test_tscheck_home2.py test_tscheck_home3.py test_tscheck_home4.py test_tscheck_home6.py
run phone test_tscheck_home5_api.py test_tscheck_app3_mobile.py
echo DONE >> $OUT/summary.txt

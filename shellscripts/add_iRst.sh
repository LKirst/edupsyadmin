client=$1

edupsyadmin -w DEBUG set-client \
  "$client" \
  --key-value-pairs \
  "nos_rs=1" \
  "nta_zeitv_wenigtext=10" \
  "nta_zeitv_vieltext=10" \
  "lrst_diagnosis_encr=iRst"

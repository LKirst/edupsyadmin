client=$1

edupsyadmin -w DEBUG set-client \
  "$client" \
  --key-value-pairs \
  "nos_rs=0" \
  "nta_zeitv_wenigtext=10" \
  "nta_zeitv_vieltext=20" \
  "nta_font=1" \
  "lrst_diagnosis_encr=iLst"

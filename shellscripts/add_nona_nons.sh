client=$1

edupsyadmin -w DEBUG set-client \
  "$client" \
  --key-value-pairs \
  "nos_rs=0" \
  "nta_zeitv_wenigtext=0" \
  "nta_zeitv_vieltext=0"

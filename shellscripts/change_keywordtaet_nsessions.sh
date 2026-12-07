client=$1
keyword=$2
n_sessions=$3

edupsyadmin -w DEBUG set-client \
  "$client" \
  --key-value-pairs \
  "keyword_taet_encr=$keyword" \
  "n_sessions=$n_sessions"

#!/bin/bash
# usage: after.sh jobsA.txt jobsB.txt – waits until every line of jobsA has an END in queue.log, then runs jobsB
cd /root/build/rec
while true; do
  ok=1
  while IFS= read -r line; do
    [ -z "$line" ] && continue
    grep -qF "END $line" queue.log || ok=0
  done < "$1"
  [ $ok = 1 ] && break
  sleep 10
done
./queue.sh "$2"

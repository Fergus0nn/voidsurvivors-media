#!/bin/bash
# usage: queue.sh jobs.txt  – runs each line (env + render command) one after another, logs START/END to queue.log
cd /root/build/rec
while IFS= read -r line; do
  [ -z "$line" ] && continue
  echo "$(date +%T) START $line" >> /root/build/rec/queue.log
  bash -c "$line" > /dev/null 2>&1
  echo "$(date +%T) END $line" >> /root/build/rec/queue.log
done < "$1"

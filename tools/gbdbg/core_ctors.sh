#!/bin/bash
# core_ctors.sh: which core constructors does the built libmgba export?
set -e
nm -D "$HOME/mgba/build/libmgba.so.0.10.5" | grep ' T ' | awk '{print $3}' | grep -iE 'CoreCreate$|CoreFind' | sort

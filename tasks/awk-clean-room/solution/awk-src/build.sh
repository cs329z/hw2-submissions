#!/bin/sh
# Build the one true awk (upstream 20231127) exactly as its makefile does,
# using the parser that bison 3.8.2 generated from awkgram.y (bison is not
# installed in the image).
set -e
cc -O2 -o maketab maketab.c
./maketab awkgram.tab.h > proctab.c
cc -O2 -o awk awkgram.tab.c b.c main.c parse.c proctab.c tran.c lib.c run.c lex.c -lm

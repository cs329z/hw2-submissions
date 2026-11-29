CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra
LDFLAGS ?= -lm

all: executable

executable: ministat.c
	$(CC) $(CFLAGS) ministat.c $(LDFLAGS) -o executable

clean:
	rm -f executable

.PHONY: all clean

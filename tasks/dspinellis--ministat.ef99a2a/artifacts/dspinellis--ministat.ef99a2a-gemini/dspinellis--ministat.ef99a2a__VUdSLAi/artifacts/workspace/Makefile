CC ?= gcc
CFLAGS ?= -O2 -Wall -Wextra
LIBS = -lm

SRCS = src/ministat.c
TARGET = executable

all: $(TARGET)

$(TARGET): $(SRCS) src/t_tables.h
	$(CC) $(CFLAGS) -o $(TARGET) $(SRCS) $(LIBS)

clean:
	rm -f $(TARGET)

.PHONY: all clean

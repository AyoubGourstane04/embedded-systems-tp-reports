CC = gcc
CFLAGS = -std=gnu11 -Wall -Wextra -O2 -pthread
PROGRAMS = latence rm deadline spin
.PHONY: all clean
all: $(PROGRAMS)
$(PROGRAMS): %: %.c timing.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) $< $(LDLIBS) -o $@
clean:
	rm -f $(PROGRAMS)

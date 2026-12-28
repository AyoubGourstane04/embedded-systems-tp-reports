CC = gcc
CFLAGS = -std=gnu11 -Wall -Wextra -g
PROGRAMS = fils lance tubes sigpipe compte signaux serveur_unix client_unix pingpong

.PHONY: all clean
all: $(PROGRAMS)

$(PROGRAMS): %: %.c common.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) $< $(LDLIBS) -o $@

serveur_unix client_unix: unix_addr.h

clean:
	rm -f $(PROGRAMS)

CC = gcc
CFLAGS = -std=gnu11 -Wall -Wextra -O2 -pthread
PROGRAMS = fautes inversion_none inversion_inherit inversion_protect shm_prod shm_cons robuste
.PHONY: all clean
all: $(PROGRAMS)
fautes robuste: %: %.c timing.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) $< $(LDLIBS) -o $@
inversion_none inversion_inherit inversion_protect: inversion.c timing.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(MODE) $(LDFLAGS) $< $(LDLIBS) -o $@
inversion_inherit: MODE = -DPROTO=1
inversion_protect: MODE = -DPROTO=2
shm_prod shm_cons: %: %.c timing.h shm_common.h
	$(CC) $(CPPFLAGS) $(CFLAGS) $(LDFLAGS) $< $(LDLIBS) -lrt -o $@
clean:
	rm -f $(PROGRAMS)
